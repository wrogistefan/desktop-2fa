"""Explicit LAN session ownership; importing this module opens no sockets."""

from __future__ import annotations

import asyncio
import secrets
from collections.abc import Awaitable, Callable, Coroutine
from dataclasses import dataclass
from enum import StrEnum
from typing import TypeVar

from .discovery import Advertisement, DiscoveryError
from .native import NativeLibrary
from .pairing import (
    Authenticated,
    CodePrompt,
    PairingError,
    authenticate,
    authenticate_resume,
)
from .protocol.codec import Offer
from .session import Action, Event, Phase, Session, SessionError
from .transport import Endpoint, Listener, TransportError
from .watch_client import Conversation, Snapshot

T = TypeVar("T")


class Problem(StrEnum):
    AUTHENTICATION = "authentication"
    DISCOVERY = "discovery"
    TRANSPORT = "transport"
    INTERNAL = "internal"
    CLEANUP = "cleanup"


@dataclass(frozen=True, repr=False)
class Status:
    """Public LAN/session observation without credentials or outgoing accounts."""

    conversation: Snapshot
    endpoint: Endpoint | None
    advertised: bool
    problem: Problem | None

    def __repr__(self) -> str:
        return "Status(redacted)"


class _Stopped(Exception):
    pass


class Transfer:
    """One opt-in session on a caller-selected IPv4 address.

    Construct on the UI loop before startup. The caller supplies a trusted,
    already-loaded native library, a frozen Offer and a post-PAKE code prompt.
    advertise=False is an explicit manual-address mode, never an error fallback.
    stop() closes sockets immediately; run() joins all owned cleanup.
    """

    def __init__(
        self,
        address: str,
        offer: Offer,
        *,
        library: NativeLibrary,
        request_code: Callable[[CodePrompt], Awaitable[bytearray]],
        changed: Callable[[Status], None],
        advertise: bool,
    ) -> None:
        self._loop = asyncio.get_running_loop()
        self.session = Session(secrets.token_hex(16), offer, now=self._loop.time())
        self._address = address
        self._library = library
        self._request_code = request_code
        self._changed = changed
        self._advertise = advertise
        self._listener: Listener | None = None
        self._advertisement: Advertisement | None = None
        self._withdrawal: asyncio.Task[None] | None = None
        self._owner: Authenticated | None = None
        self._conversation: Conversation | None = None
        self._snapshot = Snapshot(
            self.session.session_id,
            self.session.generation,
            self.session.phase,
            self.session.outcome,
            None,
            None,
            None,
        )
        self._problem: Problem | None = None
        self._abort_stage: Callable[[], bool] | None = None
        self._running = False
        self._finished = False
        self._deadline_changed = asyncio.Event()

    def __repr__(self) -> str:
        return "Transfer(redacted)"

    @property
    def status(self) -> Status:
        snapshot = Snapshot(
            self.session.session_id,
            self.session.generation,
            self.session.phase,
            self.session.outcome,
            self.session.review,
            self.session.receipt,
            self._snapshot.problem,
            self.session.rejection_code,
        )
        live = self.session.phase != Phase.ENDED
        return Status(
            snapshot,
            self._listener.endpoint if live and self._listener else None,
            live and self._advertisement is not None and self._withdrawal is None,
            self._problem,
        )

    def _event(self, action: Action) -> Event:
        return Event(action, self.session.generation, self.session.session_id)

    def _notify(self, snapshot: Snapshot | None = None) -> None:
        self._deadline_changed.set()
        if snapshot is not None:
            self._snapshot = snapshot
        self._changed(self.status)

    def stop(self, *, locked: bool = False) -> None:
        if self._finished:
            return
        self.session.dispatch(
            self._event(Action.LOCK if locked else Action.END), now=self._loop.time()
        )
        if self._listener is not None:
            self._listener.close()
        if self._conversation is not None:
            self._conversation.stop(locked=locked)
        # Start withdrawing independently of any native worker still being joined.
        self._withdraw()
        if self._abort_stage is not None:
            self._abort_stage()

    def post(self, event: Event) -> bool:
        if (
            self._finished
            or self.session.phase == Phase.ENDED
            or event.payload
            or event.session_id != self.session.session_id
            or event.generation != self.session.generation
        ):
            return False
        if event.action in {Action.END, Action.LOCK} or (
            event.action == Action.CANCEL
            and self.session.phase in {Phase.AUTHENTICATING, Phase.OFFLINE}
        ):
            self.stop(locked=event.action == Action.LOCK)
            return True
        return (
            self._conversation.post(event) if self._conversation is not None else False
        )

    def _withdraw(self) -> None:
        if self._advertisement is not None and self._withdrawal is None:
            self._withdrawal = asyncio.create_task(self._advertisement.aclose())

    async def _own(
        self, operation: Coroutine[object, object, T], register: Callable[[T], None]
    ) -> T:
        """Register a successful resource even when cancellation won the await race."""
        task = asyncio.create_task(operation)
        self._abort_stage = task.cancel
        cancelled = False
        try:
            if self.session.phase == Phase.ENDED:
                task.cancel()
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    caller = asyncio.current_task()
                    if caller is not None and caller.cancelling():
                        cancelled = True
                        self.stop()
                except Exception:
                    break
            if not task.cancelled() and task.exception() is None:
                result = task.result()
                register(result)
                if self.session.phase == Phase.ENDED:
                    # Registration may have acquired a late listener/advertisement.
                    self.stop()
                if cancelled:
                    raise asyncio.CancelledError()
                if self.session.phase == Phase.ENDED:
                    raise _Stopped()
                return result
            if cancelled:
                raise asyncio.CancelledError()
            if task.cancelled() or self._ended():
                raise _Stopped()
            return task.result()
        finally:
            self._abort_stage = None

    def _set_listener(self, listener: Listener) -> None:
        self._listener = listener

    def _set_advertisement(self, advertisement: Advertisement) -> None:
        self._advertisement = advertisement

    def _set_owner(self, owner: Authenticated) -> None:
        self._owner = owner

    def _accept_resume(self) -> bool:
        try:
            self.session.dispatch(self._event(Action.RESUME), now=self._loop.time())
        except SessionError:
            return False
        return self.session.phase == Phase.AUTHENTICATING

    def _ended(self) -> bool:
        return self.session.phase == Phase.ENDED

    def _offline(self) -> bool:
        return self.session.phase == Phase.OFFLINE

    async def _connect(self, *, resume: bool) -> None:
        assert self._listener is not None
        connection = await self._own(
            self._listener.accept(deadline=self.session.termination_deadline),
            lambda _: None,  # Listener retains ownership of its active connection.
        )
        if resume:
            assert self._owner is not None
            await self._own(
                authenticate_resume(
                    connection,
                    previous=self._owner,
                    expires_at=self.session.termination_deadline,
                    accept=self._accept_resume,
                ),
                self._set_owner,
            )
        else:
            await self._own(
                authenticate(
                    connection,
                    session_id=self.session.session_id,
                    expires_at=self.session.termination_deadline,
                    library=self._library,
                    request_code=self._request_code,
                ),
                self._set_owner,
            )

    async def _cleanup(self) -> None:
        operations: list[Awaitable[None]] = []
        self._withdraw()
        if self._withdrawal is not None:
            operations.append(self._withdrawal)
        if self._listener is not None:
            operations.append(self._listener.aclose())
        if self._owner is not None:
            operations.append(self._owner.aclose())
        results = await asyncio.gather(*operations, return_exceptions=True)
        if any(isinstance(result, BaseException) for result in results):
            self._problem = Problem.CLEANUP

    async def _expire(self) -> None:
        while self.session.phase != Phase.ENDED:
            self._deadline_changed.clear()
            remaining = self.session.termination_deadline - self._loop.time()
            if remaining <= 0:
                self.stop()
                return
            try:
                await asyncio.wait_for(self._deadline_changed.wait(), remaining)
            except TimeoutError:
                self.stop()
                return

    async def run(self) -> Status:
        if self._running:
            raise RuntimeError("Transfer already started")
        self._running = True
        cancelled = False
        expiry = asyncio.create_task(self._expire())
        try:
            if (
                self.session.phase == Phase.ENDED
                or self._loop.time() >= self.session.termination_deadline
            ):
                raise _Stopped()
            await self._own(Listener.listen(self._address), self._set_listener)
            if self._advertise:
                assert self._listener is not None
                await self._own(
                    Advertisement.publish(
                        self._listener.endpoint, self.session.session_id
                    ),
                    self._set_advertisement,
                )
            self._notify()
            await self._connect(resume=False)
            while not self._ended():
                assert self._owner is not None
                self._conversation = Conversation(
                    self.session, self._owner, self._notify
                )
                await self._own(self._conversation.run(), lambda _: None)
                self._conversation = None
                while self._offline():
                    try:
                        await self._connect(resume=True)
                    except PairingError:
                        if self._ended():
                            raise _Stopped() from None
                        # Unrelated/early candidates retain the old credential.
                        if (
                            self.session.phase != Phase.OFFLINE
                            or self._owner.channel is None
                        ):
                            raise
        except _Stopped:
            pass
        except asyncio.CancelledError:
            cancelled = True
        except DiscoveryError:
            self._problem = Problem.DISCOVERY
        except PairingError:
            self._problem = Problem.AUTHENTICATION
        except TransportError:
            if self._loop.time() < self.session.termination_deadline:
                self._problem = Problem.TRANSPORT
        except Exception:
            self._problem = Problem.INTERNAL
        finally:
            self.stop()
            expiry.cancel()

            async def close() -> None:
                await asyncio.gather(expiry, return_exceptions=True)
                await self._cleanup()

            cleanup = asyncio.create_task(close())
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    cancelled = True
                    self.stop()
                except Exception:
                    break
            if cleanup.exception() is not None:
                self._problem = Problem.CLEANUP
            self._finished = True
        if cancelled:
            raise asyncio.CancelledError()
        try:
            self._notify()
        except Exception:
            self._problem = Problem.INTERNAL
        return self.status
