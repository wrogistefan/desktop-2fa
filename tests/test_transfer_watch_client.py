"""Synthetic stream actor tests; no TLS/network/Watch-storage claims."""

import asyncio
import threading

import pytest

import desktop_2fa.transfer.watch_client as client
from desktop_2fa.transfer.pairing import Authenticated
from desktop_2fa.transfer.protocol.codec import json_bytes, parse_offer
from desktop_2fa.transfer.protocol.messages import parse_application
from desktop_2fa.transfer.session import Action, Event, Outcome, Phase, Session
from desktop_2fa.transfer.stream import Failure, StreamError

SID, WID, TX, ITEM = "1" * 32, "2" * 32, "3" * 32, "4" * 32


def payload(kind: str, **values: object) -> bytes:
    return json_bytes({"v": 1, "type": kind, **values})


def offer():
    return parse_offer(
        b" \n"
        + payload(
            "OFFER",
            transfer_id=TX,
            accounts=[
                {
                    "item_id": ITEM,
                    "kind": "totp",
                    "issuer": "Synthetic",
                    "account": "synthetic",
                    "secret": "AA",
                    "algorithm": "SHA1",
                    "digits": 6,
                    "period": 30,
                }
            ],
        )
        + b"\n"
    )


class Connection:
    closed = False

    def close(self) -> None:
        self.closed = True

    async def aclose(self) -> None:
        self.close()


class Native:
    def __init__(self) -> None:
        self.caller = threading.get_ident()
        self.closed = False
        self.disconnected = 0

    def close(self) -> None:
        assert threading.get_ident() != self.caller
        self.closed = True

    def disconnect(self) -> None:
        assert threading.get_ident() != self.caller
        self.disconnected += 1


class Stream:
    def __init__(self, owner) -> None:
        self.owner = owner
        self.failure = None
        self.incoming = asyncio.Queue()
        self.sent = asyncio.Queue()
        self.block = asyncio.Event()
        self.block.set()
        self.closed = False

    def close(self) -> None:
        self.closed = True
        self.owner.connection.close()

    async def aclose(self) -> None:
        self.close()

    async def read_frame(self, *, deadline: float) -> bytes:
        async with asyncio.timeout_at(deadline):
            value = await self.incoming.get()
        if isinstance(value, Failure):
            self.failure = value
            raise StreamError(value)
        return value

    async def write_frame(self, value: bytes, *, deadline: float) -> None:
        self.sent.put_nowait(value)
        async with asyncio.timeout_at(deadline):
            await self.block.wait()


def setup(monkeypatch, changed=None):
    monkeypatch.setattr(client, "Stream", Stream)
    source = offer()
    session = Session(SID, source, now=asyncio.get_running_loop().time())
    owner = Authenticated(Connection(), SID, WID)
    native = Native()
    owner.channel = native
    snapshots = []
    conversation = client.Conversation(session, owner, changed or snapshots.append)
    return conversation, session, source, owner, native, snapshots


async def hello(conversation):
    stream = conversation._stream
    stream.incoming.put_nowait(payload("HELLO", session_id=SID))
    ready = await asyncio.wait_for(stream.sent.get(), 2)
    offered = await asyncio.wait_for(stream.sent.get(), 2)
    assert parse_application(ready, sender="desktop").kind == "READY"
    return offered


def test_matching_result_is_saved_and_exact_frozen_offer_is_sent(monkeypatch) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        assert await hello(conversation) == source.payload
        conversation._stream.incoming.put_nowait(
            payload(
                "RESULT",
                transfer_id=TX,
                offer_sha256=source.sha256,
                added_item_ids=[ITEM],
                skipped_item_ids=[],
            )
        )
        async with asyncio.timeout(2):
            while session.phase != Phase.CONFIRMED:
                await asyncio.sleep(0)
        assert conversation.post(Event(Action.END, session.generation, SID))
        result = await task
        assert result.phase == Phase.ENDED and result.outcome == Outcome.SAVED
        assert result.receipt.added == (ITEM,)
        assert owner.channel is None and native.closed
        assert not native.disconnected and conversation._stream.closed
        assert repr(result) == "Snapshot(redacted)"
        assert not conversation.post(Event(Action.STATUS, session.generation, SID))

    asyncio.run(run())


@pytest.mark.parametrize("offered", [False, True])
def test_transport_loss_joins_and_retains_only_disconnected_credential(
    monkeypatch, offered
) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        if offered:
            await hello(conversation)
        conversation._stream.incoming.put_nowait(Failure.TRANSPORT)
        result = await asyncio.wait_for(task, 2)
        assert result.phase == Phase.OFFLINE
        assert result.outcome == (Outcome.UNKNOWN if offered else Outcome.NOT_SAVED)
        assert result.generation == 2
        assert (
            owner.channel is native and native.disconnected == 1 and not native.closed
        )
        await owner.aclose()

    asyncio.run(run())


@pytest.mark.parametrize(
    "failure", [Failure.NATIVE, Failure.PROTOCOL, Failure.INTERNAL]
)
def test_fatal_stream_failure_ends_instead_of_retaining_credential(
    monkeypatch, failure
) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        await hello(conversation)
        conversation._stream.incoming.put_nowait(failure)
        result = await asyncio.wait_for(task, 2)
        assert result.phase == Phase.ENDED and result.outcome == Outcome.UNKNOWN
        assert owner.channel is None and native.closed and native.disconnected == 0

    asyncio.run(run())


def test_lock_during_blocked_write_closes_immediately_and_clears_offer(
    monkeypatch,
) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        conversation._stream.block.clear()
        task = asyncio.create_task(conversation.run())
        conversation._stream.incoming.put_nowait(payload("HELLO", session_id=SID))
        await asyncio.wait_for(conversation._stream.sent.get(), 2)
        conversation.stop(locked=True)
        assert conversation._stream.closed and session.phase == Phase.ENDED
        assert session._offer is None
        result = await asyncio.wait_for(task, 2)
        assert result.outcome == Outcome.UNKNOWN and native.closed
        assert conversation._stream.sent.empty()

    asyncio.run(run())


def test_external_cancel_joins_owned_tasks_and_closes_native(monkeypatch) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert session.phase == Phase.ENDED and session._offer is None
        assert native.closed and owner.channel is None
        assert not [
            child
            for child in asyncio.all_tasks()
            if child is not asyncio.current_task() and not child.done()
        ]

    asyncio.run(run())


def test_changed_callback_failure_is_terminal_without_provider_details(
    monkeypatch,
) -> None:
    async def run() -> None:
        def broken(snapshot):
            raise RuntimeError("synthetic UI provider detail")

        conversation, session, source, owner, native, snapshots = setup(
            monkeypatch, broken
        )
        result = await conversation.run()
        assert result.phase == Phase.ENDED and result.outcome == Outcome.NOT_SAVED
        assert result.problem == client.Problem.INTERNAL and native.closed

    asyncio.run(run())


def test_review_is_not_saved_and_cancel_requires_matching_ack(monkeypatch) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        await hello(conversation)
        conversation._stream.incoming.put_nowait(
            payload(
                "REVIEW",
                transfer_id=TX,
                offer_sha256=source.sha256,
                added_item_ids=[ITEM],
                skipped_item_ids=[],
            )
        )
        async with asyncio.timeout(2):
            while session.phase != Phase.REVIEW:
                await asyncio.sleep(0)
        assert session.outcome == Outcome.UNKNOWN and session.receipt is None
        assert conversation.post(Event(Action.CANCEL, session.generation, SID))
        cancel = await asyncio.wait_for(conversation._stream.sent.get(), 2)
        assert parse_application(cancel, sender="desktop").kind == "CANCEL"
        assert session.outcome == Outcome.UNKNOWN
        conversation._stream.incoming.put_nowait(payload("CANCELLED", transfer_id=TX))
        result = await asyncio.wait_for(task, 2)
        assert result.outcome == Outcome.NOT_SAVED and native.closed

    asyncio.run(run())


def test_stale_controls_and_invalid_local_phase_do_not_end_new_state(
    monkeypatch,
) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        assert not conversation.post(
            Event(Action.RECEIVE, 1, SID, b"synthetic forbidden input")
        )
        assert conversation.post(Event(Action.CANCEL, 1, "5" * 32))
        assert conversation.post(Event(Action.CANCEL, 99, SID))
        assert conversation.post(Event(Action.STATUS, 1, SID))
        task = asyncio.create_task(conversation.run())
        assert await hello(conversation) == source.payload
        assert session.phase == Phase.REPLY
        conversation.stop()
        await task

    asyncio.run(run())


def test_authenticated_ping_flood_cannot_grow_outgoing_queue_unbounded(
    monkeypatch,
) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        conversation._stream.block.clear()
        task = asyncio.create_task(conversation.run())
        conversation._stream.incoming.put_nowait(payload("HELLO", session_id=SID))
        await asyncio.wait_for(conversation._stream.sent.get(), 2)
        for _ in range(20):
            conversation._stream.incoming.put_nowait(payload("PING"))
        result = await asyncio.wait_for(task, 2)
        assert result.phase == Phase.ENDED and result.problem == client.Problem.PROTOCOL
        assert result.outcome == Outcome.UNKNOWN and native.closed
        assert not conversation._outgoing

    asyncio.run(run())


def test_heartbeat_tick_does_not_replace_complete_frame_deadline(monkeypatch) -> None:
    async def run() -> None:
        loop = asyncio.get_running_loop()
        original = loop.time
        offset = [0.0]
        monkeypatch.setattr(loop, "time", lambda: original() + offset[0])
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        try:
            await hello(conversation)
            conversation._stream.incoming.put_nowait(
                payload(
                    "REVIEW",
                    transfer_id=TX,
                    offer_sha256=source.sha256,
                    added_item_ids=[ITEM],
                    skipped_item_ids=[],
                )
            )
            async with asyncio.timeout(2):
                while session.phase != Phase.REVIEW:
                    await asyncio.sleep(0)
            frame_deadline = session.receive_deadline
            offset[0] += 10.1
            ping = await asyncio.wait_for(conversation._stream.sent.get(), 2)
            assert parse_application(ping, sender="desktop").kind == "PING"
            assert session.receive_deadline == frame_deadline
            assert not conversation._stream.closed and native.disconnected == 0
        finally:
            conversation.stop()
            await task

    asyncio.run(run())


def test_authenticated_reconnect_sends_status_before_explicit_identical_retry(
    monkeypatch,
) -> None:
    async def run() -> None:
        first, session, source, previous, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(first.run())
        assert await hello(first) == source.payload
        original_expiry = session.termination_deadline
        first._stream.incoming.put_nowait(Failure.TRANSPORT)
        await task
        assert session.phase == Phase.OFFLINE
        session.dispatch(
            Event(Action.RESUME, session.generation, SID),
            now=asyncio.get_running_loop().time(),
        )
        owner = Authenticated(Connection(), SID, WID)
        owner.channel, previous.channel = previous.channel, None
        # Fake stream represents the separately tested fresh full-TLS gate.
        second = client.Conversation(session, owner, snapshots.append)
        task = asyncio.create_task(second.run())
        second._stream.incoming.put_nowait(payload("HELLO", session_id=SID))
        ready = await asyncio.wait_for(second._stream.sent.get(), 2)
        status = await asyncio.wait_for(second._stream.sent.get(), 2)
        assert parse_application(ready, sender="desktop").kind == "READY"
        assert parse_application(status, sender="desktop").kind == "STATUS"
        first.stop(locked=True)  # A finished generation cannot terminate this one.
        assert session.phase == Phase.STATUS
        assert second._stream.sent.empty()
        second._stream.incoming.put_nowait(payload("UNKNOWN", transfer_id=TX))
        async with asyncio.timeout(2):
            while session.phase != Phase.RETRY:
                await asyncio.sleep(0)
        assert session.outcome == Outcome.UNKNOWN
        assert session.termination_deadline == original_expiry
        assert second.post(Event(Action.RETRY, session.generation, SID))
        assert await asyncio.wait_for(second._stream.sent.get(), 2) == source.payload
        second._stream.incoming.put_nowait(
            payload(
                "RESULT",
                transfer_id=TX,
                offer_sha256=source.sha256,
                added_item_ids=[ITEM],
                skipped_item_ids=[],
            )
        )
        async with asyncio.timeout(2):
            while session.phase != Phase.CONFIRMED:
                await asyncio.sleep(0)
        second.stop()
        result = await task
        assert result.outcome == Outcome.SAVED and native.closed

    asyncio.run(run())


def test_disconnect_failure_ends_credential_instead_of_advertising_resume(
    monkeypatch,
) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)

        def fail():
            raise RuntimeError("synthetic native disconnect detail")

        monkeypatch.setattr(native, "disconnect", fail)
        task = asyncio.create_task(conversation.run())
        await hello(conversation)
        conversation._stream.incoming.put_nowait(Failure.TRANSPORT)
        result = await asyncio.wait_for(task, 2)
        assert result.phase == Phase.ENDED and result.problem == client.Problem.NATIVE
        assert (
            result.outcome == Outcome.UNKNOWN
            and native.closed
            and owner.channel is None
        )

    asyncio.run(run())


def test_fatal_reason_during_concurrent_shutdown_overrides_transport_loss(
    monkeypatch,
) -> None:
    async def run() -> None:
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        original = conversation._stream.write_frame
        conversation._stream.block.clear()

        async def write(*args, **kwargs):
            try:
                await original(*args, **kwargs)
            except asyncio.CancelledError:
                conversation._stream.failure = Failure.PROTOCOL
                raise

        monkeypatch.setattr(conversation._stream, "write_frame", write)
        task = asyncio.create_task(conversation.run())
        conversation._stream.incoming.put_nowait(payload("HELLO", session_id=SID))
        await asyncio.wait_for(conversation._stream.sent.get(), 2)
        conversation._stream.incoming.put_nowait(Failure.TRANSPORT)
        result = await asyncio.wait_for(task, 2)
        assert result.phase == Phase.ENDED and result.problem == client.Problem.PROTOCOL
        assert native.disconnected == 0 and native.closed and owner.channel is None

    asyncio.run(run())


def test_local_cancel_shortens_pending_review_read_budget(monkeypatch) -> None:
    async def run() -> None:
        loop = asyncio.get_running_loop()
        original = loop.time
        offset = [0.0]
        monkeypatch.setattr(loop, "time", lambda: original() + offset[0])
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        await hello(conversation)
        conversation._stream.incoming.put_nowait(
            payload(
                "REVIEW",
                transfer_id=TX,
                offer_sha256=source.sha256,
                added_item_ids=[ITEM],
                skipped_item_ids=[],
            )
        )
        async with asyncio.timeout(2):
            while session.phase != Phase.REVIEW:
                await asyncio.sleep(0)
        assert conversation.post(Event(Action.CANCEL, session.generation, SID))
        cancel = await asyncio.wait_for(conversation._stream.sent.get(), 2)
        assert parse_application(cancel, sender="desktop").kind == "CANCEL"
        offset[0] += 15.1
        result = await asyncio.wait_for(task, 2)
        assert result.phase == Phase.OFFLINE and result.outcome == Outcome.UNKNOWN
        assert native.disconnected == 1 and conversation._stream.closed
        session.dispatch(Event(Action.END, session.generation, SID), now=loop.time())
        await owner.aclose()

    asyncio.run(run())


def test_peer_refusal_survives_conversation_cleanup(monkeypatch):
    from desktop_2fa.transfer.protocol.codec import ErrorCode

    async def run():
        conversation, session, source, owner, native, snapshots = setup(monkeypatch)
        task = asyncio.create_task(conversation.run())
        await hello(conversation)
        conversation._stream.incoming.put_nowait(
            payload("ERROR", code="VAULT_LOCKED", transfer_id=TX)
        )
        result = await asyncio.wait_for(task, 2)
        assert result.rejection_code == ErrorCode.VAULT_LOCKED
        assert result.outcome == Outcome.UNKNOWN
        assert snapshots[-1].rejection_code == ErrorCode.VAULT_LOCKED
        assert native.closed and session._offer is None

    asyncio.run(run())
