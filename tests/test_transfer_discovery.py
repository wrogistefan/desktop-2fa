"""Synthetic providers only: these tests never emit multicast packets."""

import asyncio
import socket
import sys
from types import ModuleType, SimpleNamespace

import pytest

from desktop_2fa.transfer.discovery import (
    SERVICE,
    Advertisement,
    DiscoveryError,
    Interface,
    interfaces,
)
from desktop_2fa.transfer.transport import Endpoint

SID = "0123456789abcdef0123456789abcdef"


class Provider:
    instances: list["Provider"] = []

    def __init__(self, **kwargs: object) -> None:
        self.options = kwargs
        self.closed = 0
        self.forced = 0
        self.fail = False
        self.block = False
        self.registered = asyncio.Event()
        self.release = asyncio.Event()
        self.zeroconf = SimpleNamespace(close=self.force)
        self.instances.append(self)

    def force(self) -> None:
        self.forced += 1

    async def async_register_service(
        self, info: object, **kwargs: object
    ) -> asyncio.Task[None]:
        self.info = info
        self.registration = kwargs
        self.registered.set()
        if self.fail:
            raise RuntimeError("synthetic provider detail")
        return asyncio.create_task(self.announce())

    async def announce(self) -> None:
        if self.block:
            await self.release.wait()
        self.announced = True

    async def async_close(self) -> None:
        self.closed += 1
        if self.fail:
            raise RuntimeError("synthetic provider detail")


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> type[Provider]:
    Provider.instances = []
    zc = ModuleType("zeroconf")
    zc.ServiceInfo = lambda *args, **kwargs: SimpleNamespace(args=args, **kwargs)  # type: ignore[attr-defined]
    zc.IPVersion = SimpleNamespace(V4Only="v4")  # type: ignore[attr-defined]
    aio = ModuleType("zeroconf.asyncio")
    aio.AsyncZeroconf = Provider  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "zeroconf", zc)
    monkeypatch.setitem(sys.modules, "zeroconf.asyncio", aio)
    return Provider


def test_exact_records_and_single_explicit_interface(provider: type[Provider]) -> None:
    async def run() -> None:
        # Public addresses must not be classified as untrusted merely by range.
        async with await Advertisement.publish(
            Endpoint("203.0.113.5", 12345), SID
        ) as owner:
            assert repr(owner) == "Advertisement(redacted)"
            instance = provider.instances[0]
            assert instance.options == {
                "interfaces": ["203.0.113.5"],
                "ip_version": "v4",
                "apple_p2p": False,
            }
            assert instance.info.args == (SERVICE, "D2FA-01234567." + SERVICE)
            assert instance.info.server == "D2FA-01234567.local."
            assert instance.info.addresses == [socket.inet_aton("203.0.113.5")]
            assert instance.info.port == 12345
            assert instance.info.properties == {
                b"v": b"1",
                b"sid": SID.encode(),
                b"auth": b"D2FA-SPAKE2-BSSL1",
            }
            assert instance.registration == {"allow_name_change": False}
            assert instance.announced
        await owner.aclose()
        assert instance.closed == 1
        assert instance.forced == 0

    asyncio.run(run())


@pytest.mark.parametrize(
    "endpoint,sid",
    [
        (Endpoint("0.0.0.0", 1), SID),
        (Endpoint("224.0.0.1", 1), SID),
        (Endpoint("::1", 1), SID),
        (Endpoint("host.local", 1), SID),
        (Endpoint("192.0.2.1", 0), SID),
        (Endpoint("192.0.2.1", 65536), SID),
        (Endpoint("192.0.2.1", True), SID),
        (Endpoint("192.0.2.1", 1), "A" * 32),
    ],
)
def test_invalid_metadata_creates_no_provider(
    provider: type[Provider], endpoint: Endpoint, sid: str
) -> None:
    with pytest.raises(DiscoveryError):
        asyncio.run(Advertisement.publish(endpoint, sid))
    assert not provider.instances


def test_registration_failure_closes_and_redacts(
    provider: type[Provider], monkeypatch: pytest.MonkeyPatch
) -> None:
    original = Provider.__init__

    def failing(self: Provider, **kwargs: object) -> None:
        original(self, **kwargs)
        self.fail = True

    monkeypatch.setattr(Provider, "__init__", failing)
    with pytest.raises(DiscoveryError) as error:
        asyncio.run(Advertisement.publish(Endpoint("192.0.2.1", 42), SID))
    assert str(error.value) == "Transfer discovery unavailable"
    assert error.value.__context__ is None
    assert provider.instances[0].closed == 1
    assert provider.instances[0].forced == 1


def test_cancel_during_second_announcement_joins_cleanup(
    provider: type[Provider], monkeypatch: pytest.MonkeyPatch
) -> None:
    original = Provider.__init__

    def blocking(self: Provider, **kwargs: object) -> None:
        original(self, **kwargs)
        self.block = True

    monkeypatch.setattr(Provider, "__init__", blocking)

    async def run() -> None:
        task = asyncio.create_task(
            Advertisement.publish(Endpoint("192.0.2.1", 42), SID)
        )
        await asyncio.sleep(0)
        instance = provider.instances[0]
        await instance.registered.wait()
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert instance.closed == 1
        assert not [
            child
            for child in asyncio.all_tasks()
            if child is not asyncio.current_task() and not child.done()
        ]

    asyncio.run(run())


def test_interface_query_filters_and_runs_off_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import threading

    module = ModuleType("ifaddr")
    caller = threading.get_ident()

    def adapters() -> list[SimpleNamespace]:
        assert threading.get_ident() != caller
        return [
            SimpleNamespace(
                nice_name="synthetic LAN",
                ips=[
                    SimpleNamespace(ip=ip)
                    for ip in (
                        "127.0.0.1",
                        "0.0.0.0",
                        "224.0.0.1",
                        "255.255.255.255",
                        ("::1", 0, 0),
                        "192.0.2.10",
                        "203.0.113.7",
                        "192.0.2.10",
                    )
                ],
            ),
            SimpleNamespace(
                nice_name="synthetic VPN", ips=[SimpleNamespace(ip="198.51.100.2")]
            ),
        ]

    module.get_adapters = adapters  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ifaddr", module)
    assert asyncio.run(interfaces()) == (
        Interface("synthetic LAN", "192.0.2.10"),
        Interface("synthetic LAN", "203.0.113.7"),
        Interface("synthetic VPN", "198.51.100.2"),
    )


def test_interface_failure_is_static(monkeypatch: pytest.MonkeyPatch) -> None:
    module = ModuleType("ifaddr")

    def fail() -> None:
        raise OSError("synthetic OS detail")

    module.get_adapters = fail  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ifaddr", module)
    with pytest.raises(DiscoveryError) as error:
        asyncio.run(interfaces())
    assert error.value.__context__ is None


def test_missing_optional_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "zeroconf", None)
    with pytest.raises(DiscoveryError) as error:
        asyncio.run(Advertisement.publish(Endpoint("192.0.2.1", 42), SID))
    assert error.value.__context__ is None


@pytest.mark.parametrize("failure", [False, True])
def test_repeated_cancel_waits_for_private_shutdown(
    provider: type[Provider], monkeypatch: pytest.MonkeyPatch, failure: bool
) -> None:
    started = None
    release = None

    async def close(self: Provider) -> None:
        self.closed += 1
        started.set()
        await release.wait()
        if failure:
            raise RuntimeError("synthetic cleanup detail")

    def force(self: Provider) -> None:
        raise OSError("synthetic socket detail")

    monkeypatch.setattr(Provider, "async_close", close)
    monkeypatch.setattr(Provider, "force", force)

    async def run() -> None:
        nonlocal started, release
        started, release = asyncio.Event(), asyncio.Event()
        owner = await Advertisement.publish(Endpoint("192.0.2.1", 42), SID)
        task = asyncio.create_task(owner.aclose())
        await started.wait()
        task.cancel()
        await asyncio.sleep(0)
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
        release.set()
        with pytest.raises(asyncio.CancelledError) as error:
            await task
        if failure:
            assert error.value.__notes__ == ["Transfer discovery cleanup failed"]
            with pytest.raises(DiscoveryError):
                await owner.aclose()
        else:
            await owner.aclose()
        assert provider.instances[0].closed == 1

    asyncio.run(run())


def test_shutdown_deadline_forces_socket_close(
    provider: type[Provider], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def stuck(self: Provider) -> None:
        self.closed += 1
        await asyncio.Event().wait()

    monkeypatch.setattr(Provider, "async_close", stuck)

    async def run() -> None:
        owner = await Advertisement.publish(Endpoint("192.0.2.1", 42), SID)
        await asyncio.wait_for(owner.aclose(), timeout=4)
        assert provider.instances[0].closed == 1
        assert provider.instances[0].forced == 1

    asyncio.run(run())


def test_failed_emergency_close_is_static(
    provider: type[Provider], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(self: Provider) -> None:
        raise RuntimeError("synthetic cleanup detail")

    def force(self: Provider) -> None:
        raise OSError("synthetic socket detail")

    monkeypatch.setattr(Provider, "async_close", broken)
    monkeypatch.setattr(Provider, "force", force)

    async def run() -> None:
        owner = await Advertisement.publish(Endpoint("192.0.2.1", 42), SID)
        with pytest.raises(DiscoveryError) as error:
            await owner.aclose()
        assert error.value.__context__ is None

    asyncio.run(run())


def test_real_service_info_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    # Optional API contract check, no AsyncZeroconf/sockets constructed.
    zc = pytest.importorskip("zeroconf")
    aio = pytest.importorskip("zeroconf.asyncio")
    monkeypatch.setattr(aio, "AsyncZeroconf", Provider)

    async def run() -> None:
        async with await Advertisement.publish(Endpoint("192.0.2.1", 42), SID):
            info = Provider.instances[-1].info
            assert isinstance(info, zc.ServiceInfo)
            assert info.properties == {
                b"v": b"1",
                b"sid": SID.encode(),
                b"auth": b"D2FA-SPAKE2-BSSL1",
            }
            assert info.parsed_addresses() == ["192.0.2.1"]

    asyncio.run(run())


def test_publish_cancellation_survives_cleanup_failure(
    provider: type[Provider], monkeypatch: pytest.MonkeyPatch
) -> None:
    original = Provider.__init__

    def blocking(self: Provider, **kwargs: object) -> None:
        original(self, **kwargs)
        self.block = True

    async def broken(self: Provider) -> None:
        raise RuntimeError("synthetic cleanup detail")

    def force(self: Provider) -> None:
        raise OSError("synthetic socket detail")

    monkeypatch.setattr(Provider, "__init__", blocking)
    monkeypatch.setattr(Provider, "async_close", broken)
    monkeypatch.setattr(Provider, "force", force)

    async def run() -> None:
        task = asyncio.create_task(
            Advertisement.publish(Endpoint("192.0.2.1", 42), SID)
        )
        await asyncio.sleep(0)
        await provider.instances[0].registered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError) as error:
            await task
        assert error.value.__notes__ == ["Transfer discovery cleanup failed"]

    asyncio.run(run())
