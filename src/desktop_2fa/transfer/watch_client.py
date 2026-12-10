"""Serialized authenticated conversation; no UI, source storage or startup service."""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from .pairing import Authenticated, _worker
from .protocol.codec import ErrorCode
from .session import (
    Action,
    Effect,
    EffectKind,
    Event,
    Outcome,
    Partition,
    Phase,
    Session,
    SessionError,
)
from .stream import Failure, Stream, StreamError

# Bound queued work independently in each direction; a writer may also be active.
MAX_CONTROLS = 8
MAX_OUTGOING = 8
WRITE_FRAME_BUDGET = 15


class Problem(StrEnum):
    TRANSPORT = "transport"
    NATIVE = "native"
    PROTOCOL = "protocol"
    INTERNAL = "internal"
    CLEANUP = "cleanup"


@dataclass(frozen=True, repr=False)
class Snapshot:
    """Secret-free session observation; rejection is distinct from save outcome."""

    session_id: str
    generation: int
    phase: Phase
    outcome: Outcome
    review: Partition | None
    receipt: Partition | None
    problem: Problem | None
    rejection_code: ErrorCode | None = None

    def __repr__(self) -> str:
        return "Snapshot(redacted)"


@dataclass(frozen=True, repr=False)
class _Completed:
    event: Event | None = None


class Conversation:
    """Own one authenticated socket phase and serialize T04 events/effects.

    run() returns OFFLINE with a disconnected credential, or ENDED with the
    native owner closed. The outer owner still controls listener/discovery,
    original lifetime, incoming RESUME and UI input inactivity.
    """

    def __init__(
        self,
        session: Session,
        owner: Authenticated,
        changed: Callable[[Snapshot], None],
    ) -> None:
        self.session = session
        self._owner = owner
        self._changed = changed
        self._loop = asyncio.get_running_loop()
        self._stream = Stream(owner)
        self._controls: asyncio.Queue[Event] = asyncio.Queue(maxsize=MAX_CONTROLS)
        self._stopped = asyncio.Event()
        self._outgoing: deque[tuple[Effect, float]] = deque()
        self._problem: Problem | None = None
        self._running = False
        self._finished = False

    def __repr__(self) -> str:
        return "Conversation(redacted)"

    @property
    def snapshot(self) -> Snapshot:
        return Snapshot(
            self.session.session_id,
            self.session.generation,
            self.session.phase,
            self.session.outcome,
            self.session.review,
            self.session.receipt,
            self._problem,
            self.session.rejection_code,
        )

    def post(self, event: Event) -> bool:
        """Bounded local controls; callers capture the current sid/generation."""
        if (
            event.action
            not in {Action.CANCEL, Action.RETRY, Action.STATUS, Action.END, Action.LOCK}
            or event.payload
            or self._stopped.is_set()
            or self._finished
        ):
            return False
        try:
            self._controls.put_nowait(event)
            return True
        except asyncio.QueueFull:
            return False

    def _event(self, action: Action, payload: bytes = b"") -> Event:
        return Event(action, self.session.generation, self.session.session_id, payload)

    def _dispatch(self, event: Event, *, notify: bool = True) -> None:
        effects = self.session.dispatch(event, now=self._loop.time())
        for effect in effects:
            if effect.kind == EffectKind.SEND:
                if len(self._outgoing) >= MAX_OUTGOING:
                    self._problem = Problem.PROTOCOL
                    self._end()
                    return
                self._outgoing.append(
                    (
                        effect,
                        min(
                            self.session.termination_deadline,
                            self._loop.time() + WRITE_FRAME_BUDGET,
                        ),
                    )
                )
            else:
                self._outgoing.clear()
                self._stream.close()
        if notify:
            self._changed(self.snapshot)

    def stop(self, *, locked: bool = False) -> None:
        """Immediately clear session payloads and stop network output.

        No wait for CANCEL acknowledgment or native work may delay local lock.
        run() subsequently joins work and closes the native owner.
        """
        if not self._finished:
            self._end(locked=locked)

    def _end(self, *, locked: bool = False) -> None:
        try:
            self._dispatch(
                self._event(Action.LOCK if locked else Action.END), notify=False
            )
        finally:
            self._outgoing.clear()
            self._stream.close()
            self._stopped.set()

    async def _read(self) -> _Completed:
        deadline = self.session.receive_deadline
        if deadline is None:
            # Defensive invariant: a scheduled reader is valid only in a live
            # authenticated phase. Fail closed if its policy budget is absent.
            raise StreamError(Failure.INTERNAL)
        generation = self.session.generation
        payload = await self._stream.read_frame(deadline=deadline)
        return _Completed(
            Event(Action.RECEIVE, generation, self.session.session_id, payload)
        )

    async def _write(self, effect: Effect, deadline: float) -> _Completed:
        # A queued effect may become stale after local lock/loss. Discard it
        # without logging payloads or sending into a different generation.
        if (
            effect.session_id == self.session.session_id
            and effect.generation == self.session.generation
            and self.session.phase not in {Phase.ENDED, Phase.OFFLINE}
        ):
            await self._stream.write_frame(effect.payload, deadline=deadline)
        return _Completed()

    async def _control(self) -> _Completed:
        return _Completed(await self._controls.get())

    async def _stop_wait(self) -> _Completed:
        await self._stopped.wait()
        return _Completed()

    def _failed(self, error: BaseException) -> None:
        reason = self._stream.failure
        if reason is None and isinstance(error, StreamError):
            reason = error.reason
        if reason in {Failure.TRANSPORT, Failure.CLOSED}:
            self._problem = Problem.TRANSPORT
            self._dispatch(self._event(Action.LOST))
        else:
            self._problem = {
                Failure.NATIVE: Problem.NATIVE,
                Failure.PROTOCOL: Problem.PROTOCOL,
            }.get(reason or Failure.INTERNAL, Problem.INTERNAL)
            self._end()

    async def run(self) -> Snapshot:
        if self._running:
            raise StreamError(Failure.BUSY)
        self._running = True
        tasks: set[asyncio.Task[_Completed]] = set()
        reading = writing = control = None
        stopped = asyncio.create_task(self._stop_wait())
        tasks.add(stopped)
        cancelled = False
        try:
            if self.session.phase == Phase.ENDED:
                pass
            elif (
                self.session.phase != Phase.AUTHENTICATING
                or self.session.session_id != self._owner.session_id
                or self._owner.connection.closed
            ):
                self._problem = Problem.INTERNAL
                self._end()
            else:
                self._dispatch(self._event(Action.AUTHENTICATED))
            while self.session.phase not in {Phase.ENDED, Phase.OFFLINE}:
                if reading is None:
                    reading = asyncio.create_task(self._read())
                    tasks.add(reading)
                if control is None:
                    control = asyncio.create_task(self._control())
                    tasks.add(control)
                if writing is None and self._outgoing:
                    effect, write_deadline = self._outgoing.popleft()
                    writing = asyncio.create_task(self._write(effect, write_deadline))
                    del effect  # Do not retain a consumed OFFER in this loop's locals.
                    tasks.add(writing)
                deadline = self.session.next_deadline
                assert deadline is not None
                done, _ = await asyncio.wait(
                    tasks,
                    timeout=max(0, deadline - self._loop.time()),
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if stopped in done or self._stopped.is_set():
                    break
                # Local controls precede queued network callbacks at a boundary.
                for task in (control, reading, writing):
                    if task is None or task not in done:
                        continue
                    tasks.discard(task)
                    if task is control:
                        control = None
                    elif task is reading:
                        reading = None
                    else:
                        writing = None
                    if task.cancelled():
                        self._failed(StreamError(Failure.INTERNAL))
                    elif (error := task.exception()) is not None:
                        self._failed(error)
                    else:
                        completed = task.result()
                        if completed.event is not None:
                            if completed.event.action == Action.RECEIVE:
                                self._dispatch(completed.event)
                            else:
                                try:
                                    self._dispatch(completed.event)
                                except SessionError:
                                    pass  # A late local control may no longer apply.
                    if self.session.phase in {Phase.ENDED, Phase.OFFLINE}:
                        break
                if (
                    self.session.phase not in {Phase.ENDED, Phase.OFFLINE}
                    and self.session.next_deadline is not None
                    and self._loop.time() >= self.session.next_deadline
                ):
                    self._dispatch(self._event(Action.TICK))
        except asyncio.CancelledError:
            cancelled = True
            self._end()
        except Exception:
            self._problem = Problem.INTERNAL
            self._end()
        finally:
            self._finished = True
            self._stream.close()
            self._outgoing.clear()
            for task in tasks:
                task.cancel()

            async def join() -> None:
                await asyncio.gather(*tasks, return_exceptions=True)
                await self._stream.aclose()

            cleanup = asyncio.create_task(join())
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    cancelled = True
                    self._end()
                except Exception:
                    break
            if cleanup.exception() is not None:
                self._problem = Problem.CLEANUP
                self._end()
            fatal = self._stream.failure in {
                Failure.NATIVE,
                Failure.PROTOCOL,
                Failure.INTERNAL,
            }
            if fatal or cancelled:
                if fatal:
                    self._problem = {
                        Failure.NATIVE: Problem.NATIVE,
                        Failure.PROTOCOL: Problem.PROTOCOL,
                    }.get(self._stream.failure or Failure.INTERNAL, Problem.INTERNAL)
                self._end()
            if self.session.phase == Phase.OFFLINE and not fatal and not cancelled:
                try:
                    channel = self._owner.channel
                    if channel is None:
                        raise StreamError(Failure.NATIVE)
                    await _worker(channel.disconnect)
                except asyncio.CancelledError:
                    cancelled = True
                    self._end()
                except Exception:
                    self._problem = Problem.NATIVE
                    self._end()
            if self.session.phase == Phase.ENDED:
                try:
                    await self._owner.aclose()
                except asyncio.CancelledError:
                    cancelled = True
                except Exception:
                    self._problem = Problem.CLEANUP
            while not self._controls.empty():
                self._controls.get_nowait()
        if cancelled:
            raise asyncio.CancelledError()
        try:
            self._changed(self.snapshot)
        except Exception:
            self._problem = Problem.INTERNAL
            self._end()
            await self._owner.aclose()
        return self.snapshot
