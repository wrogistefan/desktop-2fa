"""Pure serialized Desktop session policy; no native, socket, UI or vault I/O.

The caller supplies monotonic time and authenticated-channel events only after
the native owner reports full TLS/profile authentication. Effects are proposals
for that caller, never proof of delivery. Dispatch and effect consumption belong
to one serialized controller; discard queued effects from obsolete generations.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import cast

from .protocol.codec import (
    ACCOUNT_ERRORS,
    MAX_ACCOUNTS,
    MAX_FRAME,
    ErrorCode,
    Offer,
    ProtocolError,
    identifier,
    parse_offer,
)
from .protocol.messages import encode_message, match_receipt, parse_application

REVIEW_IDLE_BUDGET = 30
DEFAULT_IDLE_BUDGET = 15


class Phase(str, Enum):
    AUTHENTICATING = "authenticating"
    HELLO = "hello"
    REPLY = "reply"
    REVIEW = "review"
    STATUS = "status"
    RETRY = "retry"
    CANCELLING = "cancelling"
    CONFIRMED = "confirmed"
    OFFLINE = "offline"
    ENDED = "ended"


class Outcome(str, Enum):
    NOT_SAVED = "not_saved"
    UNKNOWN = "unknown"
    SAVED = "saved"


class Action(str, Enum):
    AUTHENTICATED = "authenticated"
    RECEIVE = "receive"
    LOST = "lost"
    RESUME = "resume"
    RETRY = "retry"
    STATUS = "status"
    CANCEL = "cancel"
    LOCK = "lock"
    END = "end"
    TICK = "tick"


@dataclass(frozen=True, repr=False)
class Event:
    """Controller input bound to a session generation; payload is never logged."""

    action: Action
    generation: int
    session_id: str
    payload: bytes = b""

    def __repr__(self) -> str:
        return "Event(redacted)"


class EffectKind(str, Enum):
    SEND = "send"
    DISCONNECT = "disconnect"
    END = "end"


@dataclass(frozen=True, repr=False)
class Effect:
    """Proposed controller action, not evidence of delivery or remote storage."""

    kind: EffectKind
    generation: int
    session_id: str
    payload: bytes = b""

    def __repr__(self) -> str:
        return "Effect(redacted)"


class SessionError(ValueError):
    """Invalid local controller event; no payload or provider text retained."""

    def __init__(self) -> None:
        super().__init__("Invalid transfer session event")


@dataclass(frozen=True, repr=False)
class Partition:
    """Batch-local IDs acknowledged as added or skipped by the authenticated peer."""

    added: tuple[str, ...]
    skipped: tuple[str, ...]

    def __repr__(self) -> str:
        return "Partition(redacted)"


class Session:
    """One immutable OFFER and original 15-minute lifetime.

    Public state is observation only. Only dispatch may mutate a live session.
    A controller must serialize dispatch, socket/native closure and SEND effects.
    generation invalidates old callbacks/effects after loss or terminal cleanup.
    Reconnect is initiated by Watch: RESUME admits an incoming attempt; it does
    not request an outgoing TCP connection, PAKE or silent batch retry.
    """

    def __init__(self, sid: str, offer: Offer, *, now: float) -> None:
        identifier(sid)
        self._validate_time(now)
        self._offer: Offer | None = parse_offer(offer.payload)
        self._sid = sid
        self._phase = Phase.AUTHENTICATING
        self._outcome = Outcome.NOT_SAVED
        self._generation = 1
        self._last_time = now
        self._expires = now + 900
        self._frame_due: float | None = None
        self._review_due: float | None = None
        self._ping_due: float | None = None
        self._ever_authenticated = False
        self._resuming = False
        self._resume_count = 0
        self._last_resume: float | None = None
        self._history_uncertain = False
        self._cancel_requested = False
        self._review: Partition | None = None
        self._receipt: Partition | None = None
        self._rejection_code: ErrorCode | None = None

    def __repr__(self) -> str:
        return "Session(redacted)"

    @property
    def phase(self) -> Phase:
        return self._phase

    @property
    def outcome(self) -> Outcome:
        return self._outcome

    @property
    def generation(self) -> int:
        return self._generation

    @property
    def session_id(self) -> str:
        return self._sid

    @property
    def review(self) -> Partition | None:
        return self._review

    @property
    def receipt(self) -> Partition | None:
        return self._receipt

    @property
    def rejection_code(self) -> ErrorCode | None:
        """Validated refusal/parser code for display; never proof of rollback."""
        return self._rejection_code

    @property
    def termination_deadline(self) -> float:
        """Original lifetime, also capped by an already-started review budget."""
        if self._review_due is None:
            return self._expires
        return min(self._expires, self._review_due)

    @property
    def receive_deadline(self) -> float | None:
        """Complete-frame deadline, independently of earlier heartbeat ticks."""
        if self._frame_due is None or self._phase == Phase.ENDED:
            return None
        return min(self.termination_deadline, self._frame_due)

    @property
    def next_deadline(self) -> float | None:
        if self._phase == Phase.ENDED:
            return None
        return min(
            deadline
            for deadline in (
                self._expires,
                self._frame_due,
                self._review_due,
                self._ping_due,
            )
            if deadline is not None
        )

    @staticmethod
    def _validate_time(now: float) -> None:
        if type(now) not in (int, float) or not math.isfinite(now):
            raise SessionError()

    def _send(self, kind: str, **values: object) -> Effect:
        return Effect(
            EffectKind.SEND,
            self._generation,
            self._sid,
            encode_message({"v": 1, "type": kind, **values}, sender="desktop"),
        )

    def _end(self, cancel: bytes = b"") -> tuple[Effect, ...]:
        old = self._generation
        self._generation += 1
        self._phase = Phase.ENDED
        self._offer = None
        self._review = None
        self._frame_due = self._review_due = self._ping_due = None
        return (Effect(EffectKind.END, old, self._sid, cancel),)

    def _offer_effect(self) -> Effect:
        assert self._offer is not None
        # Mark uncertainty BEFORE emitting anything: effects may fail mid-write.
        if self._outcome != Outcome.SAVED:
            self._outcome = Outcome.UNKNOWN
        self._phase = Phase.REPLY
        return Effect(EffectKind.SEND, self._generation, self._sid, self._offer.payload)

    def _status_effect(self) -> Effect:
        assert self._offer is not None
        self._phase = Phase.STATUS
        return self._send(
            "STATUS",
            transfer_id=self._offer.transfer_id,
            offer_sha256=self._offer.sha256,
        )

    def _idle_budget(self) -> int:
        return (
            REVIEW_IDLE_BUDGET if self._phase == Phase.REVIEW else DEFAULT_IDLE_BUDGET
        )

    def dispatch(self, event: Event, *, now: float) -> tuple[Effect, ...]:
        """Return bounded ordered effects; stale/terminal events are harmless.

        Every frame must finish strictly before its absolute deadline. T05 must
        also enforce this deadline inside partial socket reads/writes. Session
        and original review deadlines survive disconnected/native-handshake time.
        Preflight/PAKE/TLS handshake deadlines are separate T05 obligations.
        """
        if (
            self._phase == Phase.ENDED
            or event.session_id != self._sid
            or event.generation != self._generation
        ):
            return ()
        self._validate_time(now)
        if now < self._last_time:
            raise SessionError()
        self._last_time = now
        if now >= self._expires or (
            self._review_due is not None and now >= self._review_due
        ):
            return self._end()
        action = event.action
        if action in {Action.END, Action.LOCK}:
            cancel = b""
            if action == Action.LOCK and self._phase in {
                Phase.REPLY,
                Phase.REVIEW,
                Phase.CANCELLING,
            }:
                assert self._offer is not None
                cancel = self._send(
                    "CANCEL", transfer_id=self._offer.transfer_id, reason="locked"
                ).payload
            return self._end(cancel)
        if self._frame_due is not None and now >= self._frame_due:
            effects = self._lost()
            return effects + self._end() if action == Action.CANCEL else effects
        if action == Action.TICK:
            if self._ping_due is not None and now >= self._ping_due:
                self._ping_due = now + 10
                return (self._send("PING"),)
            return ()
        if action == Action.LOST:
            return self._lost()
        if action == Action.RESUME:
            if self._phase != Phase.OFFLINE or not self._ever_authenticated:
                raise SessionError()
            if self._resume_count >= 2:
                return self._end()
            if self._last_resume is not None and now < self._last_resume + 2:
                raise SessionError()
            self._resume_count += 1
            self._last_resume = now
            self._resuming = True
            self._phase = Phase.AUTHENTICATING
            return ()
        if action == Action.AUTHENTICATED:
            if self._phase != Phase.AUTHENTICATING:
                raise SessionError()
            self._ever_authenticated = True
            self._phase = Phase.HELLO
            self._frame_due = now + 15
            return ()
        if action == Action.RECEIVE:
            return self._receive(event.payload, now)
        if action == Action.RETRY:
            if self._phase != Phase.RETRY or self._outcome == Outcome.SAVED:
                raise SessionError()
            self._frame_due = now + 15
            return (self._offer_effect(),)
        if action == Action.STATUS:
            if self._phase != Phase.CONFIRMED:
                raise SessionError()
            self._frame_due = now + 15
            return (self._status_effect(),)
        if action == Action.CANCEL:
            if self._phase in {Phase.REPLY, Phase.REVIEW}:
                assert self._offer is not None
                self._cancel_requested = True
                self._phase = Phase.CANCELLING
                self._frame_due = now + 15
                if self._ping_due is None:
                    self._ping_due = now + 10
                return (
                    self._send(
                        "CANCEL", transfer_id=self._offer.transfer_id, reason="user"
                    ),
                )
            if self._phase == Phase.CANCELLING:
                return ()
            return self._end()
        raise SessionError()

    def _lost(self) -> tuple[Effect, ...]:
        if not self._ever_authenticated:
            return self._end()
        if self._phase == Phase.OFFLINE:
            return ()
        if self._outcome == Outcome.UNKNOWN:
            self._history_uncertain = True
        old = self._generation
        self._generation += 1
        self._phase = Phase.OFFLINE
        self._review = None
        self._frame_due = self._ping_due = None
        return (Effect(EffectKind.DISCONNECT, old, self._sid),)

    def _receive(self, payload: bytes, now: float) -> tuple[Effect, ...]:
        if self._phase in {Phase.AUTHENTICATING, Phase.OFFLINE}:
            return self._end()  # No application parser before native authentication.
        if type(payload) is not bytes:
            return self._end()
        invalid = False
        effects: tuple[Effect, ...] = ()
        try:
            effects = self._message(payload, now)
        except ProtocolError as error:
            self._rejection_code = error.code
            invalid = True
        if invalid:
            return self._end()
        if self._phase != Phase.ENDED:
            self._frame_due = now + self._idle_budget()
        return effects

    def _message(self, payload: bytes, now: float) -> tuple[Effect, ...]:
        message = parse_application(payload, sender="watch")
        data = message.data()
        kind = message.kind
        assert self._offer is not None
        if self._phase == Phase.HELLO:
            if kind != "HELLO" or data["session_id"] != self._sid:
                raise ProtocolError()
            ready = self._send(
                "READY",
                session_id=self._sid,
                max_accounts=MAX_ACCOUNTS,
                max_frame=MAX_FRAME,
            )
            return (
                ready,
                self._status_effect() if self._resuming else self._offer_effect(),
            )
        if kind == "PING":
            return (self._send("PONG"),)
        if kind == "PONG":
            return ()
        if kind == "ERROR":
            if "transfer_id" in data and data["transfer_id"] != self._offer.transfer_id:
                raise ProtocolError()
            items = data.get("item_ids", [])
            assert isinstance(items, list)
            if not set(items) <= {account.item_id for account in self._offer.accounts}:
                raise ProtocolError()
            if data["code"] == ErrorCode.TOO_LATE:
                if self._phase != Phase.CANCELLING:
                    raise ProtocolError()
                return ()  # Await RESULT; neither cancellation nor rollback.
            self._rejection_code = ErrorCode(cast(str, data["code"]))
            if (
                data["code"] in ACCOUNT_ERRORS
                and not self._history_uncertain
                and self._outcome != Outcome.SAVED
            ):
                self._outcome = Outcome.NOT_SAVED
            return self._end()
        if kind in {"REVIEW", "RESULT"}:
            allowed = {Phase.REPLY, Phase.REVIEW, Phase.CANCELLING}
            if kind == "RESULT":
                allowed |= {Phase.STATUS, Phase.RETRY}
            if self._phase not in allowed:
                raise ProtocolError()
            match_receipt(message, self._offer)
            partition = Partition(
                tuple(cast(list[str], data["added_item_ids"])),
                tuple(cast(list[str], data["skipped_item_ids"])),
            )
            if kind == "RESULT":
                self._receipt = partition
                self._review = None
                self._outcome = Outcome.SAVED
                self._phase = Phase.CONFIRMED
                self._review_due = self._ping_due = None
            else:
                self._review = partition
                if self._review_due is None:
                    self._review_due = min(now + 300, self._expires)
                if self._ping_due is None:
                    self._ping_due = now + 10
                if self._phase != Phase.CANCELLING:
                    self._phase = Phase.REVIEW
            return ()
        if kind == "UNKNOWN":
            if (
                self._phase != Phase.STATUS
                or data["transfer_id"] != self._offer.transfer_id
            ):
                raise ProtocolError()
            if self._outcome == Outcome.UNKNOWN:
                self._history_uncertain = True
            if self._cancel_requested and self._outcome != Outcome.SAVED:
                return self._end()
            self._phase = (
                Phase.CONFIRMED if self._outcome == Outcome.SAVED else Phase.RETRY
            )
            return ()  # Explicit local retry only; UNKNOWN does not prove absence.
        if kind == "CANCELLED":
            if self._phase not in {Phase.REPLY, Phase.REVIEW, Phase.CANCELLING}:
                raise ProtocolError()
            if data["transfer_id"] != self._offer.transfer_id:
                raise ProtocolError()
            if not self._history_uncertain:
                self._outcome = Outcome.NOT_SAVED
            return self._end()
        raise ProtocolError()
