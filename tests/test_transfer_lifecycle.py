"""Synthetic LAN ownership/race tests; no real network, secrets or Watch storage."""

import asyncio

import pytest

import desktop_2fa.transfer.lifecycle as lifecycle
from desktop_2fa.transfer.pairing import Authenticated, PairingError
from desktop_2fa.transfer.session import Action, Event, Outcome, Phase
from desktop_2fa.transfer.transport import Endpoint
from desktop_2fa.transfer.watch_client import Snapshot
from tests.test_transfer_watch_client import WID, Connection, Native, offer


class Listener:
    def __init__(self):
        self.endpoint = Endpoint("127.0.0.1", 45678)
        self.connections = asyncio.Queue()
        self.closed = False
        self.joined = False
        self.active = None

    async def accept(self, *, deadline):
        self.active = await self.connections.get()
        return self.active

    def close(self):
        self.closed = True
        if self.active is not None:
            self.active.close()

    async def aclose(self):
        self.close()
        self.joined = True


class Advertisement:
    def __init__(self):
        self.closed = asyncio.Event()

    async def aclose(self):
        self.closed.set()


def setup(monkeypatch, *, advertise=True, changed=None):
    listener, advertisement, statuses = Listener(), Advertisement(), []

    async def listen(address):
        assert address == "127.0.0.1"
        return listener

    async def publish(endpoint, sid):
        assert endpoint == listener.endpoint and len(sid) == 32
        return advertisement

    async def code(prompt):
        pytest.fail("Synthetic authentication must not request a real code")

    monkeypatch.setattr(lifecycle.Listener, "listen", listen)
    monkeypatch.setattr(lifecycle.Advertisement, "publish", publish)
    transfer = lifecycle.Transfer(
        "127.0.0.1",
        offer(),
        library=object(),
        request_code=code,
        changed=changed or statuses.append,
        advertise=advertise,
    )
    return transfer, listener, advertisement, statuses


async def until(predicate):
    async with asyncio.timeout(2):
        while not predicate():
            await asyncio.sleep(0)


def test_lock_while_waiting_for_initial_peer_withdraws_and_joins(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        task = asyncio.create_task(transfer.run())
        await until(lambda: bool(statuses))
        assert statuses[-1].endpoint == listener.endpoint
        assert statuses[-1].advertised
        transfer.stop(locked=True)
        assert listener.closed and transfer.session.phase == Phase.ENDED
        assert transfer.session._offer is None
        result = await task
        assert advertisement.closed.is_set() and listener.joined
        assert result.conversation.outcome == Outcome.NOT_SAVED
        assert result.endpoint is None and not result.advertised
        assert result.problem is None and repr(result) == "Status(redacted)"

    asyncio.run(run())


def test_manual_mode_never_attempts_discovery(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(
            monkeypatch, advertise=False
        )

        async def publish(*args):
            pytest.fail("Manual mode must not publish discovery")

        monkeypatch.setattr(lifecycle.Advertisement, "publish", publish)
        task = asyncio.create_task(transfer.run())
        await until(lambda: bool(statuses))
        assert not statuses[-1].advertised
        transfer.stop()
        await task
        assert listener.joined and not advertisement.closed.is_set()

    asyncio.run(run())


@pytest.mark.parametrize("resource", ["listener", "advertisement", "authenticated"])
@pytest.mark.parametrize("external", [True, False])
def test_resource_returned_during_cancellation_is_registered_and_closed(
    monkeypatch, resource, external
):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        entered, release = asyncio.Event(), asyncio.Event()
        native = Native()
        connection = Connection()
        listener.connections.put_nowait(connection)
        owner = Authenticated(connection, transfer.session.session_id, WID)
        owner.channel = native

        async def late(value):
            entered.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                # Model a provider that completed acquisition just as cancellation arrived.
                return value
            return value

        async def listen(address):
            return await late(listener)

        async def publish(endpoint, sid):
            return await late(advertisement)

        async def authenticate(*args, **kwargs):
            return await late(owner)

        if resource == "listener":
            monkeypatch.setattr(lifecycle.Listener, "listen", listen)
        elif resource == "advertisement":
            monkeypatch.setattr(lifecycle.Advertisement, "publish", publish)
        else:
            monkeypatch.setattr(lifecycle, "authenticate", authenticate)
        task = asyncio.create_task(transfer.run())
        await entered.wait()
        if external:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        else:
            transfer.stop(locked=True)
            await task
        assert listener.closed and listener.joined
        if resource != "listener":
            assert advertisement.closed.is_set()
        if resource == "authenticated":
            assert native.closed and owner.channel is None
        assert transfer.session.phase == Phase.ENDED

    asyncio.run(run())


def test_discovery_failure_requires_explicit_new_manual_session(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)

        async def publish(*args):
            raise lifecycle.DiscoveryError()

        monkeypatch.setattr(lifecycle.Advertisement, "publish", publish)
        result = await transfer.run()
        assert listener.joined and listener.closed
        assert result.problem == lifecycle.Problem.DISCOVERY
        assert result.conversation.outcome == Outcome.NOT_SAVED
        assert not statuses[-1].advertised

    asyncio.run(run())


def test_initial_authentication_failure_is_terminal_without_retry(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        listener.connections.put_nowait(Connection())
        attempts = []

        async def authenticate(*args, **kwargs):
            attempts.append(kwargs)
            raise PairingError()

        monkeypatch.setattr(lifecycle, "authenticate", authenticate)
        result = await transfer.run()
        assert len(attempts) == 1
        assert attempts[0]["expires_at"] == transfer.session.termination_deadline
        assert result.problem == lifecycle.Problem.AUTHENTICATION
        assert listener.closed and advertisement.closed.is_set()

    asyncio.run(run())


def test_offline_rejects_unrelated_candidate_then_resumes_same_policy(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        for _ in range(3):
            listener.connections.put_nowait(Connection())
        native = Native()
        owners, conversations, attempts = [], [], []
        original_deadline = transfer.session.termination_deadline

        async def authenticate(connection, **kwargs):
            owner = Authenticated(connection, transfer.session.session_id, WID)
            owner.channel = native
            owners.append(owner)
            return owner

        async def resume(connection, *, previous, expires_at, accept):
            assert expires_at == original_deadline
            assert previous.connection.closed and previous.channel is native
            attempts.append(True)
            if len(attempts) == 1:
                connection.close()
                raise PairingError()
            assert accept()
            owner = Authenticated(connection, previous.session_id, previous.watch_id)
            owner.channel, previous.channel = previous.channel, None
            owners.append(owner)
            return owner

        class Conversation:
            def __init__(self, session, owner, changed):
                self.session, self.owner, self.changed = session, owner, changed
                conversations.append(self)

            def stop(self, **kwargs):
                self.owner.connection.close()

            async def run(self):
                session = self.session
                session.dispatch(
                    Event(Action.AUTHENTICATED, session.generation, session.session_id),
                    now=transfer._loop.time(),
                )
                if len(conversations) == 1:
                    self.owner.connection.close()
                    session.dispatch(
                        Event(Action.LOST, session.generation, session.session_id),
                        now=transfer._loop.time(),
                    )
                else:
                    assert session.generation == 2
                    session.dispatch(
                        Event(Action.END, session.generation, session.session_id),
                        now=transfer._loop.time(),
                    )
                return Snapshot(
                    session.session_id,
                    session.generation,
                    session.phase,
                    session.outcome,
                    None,
                    None,
                    None,
                )

        monkeypatch.setattr(lifecycle, "authenticate", authenticate)
        monkeypatch.setattr(lifecycle, "authenticate_resume", resume)
        monkeypatch.setattr(lifecycle, "Conversation", Conversation)
        result = await transfer.run()
        assert len(conversations) == len(owners) == len(attempts) == 2
        assert owners[0].channel is None and owners[1].channel is None
        assert native.closed and result.problem is None
        assert listener.joined and advertisement.closed.is_set()

    asyncio.run(run())


def test_stale_control_cannot_lock_and_current_control_locks_offline(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        task = asyncio.create_task(transfer.run())
        await until(lambda: bool(statuses))
        sid = transfer.session.session_id
        assert not transfer.post(Event(Action.LOCK, 99, sid))
        assert not transfer.post(Event(Action.LOCK, 1, "0" * 32))
        assert transfer.session.phase == Phase.AUTHENTICATING
        assert transfer.post(Event(Action.LOCK, 1, sid))
        await task
        assert not transfer.post(Event(Action.LOCK, 1, sid))
        assert listener.joined

    asyncio.run(run())


def test_callback_failure_closes_listener_without_provider_details(monkeypatch):
    async def run():
        def changed(status):
            raise RuntimeError("synthetic provider diagnostic")

        transfer, listener, advertisement, statuses = setup(
            monkeypatch, changed=changed
        )
        result = await transfer.run()
        assert result.problem == lifecycle.Problem.INTERNAL
        assert listener.joined and advertisement.closed.is_set()
        assert "diagnostic" not in repr(result)

    asyncio.run(run())


def test_withdrawal_does_not_wait_for_late_native_work(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        listener.connections.put_nowait(Connection())
        entered, release = asyncio.Event(), asyncio.Event()

        async def authenticate(connection, **kwargs):
            entered.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            raise PairingError()

        monkeypatch.setattr(lifecycle, "authenticate", authenticate)
        task = asyncio.create_task(transfer.run())
        await entered.wait()
        transfer.stop(locked=True)
        await asyncio.wait_for(advertisement.closed.wait(), 2)
        assert listener.closed and not task.done()
        release.set()
        result = await task
        assert result.problem is None
        assert listener.joined

    asyncio.run(run())


def test_repeated_cancellation_joins_cleanup_before_propagating(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        entered, release = asyncio.Event(), asyncio.Event()

        async def close():
            entered.set()
            await release.wait()
            listener.joined = True

        monkeypatch.setattr(listener, "aclose", close)
        task = asyncio.create_task(transfer.run())
        await until(lambda: bool(statuses))
        task.cancel()
        await entered.wait()
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done() and advertisement.closed.is_set()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert listener.joined

    asyncio.run(run())


def test_expiry_before_startup_opens_no_socket(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        transfer.session._expires = transfer._loop.time() - 1

        async def listen(*args):
            pytest.fail("An expired session must not open sockets")

        monkeypatch.setattr(lifecycle.Listener, "listen", listen)
        result = await transfer.run()
        assert result.conversation.phase == Phase.ENDED
        assert result.problem is None
        assert not advertisement.closed.is_set()

    asyncio.run(run())


def test_original_deadline_stops_waiting_peer(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        transfer.session._expires = transfer._loop.time() + 0.05
        async with asyncio.timeout(2):
            result = await transfer.run()
        assert result.conversation.phase == Phase.ENDED
        assert result.problem is None
        assert listener.closed and listener.joined and advertisement.closed.is_set()

    asyncio.run(run())


def test_failed_cleanup_does_not_skip_other_resources(monkeypatch):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)

        async def close():
            raise RuntimeError("synthetic cleanup diagnostic")

        monkeypatch.setattr(listener, "aclose", close)
        task = asyncio.create_task(transfer.run())
        await until(lambda: bool(statuses))
        transfer.stop()
        result = await task
        assert result.problem == lifecycle.Problem.CLEANUP
        assert advertisement.closed.is_set() and listener.closed

    asyncio.run(run())


@pytest.mark.parametrize("fail_resume", [False, True])
def test_offline_lock_or_accepted_tls_failure_closes_retained_owner(
    monkeypatch, fail_resume
):
    async def run():
        transfer, listener, advertisement, statuses = setup(monkeypatch)
        connection = Connection()
        listener.connections.put_nowait(connection)
        native = Native()

        async def authenticate(connection, **kwargs):
            owner = Authenticated(connection, transfer.session.session_id, WID)
            owner.channel = native
            return owner

        async def resume(connection, *, previous, accept, **kwargs):
            assert accept()
            await previous.aclose()
            connection.close()
            raise PairingError()

        class Conversation:
            def __init__(self, session, owner, changed):
                self.session, self.owner = session, owner

            def stop(self, **kwargs):
                self.owner.connection.close()

            async def run(self):
                session = self.session
                for action in [Action.AUTHENTICATED, Action.LOST]:
                    session.dispatch(
                        Event(action, session.generation, session.session_id),
                        now=transfer._loop.time(),
                    )
                self.owner.connection.close()
                return Snapshot(
                    session.session_id,
                    session.generation,
                    session.phase,
                    session.outcome,
                    None,
                    None,
                    None,
                )

        monkeypatch.setattr(lifecycle, "authenticate", authenticate)
        monkeypatch.setattr(lifecycle, "authenticate_resume", resume)
        monkeypatch.setattr(lifecycle, "Conversation", Conversation)
        task = asyncio.create_task(transfer.run())
        await until(
            lambda: transfer.session.phase == Phase.OFFLINE
            and transfer._conversation is None
        )
        if fail_resume:
            listener.connections.put_nowait(Connection())
        else:
            assert transfer.post(
                Event(
                    Action.LOCK,
                    transfer.session.generation,
                    transfer.session.session_id,
                )
            )
        result = await task
        assert native.closed and listener.joined and advertisement.closed.is_set()
        assert result.problem == (
            lifecycle.Problem.AUTHENTICATION if fail_resume else None
        )

    asyncio.run(run())
