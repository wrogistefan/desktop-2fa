"""One incoming initial attempt, through full native TLS authentication only.

The listener owns participant reservation. This layer owns the connected socket
and native handle until it returns an Authenticated owner. No accounts, session
effects, automatic retry or RESUME are implemented here.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from types import TracebackType
from typing import TypeVar

from .native import NativeChannel, NativeLibrary
from .protocol.codec import PROFILE, identifier
from .protocol.messages import encode_message
from .transport import Connection, _deadline

T = TypeVar("T")


class PairingError(Exception):
    def __init__(self) -> None:
        super().__init__("Transfer authentication failed")


async def _worker(
    operation: Callable[[], T], abort: Callable[[], None] | None = None
) -> T:
    """Cancellation joins native work; a Python thread cannot be killed safely."""
    task = asyncio.create_task(asyncio.to_thread(operation))
    cancelled = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            if not cancelled and abort is not None:
                abort()
            cancelled = True
        except Exception:
            break
    if cancelled:
        # Retrieve any worker exception without replacing caller cancellation.
        if not task.cancelled():
            task.exception()
        raise asyncio.CancelledError()
    return task.result()


@dataclass(frozen=True, repr=False)
class CodePrompt:
    session_id: str
    watch_id: str
    deadline: float

    def __repr__(self) -> str:
        return "CodePrompt(redacted)"


class Authenticated:
    """Explicit socket/native ownership, only returned after full TLS/profile.

    The next controller must serialize native calls in workers and authenticate
    HELLO before emitting READY/OFFER. This result alone sends no application
    frames. Close it on every terminal path, including lock and quit.
    """

    def __init__(self, connection: Connection, sid: str, wid: str) -> None:
        self.connection = connection
        self.session_id = sid
        self.watch_id = wid
        self.channel: NativeChannel | None = None

    def __repr__(self) -> str:
        return "Authenticated(redacted)"

    async def aclose(self) -> None:
        self.connection.close()
        try:
            if self.channel is not None:
                await _worker(self.channel.close)
        finally:
            await self.connection.aclose()

    async def __aenter__(self) -> Authenticated:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()


async def authenticate(
    connection: Connection,
    *,
    session_id: str,
    expires_at: float,
    library: NativeLibrary,
    request_code: Callable[[CodePrompt], Awaitable[bytearray]],
) -> Authenticated:
    """Consume one Watch START/PAKE_A and one user-entered eight-digit code.

    expires_at is the original session deadline in event-loop monotonic time.
    The Watch independently enforces its code's original three-minute lifetime;
    Desktop cannot know when the Watch displayed it. No PAKE retry is attempted.
    """
    loop = asyncio.get_running_loop()
    owner = Authenticated(connection, session_id, "")
    code: bytearray | None = None
    try:

        async def work(operation: Callable[[], T]) -> T:
            return await _worker(operation, connection.close)

        identifier(session_id)
        if not _deadline(expires_at, loop):
            raise PairingError()

        def budget(seconds: float) -> float:
            return min(expires_at, loop.time() + seconds)

        start_deadline = min(expires_at, connection.accepted_at + 5)
        if not _deadline(start_deadline, loop):
            raise PairingError()
        start = await connection.read_preflight(deadline=start_deadline)
        data = start.data()
        if start.kind != "START" or data["expected_sid"] not in (None, session_id):
            raise PairingError()
        wid = identifier(data["wid"])
        owner.watch_id = wid
        await connection.write_preflight(
            encode_message(
                {
                    "v": 1,
                    "type": "CHALLENGE",
                    "profile": PROFILE,
                    "sid": session_id,
                    "wid": wid,
                },
                sender="desktop",
                preflight=True,
            ),
            deadline=budget(5),
        )
        first = await connection.read_preflight(deadline=budget(5))
        data = first.data()
        if first.kind != "PAKE_A" or data["sid"] != session_id or data["wid"] != wid:
            raise PairingError()
        # Preflight parser has already checked canonical Base64 and exact size.
        peer = base64.b64decode(str(data["message"]), validate=True)
        code_deadline = budget(180)
        async with asyncio.timeout_at(code_deadline):
            code = await request_code(CodePrompt(session_id, wid, code_deadline))
        submitted_at = loop.time()
        if submitted_at >= code_deadline:
            raise PairingError()
        if (
            type(code) is not bytearray
            or len(code) != 8
            or not all(48 <= digit <= 57 for digit in code)
        ):
            raise PairingError()
        entered_code = code
        handshake_deadline = min(expires_at, submitted_at + 15)

        def create() -> bytes:
            # Assign ownership inside the worker so cancellation cannot lose
            # a newly-created handle while waiting for to_thread's result.
            try:
                owner.channel = library.desktop(
                    bytes.fromhex(session_id), bytes.fromhex(wid), entered_code
                )
            finally:
                entered_code[:] = b"\0" * len(entered_code)
            message = owner.channel.message()
            owner.channel.finish(peer)
            return message

        async with asyncio.timeout_at(handshake_deadline):
            message = await work(create)
            if loop.time() >= handshake_deadline:
                raise PairingError()
            await connection.write_preflight(
                encode_message(
                    {
                        "v": 1,
                        "type": "PAKE_B",
                        "sid": session_id,
                        "wid": wid,
                        "message": base64.b64encode(message).decode("ascii"),
                    },
                    sender="desktop",
                    preflight=True,
                ),
                deadline=handshake_deadline,
            )
            channel = owner.channel
            if channel is None:
                raise PairingError()
            await work(channel.start_tls)
            while True:
                authenticated = await work(channel.step)
                if loop.time() >= handshake_deadline:
                    raise PairingError()
                while ciphertext := await work(channel.drain):
                    await connection.send(ciphertext, deadline=handshake_deadline)
                if authenticated:
                    if loop.time() >= handshake_deadline:
                        raise PairingError()
                    return owner
                ciphertext = await connection.receive(deadline=handshake_deadline)
                await work(lambda: channel.feed(ciphertext))
    except asyncio.CancelledError:
        await owner.aclose()
        raise
    except Exception:
        pass
    finally:
        if type(code) is bytearray:
            code[:] = b"\0" * len(code)
    await owner.aclose()
    raise PairingError()
