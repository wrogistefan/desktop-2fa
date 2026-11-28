"""Synthetic authentication ownership/order tests, without real secrets."""

import asyncio
import base64
import threading

import pytest

from desktop_2fa.transfer.pairing import PairingError, authenticate
from desktop_2fa.transfer.protocol.codec import PROFILE
from desktop_2fa.transfer.protocol.messages import encode_message, parse_preflight

SID = "1" * 32
WID = "2" * 32


def incoming(kind: str, **values: object) -> bytes:
    return encode_message(
        {"v": 1, "type": kind, **values}, sender="watch", preflight=True
    )


class Connection:
    def __init__(self) -> None:
        self.accepted_at = asyncio.get_running_loop().time()
        self.frames = [
            incoming("START", profile=PROFILE, expected_sid=SID, wid=WID),
            incoming(
                "PAKE_A", sid=SID, wid=WID, message=base64.b64encode(b"A" * 32).decode()
            ),
        ]
        self.writes: list[bytes] = []
        self.sent: list[bytes] = []
        self.read_deadlines: list[float] = []
        self.closed = False

    async def read_preflight(self, *, deadline: float):
        self.read_deadlines.append(deadline)
        return parse_preflight(self.frames.pop(0), sender="watch")

    async def write_preflight(self, payload: bytes, *, deadline: float) -> None:
        assert asyncio.get_running_loop().time() < deadline
        self.writes.append(payload)

    async def send(self, payload: bytes, *, deadline: float) -> None:
        assert asyncio.get_running_loop().time() < deadline
        self.sent.append(payload)

    async def receive(self, *, deadline: float) -> bytes:
        assert asyncio.get_running_loop().time() < deadline
        return b"synthetic TLS input"

    async def aclose(self) -> None:
        self.closed = True

    def close(self) -> None:
        self.closed = True


class Channel:
    def __init__(self, caller: int) -> None:
        self.caller = caller
        self.events: list[str] = []
        self.closed = False
        self.round = 0
        self.output: list[bytes] = []

    def check(self, event: str) -> None:
        assert threading.get_ident() != self.caller
        self.events.append(event)

    def message(self) -> bytes:
        self.check("message")
        return b"B" * 32

    def finish(self, peer: bytes) -> None:
        self.check("finish")
        assert peer == b"A" * 32

    def start_tls(self) -> None:
        self.check("start")

    def step(self) -> bool:
        self.check("step")
        self.round += 1
        self.output = [b"synthetic TLS output"]
        return self.round == 2

    def drain(self) -> bytes:
        self.check("drain")
        return self.output.pop(0) if self.output else b""

    def feed(self, data: bytes) -> None:
        self.check("feed")
        assert data == b"synthetic TLS input"

    def close(self) -> None:
        self.check("close")
        self.closed = True


class Library:
    def __init__(self, channel: Channel) -> None:
        self.channel = channel
        self.created = 0

    def desktop(self, sid: bytes, wid: bytes, code: bytearray) -> Channel:
        self.channel.check("create")
        assert sid == bytes.fromhex(SID) and wid == bytes.fromhex(WID)
        assert code == bytearray(b"00123456")
        self.created += 1
        return self.channel


def test_authentication_orders_prompt_pake_tls_and_worker_ownership() -> None:
    async def run() -> None:
        connection = Connection()
        channel = Channel(threading.get_ident())
        library = Library(channel)
        code = bytearray(b"00123456")

        async def prompt(value):
            assert not connection.frames
            assert len(connection.writes) == 1
            assert not library.created
            assert value.session_id == SID and value.watch_id == WID
            assert repr(value) == "CodePrompt(redacted)"
            return code

        owner = await authenticate(
            connection,
            session_id=SID,
            expires_at=asyncio.get_running_loop().time() + 900,
            library=library,
            request_code=prompt,
        )
        assert code == b"\0" * 8
        assert channel.round == 2
        assert [
            parse_preflight(data, sender="desktop").kind for data in connection.writes
        ] == ["CHALLENGE", "PAKE_B"]
        assert connection.sent == [b"synthetic TLS output"] * 2
        assert channel.events[:4] == ["create", "message", "finish", "start"]
        assert not channel.closed and not connection.closed
        await owner.aclose()
        assert channel.closed and connection.closed

    asyncio.run(run())


@pytest.mark.parametrize("change", ["expected_sid", "sid", "wid", "kind"])
def test_wrong_identity_or_order_never_prompts_or_creates_native(change: str) -> None:
    async def run() -> None:
        connection = Connection()
        channel = Channel(threading.get_ident())
        library = Library(channel)
        if change == "expected_sid":
            connection.frames[0] = incoming(
                "START", profile=PROFILE, expected_sid="3" * 32, wid=WID
            )
        elif change == "kind":
            connection.frames.reverse()
        else:
            values = dict(
                sid=SID, wid=WID, message=base64.b64encode(b"A" * 32).decode()
            )
            values[change] = "3" * 32
            connection.frames[1] = incoming("PAKE_A", **values)

        async def prompt(value):
            pytest.fail("prompt before valid bound PAKE_A")

        with pytest.raises(PairingError) as error:
            await authenticate(
                connection,
                session_id=SID,
                expires_at=asyncio.get_running_loop().time() + 900,
                library=library,
                request_code=prompt,
            )
        assert error.value.__context__ is None
        assert connection.closed and library.created == 0

    asyncio.run(run())


def test_cancel_prompt_closes_without_native_or_pake_retry() -> None:
    async def run() -> None:
        connection = Connection()
        library = Library(Channel(threading.get_ident()))
        entered = asyncio.Event()

        async def prompt(value):
            entered.set()
            await asyncio.Event().wait()

        task = asyncio.create_task(
            authenticate(
                connection,
                session_id=SID,
                expires_at=asyncio.get_running_loop().time() + 900,
                library=library,
                request_code=prompt,
            )
        )
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert connection.closed and not library.created

    asyncio.run(run())


def test_cancel_during_native_create_joins_and_closes_new_handle() -> None:
    async def run() -> None:
        connection = Connection()
        channel = Channel(threading.get_ident())
        library = Library(channel)
        entered, release = threading.Event(), threading.Event()
        original = library.desktop

        def blocked(*args):
            entered.set()
            release.wait(timeout=3)
            return original(*args)

        library.desktop = blocked
        code = bytearray(b"00123456")

        async def prompt(value):
            return code

        task = asyncio.create_task(
            authenticate(
                connection,
                session_id=SID,
                expires_at=asyncio.get_running_loop().time() + 900,
                library=library,
                request_code=prompt,
            )
        )
        while not entered.is_set():
            await asyncio.sleep(0.001)
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
        assert connection.closed
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert connection.closed and channel.closed
        assert code == b"\0" * 8
        assert len(connection.writes) == 1

    asyncio.run(run())


@pytest.mark.parametrize(
    "value",
    [
        b"00123456",
        bytearray(b"1234567"),
        bytearray(b"123456789"),
        bytearray(b"0012 456"),
    ],
)
def test_invalid_code_never_creates_native_and_mutable_input_is_cleared(value) -> None:
    async def run() -> None:
        connection = Connection()
        library = Library(Channel(threading.get_ident()))

        async def prompt(metadata):
            return value

        with pytest.raises(PairingError):
            await authenticate(
                connection,
                session_id=SID,
                expires_at=asyncio.get_running_loop().time() + 900,
                library=library,
                request_code=prompt,
            )
        assert not library.created and connection.closed
        if type(value) is bytearray:
            assert value == b"\0" * len(value)

    asyncio.run(run())


@pytest.mark.parametrize("operation", ["finish", "step", "drain"])
def test_native_failure_is_terminal_and_has_no_provider_context(
    operation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*args):
        raise RuntimeError("synthetic native failure detail")

    async def run() -> None:
        connection = Connection()
        channel = Channel(threading.get_ident())
        library = Library(channel)
        monkeypatch.setattr(channel, operation, broken)
        code = bytearray(b"00123456")

        async def prompt(metadata):
            return code

        with pytest.raises(PairingError) as error:
            await authenticate(
                connection,
                session_id=SID,
                expires_at=asyncio.get_running_loop().time() + 900,
                library=library,
                request_code=prompt,
            )
        assert error.value.__context__ is None
        assert str(error.value) == "Transfer authentication failed"
        assert code == b"\0" * 8
        assert connection.closed and channel.closed and library.created == 1
        if operation == "finish":
            assert len(connection.writes) == 1

    asyncio.run(run())


def test_original_session_expiry_caps_code_wait() -> None:
    async def run() -> None:
        connection = Connection()
        library = Library(Channel(threading.get_ident()))
        expiry = asyncio.get_running_loop().time() + 0.02

        async def prompt(metadata):
            assert metadata.deadline == expiry
            await asyncio.Event().wait()

        with pytest.raises(PairingError):
            await authenticate(
                connection,
                session_id=SID,
                expires_at=expiry,
                library=library,
                request_code=prompt,
            )
        assert not library.created and connection.closed
        assert all(deadline == expiry for deadline in connection.read_deadlines)

    asyncio.run(run())


def test_manual_start_accepts_null_sid_without_trusting_it() -> None:
    async def run() -> None:
        connection = Connection()
        connection.frames[0] = incoming(
            "START", profile=PROFILE, expected_sid=None, wid=WID
        )
        library = Library(Channel(threading.get_ident()))

        async def prompt(metadata):
            return bytearray(b"00123456")

        async with await authenticate(
            connection,
            session_id=SID,
            expires_at=asyncio.get_running_loop().time() + 900,
            library=library,
            request_code=prompt,
        ):
            assert library.channel.round == 2

    asyncio.run(run())


def test_queued_participant_does_not_get_a_new_start_budget() -> None:
    async def run() -> None:
        connection = Connection()
        connection.accepted_at -= 6
        library = Library(Channel(threading.get_ident()))

        async def prompt(metadata):
            pytest.fail("expired START must never prompt")

        with pytest.raises(PairingError):
            await authenticate(
                connection,
                session_id=SID,
                expires_at=asyncio.get_running_loop().time() + 900,
                library=library,
                request_code=prompt,
            )
        assert len(connection.frames) == 2
        assert connection.closed and not library.created

    asyncio.run(run())
