"""Synthetic identity-native model, not evidence for TLS cryptography."""

import asyncio
import base64
import threading
from types import SimpleNamespace

import pytest

from desktop_2fa.transfer.native import CHUNK, NativeDisconnected, NativeError
from desktop_2fa.transfer.protocol.codec import MAX_FRAME
from desktop_2fa.transfer.protocol.framing import frame
from desktop_2fa.transfer.protocol.messages import encode_message
from desktop_2fa.transfer.stream import Failure, Stream, StreamError
from desktop_2fa.transfer.transport import TransportError

HELLO = encode_message(
    {"v": 1, "type": "HELLO", "session_id": "1" * 32}, sender="watch"
)
PING = encode_message({"v": 1, "type": "PING"}, sender="desktop")


class Native:
    def __init__(self) -> None:
        self.caller = threading.get_ident()
        self.plain: list[bytes] = []
        self.output: list[bytes] = []
        self.pending: bytes | None = None
        self.want = ""
        self.writes = 0
        self.retries = 0
        self.reads = 0

    def check(self) -> None:
        assert threading.get_ident() != self.caller

    def read(self) -> bytes:
        self.check()
        assert self.pending is None
        self.reads += 1
        return self.plain.pop(0) if self.plain else b""

    def write(self, data: bytes) -> int:
        self.check()
        assert self.pending is None
        self.writes += 1
        if self.want:
            self.pending = data
            if self.want == "output":
                self.output.append(b"synthetic handshake output")
            return 0
        self.output.append(data)
        return len(data)

    def retry_write(self) -> int:
        self.check()
        self.retries += 1
        assert self.pending is not None
        assert not self.output
        if self.want:
            return 0
        data, self.pending = self.pending, None
        self.output.append(data)
        return len(data)

    def drain(self) -> bytes:
        self.check()
        data = self.output.pop(0) if self.output else b""
        if data == b"synthetic handshake output":
            self.want = ""
        return data

    def feed(self, data: bytes) -> None:
        self.check()
        assert 1 <= len(data) <= CHUNK
        self.want = ""
        self.plain.append(data)


class Connection:
    def __init__(self) -> None:
        self.incoming: asyncio.Queue[bytes] = asyncio.Queue()
        self.sent: list[bytes] = []
        self.closed = False
        self.deadlines: list[float] = []

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.incoming.put_nowait(b"")

    async def aclose(self) -> None:
        self.close()

    async def receive(self, *, deadline: float) -> bytes:
        self.deadlines.append(deadline)
        async with asyncio.timeout_at(deadline):
            data = await self.incoming.get()
        if not data or self.closed:
            raise TransportError()
        return data

    async def send(self, data: bytes, *, deadline: float) -> None:
        assert 1 <= len(data) <= CHUNK
        assert asyncio.get_running_loop().time() < deadline
        if self.closed:
            raise TransportError()
        self.sent.append(data)


def setup() -> tuple[Stream, Native, Connection, float]:
    native, connection = Native(), Connection()
    return (
        Stream(SimpleNamespace(channel=native, connection=connection)),
        native,
        connection,
        asyncio.get_running_loop().time() + 5,
    )


def test_fragmented_prefix_and_coalesced_frames_preserve_bytes() -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        packet = frame(HELLO) + frame(PING)
        for chunk in (packet[:1], packet[1:3], packet[3:]):
            connection.incoming.put_nowait(chunk)
        assert await stream.read_frame(deadline=deadline) == HELLO
        assert await stream.read_frame(deadline=deadline) == PING
        assert all(value == deadline for value in connection.deadlines)
        assert repr(stream) == "Stream(redacted)"
        await stream.aclose()
        assert connection.closed

    asyncio.run(run())


@pytest.mark.parametrize("want", ["", "input", "output"])
@pytest.mark.parametrize("payload", [PING, b'{ "type" : "PING", "v":1 }'])
def test_zero_write_retries_retained_buffer_after_input_or_drain(
    want: str, payload: bytes
) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        native.want = want
        if want == "input":
            connection.incoming.put_nowait(frame(HELLO))
        await stream.write_frame(payload, deadline=deadline)
        assert native.writes == 1
        assert native.retries == (1 if want else 0)
        assert native.pending is None
        assert b"".join(
            data for data in connection.sent if data != b"synthetic handshake output"
        ) == frame(payload)
        if want == "input":
            assert await stream.read_frame(deadline=deadline) == HELLO
        await stream.aclose()

    asyncio.run(run())


def test_offer_larger_than_native_chunk_is_streamed_with_backpressure() -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        payload = encode_message(
            {
                "v": 1,
                "type": "OFFER",
                "transfer_id": "3" * 32,
                "accounts": [
                    {
                        "item_id": f"{index:032x}",
                        "kind": "totp",
                        "issuer": "I" * 256,
                        "account": "A" * 254 + f"{index:02d}",
                        "secret": base64.b32encode(bytes([index + 1]) * 128)
                        .decode()
                        .rstrip("="),
                        "algorithm": "SHA512",
                        "digits": 8,
                        "period": 86400,
                    }
                    for index in range(50)
                ],
            },
            sender="desktop",
        )
        assert len(payload) > CHUNK
        await stream.write_frame(payload, deadline=deadline)
        assert b"".join(connection.sent) == frame(payload)
        assert native.writes == (len(payload) + 4 + CHUNK - 1) // CHUNK
        assert all(len(chunk) <= CHUNK for chunk in connection.sent)
        await stream.aclose()

    asyncio.run(run())


def test_concurrent_read_can_feed_input_for_pending_write() -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        native.want = "input"
        reading = asyncio.create_task(stream.read_frame(deadline=deadline))
        writing = asyncio.create_task(stream.write_frame(PING, deadline=deadline))
        await asyncio.sleep(0)
        connection.incoming.put_nowait(frame(HELLO))
        result, _ = await asyncio.wait_for(asyncio.gather(reading, writing), 2)
        assert result == HELLO
        assert native.retries == 1
        await stream.aclose()

    asyncio.run(run())


@pytest.mark.parametrize("length", [0, MAX_FRAME + 1])
def test_invalid_length_rejected_before_body_read(length: int) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        native.plain.append(length.to_bytes(4, "big"))
        with pytest.raises(StreamError) as error:
            await stream.read_frame(deadline=deadline)
        assert error.value.reason == Failure.PROTOCOL
        assert error.value.__context__ is None
        assert native.reads == 1 and connection.closed

    asyncio.run(run())


@pytest.mark.parametrize("native_failure", [False, True])
def test_failures_preserve_only_static_reason(
    native_failure: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        if native_failure:

            def fail():
                raise NativeError("synthetic native detail")

            monkeypatch.setattr(native, "read", fail)
        else:
            connection.incoming.put_nowait(b"")
        with pytest.raises(StreamError) as error:
            await stream.read_frame(deadline=deadline)
        assert error.value.reason == (
            Failure.NATIVE if native_failure else Failure.TRANSPORT
        )
        assert str(error.value) == "Transfer stream failed"
        assert error.value.__context__ is None
        assert connection.closed

    asyncio.run(run())


def test_authenticated_close_is_transport_loss_not_native_failure(monkeypatch) -> None:
    def closed():
        raise NativeDisconnected("Native transfer channel disconnected")

    async def run() -> None:
        stream, native, connection, deadline = setup()
        monkeypatch.setattr(native, "read", closed)
        with pytest.raises(StreamError) as error:
            await stream.read_frame(deadline=deadline)
        assert error.value.reason == Failure.TRANSPORT
        assert stream.failure == Failure.TRANSPORT
        assert connection.closed
        assert error.value.__context__ is None

    asyncio.run(run())


def test_read_timeout_and_cancel_close_socket_without_orphan_workers() -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        with pytest.raises(StreamError) as error:
            await stream.read_frame(deadline=asyncio.get_running_loop().time() + 0.02)
        assert error.value.reason == Failure.TRANSPORT
        assert connection.closed
        stream, native, connection, deadline = setup()
        task = asyncio.create_task(stream.read_frame(deadline=deadline))
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert connection.closed
        assert not [
            task
            for task in asyncio.all_tasks()
            if task is not asyncio.current_task() and not task.done()
        ]

    asyncio.run(run())


@pytest.mark.parametrize("reading", [False, True])
def test_wrong_direction_is_terminal_without_plaintext_output(reading: bool) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        if reading:
            native.plain.append(
                frame(
                    encode_message(
                        {
                            "v": 1,
                            "type": "READY",
                            "session_id": "1" * 32,
                            "max_accounts": 50,
                            "max_frame": MAX_FRAME,
                        },
                        sender="desktop",
                    )
                )
            )
        with pytest.raises(StreamError) as error:
            if reading:
                await stream.read_frame(deadline=deadline)
            else:
                await stream.write_frame(HELLO, deadline=deadline)
        assert error.value.reason == Failure.PROTOCOL
        assert connection.closed and not connection.sent

    asyncio.run(run())


def test_second_reader_is_rejected_without_closing_first() -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        first = asyncio.create_task(stream.read_frame(deadline=deadline))
        await asyncio.sleep(0)
        with pytest.raises(StreamError) as error:
            await stream.read_frame(deadline=deadline)
        assert error.value.reason == Failure.BUSY
        assert not connection.closed
        connection.incoming.put_nowait(frame(HELLO))
        assert await first == HELLO
        await stream.aclose()

    asyncio.run(run())


def test_write_backpressure_has_one_absolute_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def blocked(*args, **kwargs):
        await asyncio.Event().wait()

    async def run() -> None:
        stream, native, connection, deadline = setup()
        monkeypatch.setattr(connection, "send", blocked)
        with pytest.raises(StreamError) as error:
            await stream.write_frame(
                PING, deadline=asyncio.get_running_loop().time() + 0.03
            )
        assert error.value.reason == Failure.TRANSPORT
        assert connection.closed

    asyncio.run(run())


def test_cancel_during_native_call_closes_socket_before_worker_returns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        entered, release = threading.Event(), threading.Event()

        def blocked():
            entered.set()
            release.wait(timeout=3)
            return b""

        monkeypatch.setattr(native, "read", blocked)
        task = asyncio.create_task(stream.read_frame(deadline=deadline))
        async with asyncio.timeout(2):
            while not entered.is_set():
                await asyncio.sleep(0.001)
        task.cancel()
        await asyncio.sleep(0)
        assert connection.closed and not task.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not [
            task
            for task in asyncio.all_tasks()
            if task is not asyncio.current_task() and not task.done()
        ]

    asyncio.run(run())


def test_partial_native_consumption_is_not_treated_as_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        monkeypatch.setattr(native, "write", lambda data: len(data) - 1)
        with pytest.raises(StreamError) as error:
            await stream.write_frame(PING, deadline=deadline)
        assert error.value.reason == Failure.NATIVE
        assert connection.closed

    asyncio.run(run())


def test_second_writer_does_not_replace_pending_buffer() -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        native.want = "input"
        first = asyncio.create_task(stream.write_frame(PING, deadline=deadline))
        async with asyncio.timeout(2):
            while native.pending is None:
                await asyncio.sleep(0.001)
        pending = native.pending
        with pytest.raises(StreamError) as error:
            await stream.write_frame(PING, deadline=deadline)
        assert error.value.reason == Failure.BUSY
        assert not connection.closed and native.pending is pending
        connection.incoming.put_nowait(frame(HELLO))
        await first
        assert native.writes == 1 and native.retries == 1
        await stream.aclose()

    asyncio.run(run())


def test_slow_fragments_do_not_renew_complete_frame_deadline(monkeypatch) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        clock = asyncio.get_running_loop().time()
        elapsed = [0.0]
        deadline = clock + 60
        # Advance only the stream's validation clock, not asyncio's scheduler.
        # Six individually timely fragments exhaust the original frame budget.
        monkeypatch.setattr(
            stream, "_loop", SimpleNamespace(time=lambda: clock + elapsed[0])
        )
        receive = connection.receive

        async def fragment(*, deadline: float) -> bytes:
            value = await receive(deadline=deadline)
            elapsed[0] += 10
            return value

        monkeypatch.setattr(connection, "receive", fragment)
        for value in frame(HELLO):
            connection.incoming.put_nowait(bytes([value]))
        with pytest.raises(StreamError) as error:
            await stream.read_frame(deadline=deadline)
        assert error.value.reason == Failure.TRANSPORT
        assert connection.closed
        assert len(connection.deadlines) == 6
        assert all(value == deadline for value in connection.deadlines)

    asyncio.run(run())


def test_late_native_failure_is_not_hidden_by_concurrent_transport_shutdown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run() -> None:
        stream, native, connection, deadline = setup()
        sending, fail_send = asyncio.Event(), asyncio.Event()
        entered, release = threading.Event(), threading.Event()

        async def send(*args, **kwargs):
            sending.set()
            await fail_send.wait()
            raise TransportError()

        def write(data):
            entered.set()
            release.wait(timeout=3)
            raise NativeError("synthetic native fatal detail")

        monkeypatch.setattr(connection, "send", send)
        native.plain.append(frame(HELLO))
        native.output.append(b"synthetic TLS control output")
        reader = asyncio.create_task(stream.read_frame(deadline=deadline))
        await sending.wait()
        monkeypatch.setattr(native, "write", write)
        writer = asyncio.create_task(stream.write_frame(PING, deadline=deadline))
        try:
            async with asyncio.timeout(2):
                while not entered.is_set():
                    await asyncio.sleep(0.001)
            fail_send.set()
            async with asyncio.timeout(2):
                while stream.failure is None:
                    await asyncio.sleep(0)
            assert stream.failure == Failure.TRANSPORT
        finally:
            release.set()
        results = await asyncio.gather(writer, reader, return_exceptions=True)
        assert all(isinstance(value, StreamError) for value in results)
        assert stream.failure == Failure.NATIVE
        assert connection.closed

    asyncio.run(run())
