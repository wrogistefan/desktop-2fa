"""Explicit local interface enumeration and session-only DNS-SD advertisement.

No imports of optional providers, interface queries or sockets at module import.
Discovery is public, unauthenticated metadata; it never establishes trust.
"""

from __future__ import annotations

import asyncio
import ipaddress
from collections.abc import Awaitable
from dataclasses import dataclass
from types import TracebackType
from typing import Protocol, cast

from .protocol.codec import PROFILE, ProtocolError, identifier
from .transport import Endpoint, TransportError, _address

SERVICE = "_d2fa-xfer._tcp.local."


class DiscoveryError(Exception):
    def __init__(self) -> None:
        super().__init__("Transfer discovery unavailable")


@dataclass(frozen=True)
class Interface:
    """OS metadata, not evidence that this is a physical/trusted LAN adapter."""

    name: str
    address: str


def _interfaces() -> tuple[Interface, ...]:
    failed = False
    result: set[Interface] = set()
    try:
        import ifaddr

        for adapter in ifaddr.get_adapters():
            for entry in adapter.ips:
                if type(entry.ip) is not str:
                    continue
                try:
                    address = _address(entry.ip)
                except TransportError:
                    continue
                if ipaddress.IPv4Address(address).is_loopback:
                    continue
                # The name is untrusted OS text; the UI must escape it.
                result.add(Interface(str(adapter.nice_name), address))
    except Exception:
        failed = True
    if failed:
        raise DiscoveryError()
    return tuple(sorted(result, key=lambda item: (item.name, item.address)))


async def interfaces() -> tuple[Interface, ...]:
    """Query OS adapters off the UI loop, without DNS or network probes.

    No automatic selection or VPN classification is made. A user must choose
    their LAN adapter; public IPv4 ranges are eligible too.
    """
    return await asyncio.to_thread(_interfaces)


class _Core(Protocol):
    def close(self) -> None: ...


class _Provider(Protocol):
    zeroconf: _Core

    async def async_register_service(
        self, info: object, *, allow_name_change: bool
    ) -> Awaitable[None]: ...

    async def async_close(self) -> None: ...


class Advertisement:
    """One explicit announcement; use aclose()/an async context manager.

    Failure never changes the listener address or enables manual fallback
    silently. The caller can explicitly continue with its existing endpoint.
    """

    def __init__(self, provider: _Provider) -> None:
        self._provider = provider
        self._closing: asyncio.Task[None] | None = None

    def __repr__(self) -> str:
        return "Advertisement(redacted)"

    @classmethod
    async def publish(cls, endpoint: Endpoint, sid: str) -> Advertisement:
        valid = False
        try:
            identifier(sid)
            _address(endpoint.address)
            valid = type(endpoint.port) is int and 1 <= endpoint.port <= 65535
        except (ProtocolError, TransportError):
            pass
        if not valid:
            raise DiscoveryError()
        owner = None
        try:
            # Lazy imports keep ordinary vault/TOTP operation independent.
            from zeroconf import IPVersion, ServiceInfo
            from zeroconf.asyncio import AsyncZeroconf

            label = "D2FA-" + sid[:8]
            info = ServiceInfo(
                SERVICE,
                label + "." + SERVICE,
                port=endpoint.port,
                addresses=[ipaddress.IPv4Address(endpoint.address).packed],
                properties={
                    b"v": b"1",
                    b"sid": sid.encode("ascii"),
                    b"auth": PROFILE.encode("ascii"),
                },
                server=label + ".local.",
            )
            provider = AsyncZeroconf(
                interfaces=[endpoint.address],
                ip_version=IPVersion.V4Only,
                apple_p2p=False,
            )
            owner = cls(cast(_Provider, provider))
            async with asyncio.timeout(5):
                announcements = await owner._provider.async_register_service(
                    info, allow_name_change=False
                )
                # Registration returns a second awaitable for announcement I/O.
                await announcements
            return owner
        except asyncio.CancelledError as cancelled:
            if owner is not None:
                try:
                    await owner.aclose()
                except DiscoveryError:
                    cancelled.add_note("Transfer discovery cleanup failed")
            raise
        except Exception:
            pass
        if owner is not None:
            await owner.aclose()
        raise DiscoveryError()

    async def _close(self) -> None:
        failed = False
        try:
            async with asyncio.timeout(3):
                # Withdraws all records before closing the private instance.
                await self._provider.async_close()
        except Exception:
            failed = True
        if failed:
            # Public emergency shutdown closes sockets even if goodbye fails.
            # Peers may retain cached records until their TTL expires.
            try:
                self._provider.zeroconf.close()
                return
            except Exception:
                pass
            raise DiscoveryError()

    async def aclose(self) -> None:
        if self._closing is None:
            self._closing = asyncio.create_task(self._close())
        cancelled = False
        while not self._closing.done():
            try:
                await asyncio.shield(self._closing)
            except asyncio.CancelledError:
                cancelled = True
            except Exception:
                break
        if cancelled:
            cancellation = asyncio.CancelledError()
            if self._closing.exception() is not None:
                cancellation.add_note("Transfer discovery cleanup failed")
            raise cancellation
        self._closing.result()

    async def __aenter__(self) -> Advertisement:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()
