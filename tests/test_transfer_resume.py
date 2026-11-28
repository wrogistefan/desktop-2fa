"""Synthetic ownership/policy gates for incoming retained-credential attempts."""

import asyncio
import threading

import pytest

from desktop_2fa.transfer.pairing import (
    Authenticated,
    PairingError,
    authenticate_resume,
)
from desktop_2fa.transfer.protocol.codec import PROFILE
from desktop_2fa.transfer.protocol.messages import parse_preflight
from tests.test_transfer_pairing import SID, WID, Channel, Connection, incoming


def setup():
    old, connection = Connection(), Connection()
    old.close()
    channel = Channel(threading.get_ident())
    previous = Authenticated(old, SID, WID)
    previous.channel = channel
    connection.frames = [incoming("RESUME", profile=PROFILE, sid=SID, wid=WID)]
    return previous, channel, connection, asyncio.get_running_loop().time() + 900


def test_fresh_tls_moves_one_native_owner_without_another_pake() -> None:
    async def run() -> None:
        previous, channel, connection, expiry = setup()
        accepted = []

        def accept() -> bool:
            assert not connection.writes
            assert previous.channel is channel
            accepted.append(True)
            return True

        owner = await authenticate_resume(
            connection, previous=previous, expires_at=expiry, accept=accept
        )
        assert previous.channel is None and owner.channel is channel
        assert len(accepted) == 1
        assert channel.events[0] == "start" and channel.events.count("step") == 2
        assert not {"create", "message", "finish"}.intersection(channel.events)
        assert [
            parse_preflight(data, sender="desktop").kind for data in connection.writes
        ] == ["RESUME_OK"]
        await owner.aclose()
        await previous.aclose()
        assert owner.channel is None and channel.events.count("close") == 1

    asyncio.run(run())


@pytest.mark.parametrize(
    "change", ["sid", "wid", "kind", "profile", "busy", "missing", "old-start"]
)
def test_unrelated_or_invalid_attempt_cannot_take_retained_credential(
    change: str,
) -> None:
    async def run() -> None:
        previous, channel, connection, expiry = setup()
        data = dict(profile=PROFILE, sid=SID, wid=WID)
        if change in {"sid", "wid"}:
            data[change] = "3" * 32
            connection.frames = [incoming("RESUME", **data)]
        elif change == "kind":
            connection.frames = [
                incoming("START", profile=PROFILE, expected_sid=SID, wid=WID)
            ]
        elif change == "profile":
            connection.frames = [
                b'{"v":1,"type":"RESUME","profile":"wrong","sid":"'
                + SID.encode()
                + b'","wid":"'
                + WID.encode()
                + b'"}'
            ]
        elif change == "busy":
            previous.connection.closed = False
        elif change == "missing":
            previous.channel = None
        else:
            connection.accepted_at -= 6

        def accept() -> bool:
            pytest.fail("invalid attempt must not reach session acceptance")

        with pytest.raises(PairingError) as error:
            await authenticate_resume(
                connection, previous=previous, expires_at=expiry, accept=accept
            )
        assert error.value.__context__ is None
        assert connection.closed and not connection.writes and not channel.events
        assert previous.channel is (None if change == "missing" else channel)
        await previous.aclose()

    asyncio.run(run())


def test_policy_rejection_preserves_credential_and_sends_no_ack() -> None:
    async def run() -> None:
        previous, channel, connection, expiry = setup()
        with pytest.raises(PairingError):
            await authenticate_resume(
                connection, previous=previous, expires_at=expiry, accept=lambda: False
            )
        assert previous.channel is channel
        assert not connection.writes and not channel.events
        await previous.aclose()

    asyncio.run(run())


def test_expiry_destroys_retained_credential_without_tls() -> None:
    async def run() -> None:
        previous, channel, connection, expiry = setup()
        with pytest.raises(PairingError):
            await authenticate_resume(
                connection,
                previous=previous,
                expires_at=asyncio.get_running_loop().time() - 1,
                accept=lambda: True,
            )
        assert previous.channel is None and channel.closed
        assert connection.closed and not connection.writes
        assert channel.events == ["close"]

    asyncio.run(run())


def test_cancel_before_acceptance_destroys_original_credential(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run() -> None:
        previous, channel, connection, expiry = setup()
        waiting = asyncio.Event()

        async def block(**kwargs):
            waiting.set()
            await asyncio.Event().wait()

        monkeypatch.setattr(connection, "read_preflight", block)
        task = asyncio.create_task(
            authenticate_resume(
                connection, previous=previous, expires_at=expiry, accept=lambda: True
            )
        )
        await waiting.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert previous.channel is None and channel.closed and connection.closed

    asyncio.run(run())


def test_tls_failure_closes_transferred_credential_without_restarting_pake(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run() -> None:
        previous, channel, connection, expiry = setup()

        def fail():
            raise RuntimeError("synthetic TLS provider detail")

        monkeypatch.setattr(channel, "step", fail)
        with pytest.raises(PairingError) as error:
            await authenticate_resume(
                connection, previous=previous, expires_at=expiry, accept=lambda: True
            )
        assert error.value.__context__ is None
        assert previous.channel is None and channel.closed and connection.closed
        assert channel.events == ["start", "close"]
        assert len(connection.writes) == 1

    asyncio.run(run())


def test_concurrent_candidates_cannot_share_one_retained_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run() -> None:
        previous, channel, first, expiry = setup()
        second = Connection()
        second.frames = [incoming("RESUME", profile=PROFILE, sid=SID, wid=WID)]
        waiting = 0
        both_waiting, release = asyncio.Event(), asyncio.Event()
        accepts = []

        def accept() -> bool:
            accepts.append(True)
            return True

        def delayed(original):
            async def read(**kwargs):
                nonlocal waiting
                waiting += 1
                if waiting == 2:
                    both_waiting.set()
                await release.wait()
                return await original(**kwargs)

            return read

        monkeypatch.setattr(first, "read_preflight", delayed(first.read_preflight))
        monkeypatch.setattr(second, "read_preflight", delayed(second.read_preflight))
        tasks = [
            asyncio.create_task(
                authenticate_resume(
                    first, previous=previous, expires_at=expiry, accept=accept
                )
            ),
            asyncio.create_task(
                authenticate_resume(
                    second, previous=previous, expires_at=expiry, accept=accept
                )
            ),
        ]
        async with asyncio.timeout(2):
            await both_waiting.wait()
        release.set()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        owners = [value for value in results if isinstance(value, Authenticated)]
        assert len(owners) == 1
        assert sum(isinstance(value, PairingError) for value in results) == 1
        assert channel.events.count("start") == 1 and previous.channel is None
        assert len(accepts) == 1
        await owners[0].aclose()

    asyncio.run(run())


def test_failed_cleanup_scheduling_retains_owner_for_a_later_close(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import desktop_2fa.transfer.pairing as pairing

    original = pairing._worker

    async def fail(operation, abort=None):
        raise MemoryError("synthetic scheduling failure")

    async def run() -> None:
        previous, channel, connection, expiry = setup()
        monkeypatch.setattr(pairing, "_worker", fail)
        with pytest.raises(MemoryError):
            await previous.aclose()
        assert previous.channel is None and not channel.closed
        # Closing owners are no longer eligible for RESUME.
        with pytest.raises(PairingError):
            await authenticate_resume(
                connection, previous=previous, expires_at=expiry, accept=lambda: True
            )
        monkeypatch.setattr(pairing, "_worker", original)
        await previous.aclose()
        assert channel.closed and channel.events.count("close") == 1

    asyncio.run(run())
