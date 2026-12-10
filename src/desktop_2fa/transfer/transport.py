"""Opt-in IPv4 TCP primitives, not an authenticated transfer controller.

All calls belong to one event loop. No socket exists until listen() is called.
Raw TLS chunks must go only to/from the shared native owner. This module never
turns TCP/preflight success into authentication or accepts account data in
plaintext preflight. There is no address discovery, background service or CLI.
"""

from __future__ import annotations

import asyncio
import ipaddress
import math
import socket
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from types import TracebackType
from typing import TypeVar

from .native import CHUNK
from .protocol.codec import MAX_PREFLIGHT, ProtocolError
from .protocol.framing import frame
from .protocol.messages import Message, parse_preflight

T = TypeVar("T")


class TransportError(Exception):
    def __init__(self) -> None:
        super().__init__("Transfer transport failed")


@dataclass(frozen=True)
class Endpoint:
    """Local listener address/port for display; not authenticated peer identity."""

    address: str
    port: int

    def __str__(self) -> str:
        return f"{self.address}:{self.port}"


def _address(value: str) -> str:
    address = None
    if type(value) is str and 7 <= len(value) <= 15:
        try:
            address = ipaddress.IPv4Address(value)
        except ipaddress.AddressValueError:
            pass
    if (
        address is None
        or address.is_unspecified
        or address.is_multicast
        or int(address) == 0xFFFFFFFF
        or str(address) != value
    ):
        raise TransportError()
    return str(address)


def _deadline(value: float, loop: asyncio.AbstractEventLoop) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value) and loop.time() < value
    except OverflowError:
        return False


class Connection:
    """One connected socket; at most one complete read and one write in flight.

    Ownership includes pending I/O tasks. close() interrupts them immediately;
    aclose() additionally joins them. External cancellation propagates after
    closure; provider errors/EOF/deadlines become a static TransportError.
    """

    def __init__(
        self, sock: socket.socket, released: Callable[[Connection], None]
    ) -> None:
        self._socket = sock
        self._released = released
        self._loop = asyncio.get_running_loop()
        self._accepted_at = self._loop.time()
        self._closed = False
        self._notified = False
        self._reading = False
        self._writing = False
        self._pending: set[asyncio.Task[object]] = set()

    def __repr__(self) -> str:
        return "Connection(redacted)"

    @property
    def accepted_at(self) -> float:
        """Monotonic reservation time; taking a queued socket does not renew it."""
        return self._accepted_at

    @property
    def closed(self) -> bool:
        return self._closed

    async def __aenter__(self) -> Connection:
        if self._closed:
            raise TransportError()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for task in tuple(self._pending):
            task.cancel()
        try:
            self._socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        finally:
            try:
                self._socket.close()
            except OSError:
                pass
            self._notify_released()

    def _notify_released(self) -> None:
        if self._closed and not self._pending and not self._notified:
            self._notified = True
            self._released(self)

    def _finished(self, task: asyncio.Task[object]) -> None:
        self._pending.discard(task)
        self._notify_released()

    async def aclose(self) -> None:
        pending = tuple(self._pending)
        self.close()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    async def _io(self, operation: Coroutine[object, object, T], deadline: float) -> T:
        if self._closed or not _deadline(deadline, self._loop):
            operation.close()
            self.close()
            raise TransportError()
        task = self._loop.create_task(operation)
        del operation
        self._pending.add(task)
        task.add_done_callback(self._finished)
        try:
            async with asyncio.timeout_at(deadline):
                result = await task
                if self._loop.time() < deadline:
                    return result
        except asyncio.CancelledError:
            self.close()
            caller = asyncio.current_task()
            if caller is not None and caller.cancelling():
                raise
            # close() cancelled the child, not its caller.
        except Exception:
            pass
        finally:
            if not task.done():
                task.cancel()
            else:
                self._finished(task)
        del task  # Do not retain the provider exception through a failed Task.
        # Outside except: do not retain an OSError/provider exception or data.
        self.close()
        raise TransportError()

    async def _receive(self, count: int, deadline: float) -> bytes:
        data = await self._io(self._loop.sock_recv(self._socket, count), deadline)
        if type(data) is not bytes or not 1 <= len(data) <= count:
            self.close()
            raise TransportError()
        return data

    async def receive(self, *, deadline: float, count: int = CHUNK) -> bytes:
        """Raw TLS bytes, no read-ahead; EOF is an error, not native WANT_READ."""
        if self._reading or type(count) is not int or not 1 <= count <= CHUNK:
            raise TransportError()
        self._reading = True
        try:
            return await self._receive(count, deadline)
        finally:
            self._reading = False

    async def send(self, data: bytes, *, deadline: float) -> None:
        """Send one bounded raw ciphertext/control chunk with real backpressure."""
        if self._writing or type(data) is not bytes or not 1 <= len(data) <= CHUNK:
            raise TransportError()
        self._writing = True
        try:
            await self._io(self._loop.sock_sendall(self._socket, data), deadline)
        finally:
            self._writing = False

    async def read_preflight(self, *, deadline: float) -> Message:
        """One Watch frame, with the SAME deadline for prefix and entire body."""
        if self._reading:
            raise TransportError()
        self._reading = True
        buffer = bytearray()
        invalid = False
        try:
            while len(buffer) < 4:
                buffer.extend(await self._receive(4 - len(buffer), deadline))
            count = int.from_bytes(buffer, "big")
            buffer.clear()
            if not 1 <= count <= MAX_PREFLIGHT:
                self.close()
                raise TransportError()
            while len(buffer) < count:
                buffer.extend(await self._receive(count - len(buffer), deadline))
            try:
                message = parse_preflight(bytes(buffer), sender="watch")
                if not _deadline(deadline, self._loop):
                    self.close()
                    raise TransportError()
                return message
            except ProtocolError:
                invalid = True
        finally:
            buffer[:] = b"\0" * len(buffer)
            self._reading = False
        if invalid:
            self.close()
        raise TransportError()

    async def write_preflight(self, payload: bytes, *, deadline: float) -> None:
        invalid = False
        try:
            if type(payload) is not bytes:
                raise ProtocolError()
            parse_preflight(payload, sender="desktop")
        except ProtocolError:
            invalid = True
        if invalid:
            self.close()
            raise TransportError()
        await self.send(frame(payload, limit=MAX_PREFLIGHT), deadline=deadline)


class Listener:
    """Explicit selected-address server with one reserved participant socket.

    Extra sockets are immediately closed, never queued into a different code
    prompt. Only the controller can release the reservation by closing its
    Connection. The OS backlog is one; this is not a DoS-resistance guarantee.
    """

    def __init__(self, sock: socket.socket) -> None:
        self._socket = sock
        address, port = sock.getsockname()
        self.endpoint = Endpoint(address, port)
        self._loop = asyncio.get_running_loop()
        self._closed = False
        self._waiting = False
        self._active: Connection | None = None
        self._queue: asyncio.Queue[Connection | None] = asyncio.Queue(maxsize=1)
        self._task = self._loop.create_task(self._run())

    def __repr__(self) -> str:
        return "Listener(redacted)"

    @classmethod
    async def listen(cls, address: str) -> Listener:
        """Bind a literal IPv4 and OS-assigned port; no DNS/default interface.

        Loopback is permitted for explicit developer tests. Future interface UI
        must filter/identify LAN/VPN interfaces; an IP range proves no trust.
        """
        selected = _address(address)
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setblocking(False)
            sock.bind((selected, 0))
            sock.listen(1)
            return cls(sock)
        except Exception:
            pass
        if sock is not None:
            sock.close()
        raise TransportError()

    async def __aenter__(self) -> Listener:
        if self._closed:
            raise TransportError()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    def _release(self, connection: Connection) -> None:
        if self._active is not connection:
            return
        old, self._active = self._active, None
        if not self._queue.empty():
            queued = self._queue.get_nowait()
            if queued is not old:
                self._queue.put_nowait(queued)

    async def _run(self) -> None:
        accepted: socket.socket | None = None
        try:
            while not self._closed:
                accepted, _ = await self._loop.sock_accept(self._socket)
                accepted.setblocking(False)
                if self._closed or self._active is not None:
                    accepted.close()
                else:
                    self._active = Connection(accepted, self._release)
                    self._queue.put_nowait(self._active)
                accepted = None
                await asyncio.sleep(0)  # Busy peers cannot monopolize the loop.
        except asyncio.CancelledError:
            raise
        except Exception:
            pass
        finally:
            if accepted is not None:
                accepted.close()
            self.close()

    async def accept(self, *, deadline: float) -> Connection:
        if self._closed or self._waiting or not _deadline(deadline, self._loop):
            raise TransportError()
        self._waiting = True
        try:
            async with asyncio.timeout_at(deadline):
                connection = await self._queue.get()
                if (
                    connection is not None
                    and not connection.closed
                    and self._loop.time() < deadline
                ):
                    return connection
        except asyncio.CancelledError:
            self.close()
            raise
        except Exception:
            pass
        finally:
            self._waiting = False
        self.close()
        raise TransportError()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._task is not asyncio.current_task():
            self._task.cancel()
        self._socket.close()
        if self._active is not None:
            self._active.close()
        while not self._queue.empty():
            self._queue.get_nowait()
        self._queue.put_nowait(None)

    async def aclose(self) -> None:
        connection = self._active
        self.close()
        if connection is not None:
            await connection.aclose()
        await asyncio.gather(self._task, return_exceptions=True)
