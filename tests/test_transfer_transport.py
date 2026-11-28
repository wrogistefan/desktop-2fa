"""Synthetic loopback TCP only; these tests do not authenticate any peer."""

import asyncio
import base64
import socket
from contextlib import asynccontextmanager

import pytest

from desktop_2fa.transfer.native import CHUNK
from desktop_2fa.transfer.protocol.codec import MAX_PREFLIGHT, PROFILE, json_bytes
from desktop_2fa.transfer.protocol.framing import frame
from desktop_2fa.transfer.transport import Listener, TransportError

SID, WID = "1" * 32, "2" * 32


def packet(kind="START", **values):
    data = {"v": 1, "type": kind}
    if kind == "START":
        data |= {"profile": PROFILE, "expected_sid": SID, "wid": WID}
    elif kind == "PAKE_A":
        data |= {
            "sid": SID,
            "wid": WID,
            "message": base64.b64encode((b"synthetic" * 4)[:32]).decode("ascii"),
        }
    elif kind == "CHALLENGE":
        data |= {"profile": PROFILE, "sid": SID, "wid": WID}
    return json_bytes(data | values)


def due(seconds=5):
    return asyncio.get_running_loop().time() + seconds


async def peer_exact(peer, count):
    result = bytearray()
    async with asyncio.timeout(5):
        while len(result) < count:
            part = await asyncio.get_running_loop().sock_recv(peer, count - len(result))
            assert part
            result.extend(part)
    return bytes(result)


@pytest.fixture(autouse=True)
def no_asyncio_errors(caplog):
    yield
    assert not [
        record
        for record in caplog.records
        if record.name == "asyncio" and record.levelno >= 40
    ]


@asynccontextmanager
async def pair():
    async with await Listener.listen("127.0.0.1") as listener:
        peer = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        peer.setblocking(False)
        try:
            await asyncio.get_running_loop().sock_connect(
                peer, (listener.endpoint.address, listener.endpoint.port)
            )
            async with await listener.accept(deadline=due()) as connection:
                yield listener, connection, peer
        finally:
            peer.close()


def test_explicit_endpoint_and_context_cleanup():
    async def check():
        baseline = asyncio.all_tasks()
        async with pair() as (listener, connection, _):
            assert listener.endpoint.address == "127.0.0.1"
            assert 0 < listener.endpoint.port <= 65535
            assert str(listener.endpoint) == f"127.0.0.1:{listener.endpoint.port}"
            assert listener._socket.family == socket.AF_INET
            assert repr(listener) == "Listener(redacted)"
            assert repr(connection) == "Connection(redacted)"
        assert connection.closed and not connection._pending
        assert listener._socket.fileno() == -1 and listener._task.done()
        await asyncio.sleep(0)
        assert asyncio.all_tasks() == baseline

    asyncio.run(check())


@pytest.mark.parametrize(
    "address",
    [
        "0.0.0.0",
        "224.0.0.1",
        "255.255.255.255",
        "::",
        "::1",
        "localhost",
        "127.0.0.1:123",
        "127.000.0.1",
        " 127.0.0.1",
        "",
        None,
    ],
)
def test_invalid_address_never_opens_socket(address, monkeypatch):
    async def check():
        def unexpected(*args, **kwargs):
            pytest.fail("socket opened before literal IPv4 validation")

        monkeypatch.setattr(socket, "socket", unexpected)
        with pytest.raises(TransportError) as error:
            await Listener.listen(address)
        assert error.value.__context__ is None

    asyncio.run(check())


def test_coalesced_frames_and_tls_bytes_are_not_lost():
    async def check():
        async with pair() as (_, connection, peer):
            tls = b"synthetic encrypted marker"
            await asyncio.get_running_loop().sock_sendall(
                peer, frame(packet()) + frame(packet("PAKE_A")) + tls
            )
            assert (await connection.read_preflight(deadline=due())).kind == "START"
            assert (await connection.read_preflight(deadline=due())).kind == "PAKE_A"
            remaining = bytearray()
            deadline = due()
            while len(remaining) < len(tls):
                remaining.extend(
                    await connection.receive(
                        deadline=deadline, count=len(tls) - len(remaining)
                    )
                )
            assert remaining == tls

    asyncio.run(check())


def test_fragmented_prefix_and_body_are_read_without_interleaving():
    async def check():
        async with pair() as (_, connection, peer):

            async def fragments():
                for value in frame(packet()):
                    await asyncio.get_running_loop().sock_sendall(peer, bytes([value]))
                    await asyncio.sleep(0)

            read = asyncio.create_task(connection.read_preflight(deadline=due()))
            await asyncio.sleep(0)
            with pytest.raises(TransportError):
                await connection.receive(deadline=due())
            sender = asyncio.create_task(fragments())
            assert (await read).kind == "START"
            await sender

    asyncio.run(check())


@pytest.mark.parametrize("prefix", [0, MAX_PREFLIGHT + 1, 0xFFFFFFFF])
def test_bad_length_closes_before_reading_payload(prefix):
    async def check():
        async with pair() as (_, connection, peer):
            await asyncio.get_running_loop().sock_sendall(
                peer, prefix.to_bytes(4, "big")
            )
            with pytest.raises(TransportError) as error:
                await connection.read_preflight(deadline=due())
            assert error.value.__context__ is None and connection.closed

    asyncio.run(check())


@pytest.mark.parametrize(
    "payload",
    [
        b"SYNTHETIC_PRIVATE_VALUE",
        packet("HELLO", session_id=SID),
        packet(profile="unexpected"),
    ],
)
def test_bad_or_application_preflight_is_terminal_and_redacted(payload):
    async def check():
        async with pair() as (_, connection, peer):
            await asyncio.get_running_loop().sock_sendall(peer, frame(payload))
            with pytest.raises(TransportError) as error:
                await connection.read_preflight(deadline=due())
            assert error.value.__context__ is None and connection.closed
            assert "PRIVATE" not in str(error.value)

    asyncio.run(check())


def test_plaintext_writer_only_accepts_desktop_preflight():
    async def check():
        async with pair() as (_, connection, peer):
            payload = packet("CHALLENGE")
            await connection.write_preflight(payload, deadline=due())
            assert await peer_exact(peer, len(payload) + 4) == frame(payload)
            with pytest.raises(TransportError):
                await connection.write_preflight(
                    packet("READY", session_id=SID), deadline=due()
                )
            assert connection.closed

    asyncio.run(check())


def test_second_participant_cannot_replace_first():
    async def check():
        async with pair() as (listener, first, peer):
            loop = asyncio.get_running_loop()
            second = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            second.setblocking(False)
            try:
                await loop.sock_connect(
                    second, (listener.endpoint.address, listener.endpoint.port)
                )
                try:
                    async with asyncio.timeout(5):
                        assert await loop.sock_recv(second, 1) == b""
                except ConnectionResetError:
                    pass
                assert listener._active is first and not first.closed
                await loop.sock_sendall(peer, frame(packet()))
                assert (await first.read_preflight(deadline=due())).kind == "START"
            finally:
                second.close()

    asyncio.run(check())


def test_released_participant_allows_next_connection():
    async def check():
        async with pair() as (listener, first, _):
            await first.aclose()
            peer = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            peer.setblocking(False)
            try:
                await asyncio.get_running_loop().sock_connect(
                    peer, (listener.endpoint.address, listener.endpoint.port)
                )
                second = await listener.accept(deadline=due())
                assert second is not first
                await second.aclose()
            finally:
                peer.close()

    asyncio.run(check())


@pytest.mark.parametrize("partial", [b"", b"\0\0", (20).to_bytes(4, "big") + b"{"])
def test_peer_eof_during_frame_is_terminal(partial):
    async def check():
        async with pair() as (_, connection, peer):
            await asyncio.get_running_loop().sock_sendall(peer, partial)
            peer.shutdown(socket.SHUT_WR)
            with pytest.raises(TransportError):
                await connection.read_preflight(deadline=due())
            assert connection.closed

    asyncio.run(check())


def test_listener_close_interrupts_pending_read_and_joins_children():
    async def check():
        async with pair() as (listener, connection, _):
            read = asyncio.create_task(connection.read_preflight(deadline=due()))
            await asyncio.sleep(0)
            await listener.aclose()
            with pytest.raises(TransportError):
                await read
            assert not connection._pending and listener._task.done()

    asyncio.run(check())


def test_external_read_cancellation_propagates_after_cleanup():
    async def check():
        async with pair() as (_, connection, _):
            read = asyncio.create_task(connection.receive(deadline=due()))
            await asyncio.sleep(0)
            read.cancel()
            with pytest.raises(asyncio.CancelledError):
                await read
            await connection.aclose()
            assert connection.closed and not connection._pending

    asyncio.run(check())


@pytest.mark.parametrize("deadline", [float("nan"), float("inf"), True, 0, 10**400])
def test_invalid_or_expired_deadline_closes_without_io(deadline):
    async def check():
        async with pair() as (_, connection, _):
            with pytest.raises(TransportError):
                await connection.receive(deadline=deadline)
            assert connection.closed

    asyncio.run(check())


@pytest.mark.parametrize("read", [True, False])
def test_provider_error_is_redacted(read, monkeypatch):
    async def check():
        async with pair() as (_, connection, _):

            async def fail(*args):
                raise OSError("SYNTHETIC_PRIVATE_VALUE")

            loop = asyncio.get_running_loop()
            monkeypatch.setattr(loop, "sock_recv" if read else "sock_sendall", fail)
            with pytest.raises(TransportError) as error:
                if read:
                    await connection.receive(deadline=due())
                else:
                    await connection.send(b"synthetic", deadline=due())
            assert error.value.__context__ is None and error.value.__cause__ is None
            assert "PRIVATE" not in str(error.value) and connection.closed

    asyncio.run(check())


@pytest.mark.parametrize("read", [True, False])
def test_stalled_io_timeout_cancels_child(read, monkeypatch):
    async def check():
        async with pair() as (_, connection, _):
            finalized = asyncio.Event()

            async def stall(*args):
                try:
                    await asyncio.Future()
                finally:
                    finalized.set()

            loop = asyncio.get_running_loop()
            monkeypatch.setattr(loop, "sock_recv" if read else "sock_sendall", stall)
            with pytest.raises(TransportError):
                if read:
                    await connection.receive(deadline=due(0.02))
                else:
                    await connection.send(b"synthetic", deadline=due(0.02))
            assert finalized.is_set() and connection.closed and not connection._pending

    asyncio.run(check())


@pytest.mark.parametrize("data", [b"", b"x" * (CHUNK + 1), bytearray(b"x")])
def test_outgoing_chunk_bounds_are_checked_before_io(data):
    async def check():
        async with pair() as (_, connection, _):
            with pytest.raises(TransportError):
                await connection.send(data, deadline=due())
            assert not connection.closed

    asyncio.run(check())


def test_listener_close_wakes_accept_waiter():
    async def check():
        listener = await Listener.listen("127.0.0.1")
        try:
            accept = asyncio.create_task(listener.accept(deadline=due()))
            await asyncio.sleep(0)
            await listener.aclose()
            with pytest.raises(TransportError):
                await accept
        finally:
            await listener.aclose()

    asyncio.run(check())


def test_frame_uses_one_deadline_for_every_fragment(monkeypatch):
    async def check():
        async with pair() as (_, connection, _):
            remaining = bytearray(frame(packet()))
            deadlines = []
            original = connection._io

            async def one_byte(*args):
                return bytes([remaining.pop(0)])

            async def inspect(operation, deadline):
                deadlines.append(deadline)
                return await original(operation, deadline)

            monkeypatch.setattr(connection._loop, "sock_recv", one_byte)
            monkeypatch.setattr(connection, "_io", inspect)
            deadline = due()
            assert (await connection.read_preflight(deadline=deadline)).kind == "START"
            assert len(deadlines) > 4 and set(deadlines) == {deadline}
            assert not remaining

    asyncio.run(check())


def test_concurrent_write_is_rejected_while_incoming_read_remains_usable(monkeypatch):
    async def check():
        async with pair() as (_, connection, peer):
            await asyncio.get_running_loop().sock_sendall(peer, frame(packet()))
            started, release = asyncio.Event(), asyncio.Event()

            async def stall(*args):
                started.set()
                await release.wait()

            monkeypatch.setattr(connection._loop, "sock_sendall", stall)
            write = asyncio.create_task(connection.send(b"synthetic", deadline=due()))
            await started.wait()
            with pytest.raises(TransportError):
                await connection.send(b"different", deadline=due())
            assert (await connection.read_preflight(deadline=due())).kind == "START"
            assert not connection.closed
            release.set()
            await write

    asyncio.run(check())


@pytest.mark.parametrize("cancel", [False, True])
def test_accept_timeout_or_cancellation_closes_listener(cancel):
    async def check():
        listener = await Listener.listen("127.0.0.1")
        try:
            accept = asyncio.create_task(
                listener.accept(deadline=due(0.02 if not cancel else 5))
            )
            await asyncio.sleep(0)
            if cancel:
                accept.cancel()
            with pytest.raises(asyncio.CancelledError if cancel else TransportError):
                await accept
            await listener.aclose()
            assert listener._socket.fileno() == -1 and listener._task.done()
        finally:
            await listener.aclose()

    asyncio.run(check())


def test_bind_failure_is_static_and_closes_allocated_socket(monkeypatch):
    async def check():
        closed = []

        class BrokenSocket:
            def setblocking(self, blocking):
                pass

            def bind(self, endpoint):
                assert endpoint == ("192.0.2.1", 0)
                raise OSError("SYNTHETIC_PRIVATE_VALUE")

            def close(self):
                closed.append(True)

        monkeypatch.setattr(socket, "socket", lambda *args: BrokenSocket())
        with pytest.raises(TransportError) as error:
            await Listener.listen("192.0.2.1")
        assert error.value.__context__ is None and closed == [True]
        assert "PRIVATE" not in str(error.value)

    asyncio.run(check())
