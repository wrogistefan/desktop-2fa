"""Bounded application frames over an already-authenticated native channel.

One reader and one writer may run concurrently on the owning event loop.
The caller owns session policy, native credential lifetime and outer task joins.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from enum import StrEnum
from typing import TypeVar

from .native import CHUNK, NativeDisconnected, NativeError
from .pairing import Authenticated, _worker
from .protocol.codec import MAX_FRAME, ProtocolError
from .protocol.framing import frame
from .protocol.messages import parse_application
from .transport import TransportError, _deadline

T = TypeVar("T")


class Failure(StrEnum):
    TRANSPORT = "transport"
    NATIVE = "native"
    PROTOCOL = "protocol"
    INTERNAL = "internal"
    CLOSED = "closed"
    BUSY = "busy"


class StreamError(Exception):
    def __init__(self, reason: Failure) -> None:
        super().__init__("Transfer stream failed")
        self.reason = reason


class Stream:
    """Does not create, disconnect or close the native credential.

    Native/connection ownership stays with Authenticated and the controller.
    After transport loss the controller must join its operations, then choose
    native.disconnect() for permitted RESUME or Authenticated.aclose() for END.
    Native/protocol/internal failures are terminal, never a RESUME promise.
    """

    def __init__(self, owner: Authenticated) -> None:
        if owner.channel is None:
            raise StreamError(Failure.NATIVE)
        self._channel = owner.channel
        self._connection = owner.connection
        self._loop = asyncio.get_running_loop()
        self._closed = False
        self._reading = False
        self._writing = False
        self._calls = asyncio.Lock()
        self._input = asyncio.Lock()
        self._output = asyncio.Lock()
        self._write_gate = asyncio.Lock()
        self._epoch = 0
        self._plain = bytearray()
        self._failure: Failure | None = None

    def __repr__(self) -> str:
        return "Stream(redacted)"

    @property
    def failure(self) -> Failure | None:
        """Sticky fatal classification, preserved across concurrent shutdown."""
        return self._failure

    def _record(self, reason: Failure) -> None:
        # First fatal wins. Transport/closed may be upgraded to fatal, never
        # the reverse: concurrent socket shutdown cannot hide a native failure.
        fatal = {Failure.NATIVE, Failure.PROTOCOL, Failure.INTERNAL}
        if self._failure not in fatal and (
            reason in fatal or self._failure in {None, Failure.CLOSED}
        ):
            self._failure = reason

    def close(self) -> None:
        self._closed = True
        self._connection.close()
        self._plain[:] = b"\0" * len(self._plain)
        self._plain.clear()

    async def aclose(self) -> None:
        self.close()
        await self._connection.aclose()
        # Calls are joined inside _worker even when their caller is cancelled.
        async with self._calls:
            pass

    def _check(self, deadline: float) -> None:
        if self._closed:
            raise StreamError(Failure.CLOSED)
        if not _deadline(deadline, self._loop):
            raise StreamError(Failure.TRANSPORT)

    async def _call(self, operation: Callable[[], T]) -> T:
        async with self._calls:
            if self._closed:
                raise StreamError(Failure.CLOSED)
            return await _worker(operation, self.close)

    async def _flush(self, deadline: float) -> bool:
        drained = False
        async with self._output:
            while True:
                self._check(deadline)
                data = await self._call(self._channel.drain)
                if not data:
                    return drained
                await self._connection.send(data, deadline=deadline)
                drained = True

    async def _feed(self, epoch: int, deadline: float) -> None:
        async with self._input:
            self._check(deadline)
            # Another read/write may already have supplied the needed input.
            if epoch != self._epoch:
                return
            data = await self._connection.receive(deadline=deadline)
            await self._call(lambda: self._channel.feed(data))
            self._epoch += 1

    async def _take(self, count: int, deadline: float) -> bytes:
        while not self._plain:
            self._check(deadline)
            epoch = self._epoch
            # Native read is forbidden while SSL_write has a pending buffer.
            # Feeding ciphertext remains allowed and can unblock that write.
            async with self._write_gate:
                data = await self._call(self._channel.read)
            drained = await self._flush(deadline)
            if data:
                if type(data) is not bytes or len(data) > CHUNK:
                    raise StreamError(Failure.NATIVE)
                self._plain.extend(data)
            elif not drained:
                await self._feed(epoch, deadline)
        size = min(count, len(self._plain))
        result = bytes(self._plain[:size])
        self._plain[:size] = b"\0" * size
        del self._plain[:size]
        return result

    async def _read(self, deadline: float) -> bytes:
        prefix, body = bytearray(), bytearray()
        try:
            while len(prefix) < 4:
                prefix.extend(await self._take(4 - len(prefix), deadline))
            length = int.from_bytes(prefix, "big")
            if not 1 <= length <= MAX_FRAME:
                raise StreamError(Failure.PROTOCOL)
            while len(body) < length:
                body.extend(await self._take(length - len(body), deadline))
            payload = bytes(body)
            parse_application(payload, sender="watch")
            self._check(deadline)
            return payload
        finally:
            prefix[:] = b"\0" * len(prefix)
            body[:] = b"\0" * len(body)

    async def _write(self, payload: bytes, deadline: float) -> None:
        parse_application(payload, sender="desktop")
        packet = frame(payload, limit=MAX_FRAME)
        async with self._write_gate:
            for offset in range(0, len(packet), CHUNK):
                chunk = packet[offset : offset + CHUNK]
                self._check(deadline)
                epoch = self._epoch
                count = await self._call(lambda: self._channel.write(chunk))
                while True:
                    drained = await self._flush(deadline)
                    if count:
                        if count != len(chunk):
                            raise StreamError(Failure.NATIVE)
                        break
                    # A zero result is WANT, not consumed bytes. Retry the
                    # adapter's identical retained buffer after output/input.
                    if not drained:
                        await self._feed(epoch, deadline)
                    epoch = self._epoch
                    count = await self._call(self._channel.retry_write)
        self._check(deadline)

    @staticmethod
    def _reason(error: Exception) -> Failure:
        if isinstance(error, StreamError):
            return error.reason
        if isinstance(error, NativeDisconnected):
            return Failure.TRANSPORT
        if isinstance(error, NativeError):
            return Failure.NATIVE
        if isinstance(error, ProtocolError):
            return Failure.PROTOCOL
        if isinstance(error, (TransportError, TimeoutError)):
            return Failure.TRANSPORT
        return Failure.INTERNAL

    async def read_frame(self, *, deadline: float) -> bytes:
        if self._reading:
            raise StreamError(Failure.BUSY)
        self._reading = True
        reason = Failure.INTERNAL
        try:
            self._check(deadline)
            async with asyncio.timeout_at(deadline):
                return await self._read(deadline)
        except asyncio.CancelledError:
            await self.aclose()
            raise
        except Exception as error:
            reason = self._reason(error)
            self._record(reason)
        finally:
            self._reading = False
        await self.aclose()
        raise StreamError(reason)

    async def write_frame(self, payload: bytes, *, deadline: float) -> None:
        if self._writing:
            raise StreamError(Failure.BUSY)
        self._writing = True
        reason = Failure.INTERNAL
        try:
            self._check(deadline)
            async with asyncio.timeout_at(deadline):
                await self._write(payload, deadline)
            return
        except asyncio.CancelledError:
            await self.aclose()
            raise
        except Exception as error:
            reason = self._reason(error)
            self._record(reason)
        finally:
            self._writing = False
        await self.aclose()
        raise StreamError(reason)
