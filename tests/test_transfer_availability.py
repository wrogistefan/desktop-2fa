"""Installed-only loader checks; no actual native binary is loaded here."""

import asyncio
import threading

import pytest

from desktop_2fa.transfer import availability
from desktop_2fa.transfer.native import NativeError


@pytest.mark.parametrize(
    "platform,filename",
    [
        ("win32", "d2fa_transfer.dll"),
        ("darwin", "libd2fa_transfer.dylib"),
        ("linux", "libd2fa_transfer.so"),
    ],
)
def test_loader_uses_only_private_installation_path(
    monkeypatch, tmp_path, platform, filename
):
    monkeypatch.setattr(availability, "__file__", str(tmp_path / "availability.py"))
    monkeypatch.setattr(availability.sys, "platform", platform)
    monkeypatch.setenv("D2FA_NATIVE_ARTIFACT", str(tmp_path / "developer-artifact"))
    captured = []
    monkeypatch.setattr(
        availability, "NativeLibrary", lambda path: captured.append(path)
    )
    availability.load_installed()
    assert captured == [tmp_path / "_native" / filename]


def test_missing_component_and_unknown_platform_fail_closed(monkeypatch, tmp_path):
    monkeypatch.setattr(availability, "__file__", str(tmp_path / "availability.py"))
    with pytest.raises(NativeError):
        availability.load_installed()
    monkeypatch.setattr(availability.sys, "platform", "unsupported")
    with pytest.raises(NativeError):
        availability.load_installed()


def test_async_loader_joins_cancelled_worker(monkeypatch):
    async def run():
        entered, release = threading.Event(), threading.Event()
        completed = []

        def load():
            entered.set()
            release.wait(5)
            completed.append(True)
            return object()

        monkeypatch.setattr(availability, "load_installed", load)
        task = asyncio.create_task(availability.load_installed_async())
        try:
            async with asyncio.timeout(2):
                while not entered.is_set():
                    await asyncio.sleep(0.001)
            task.cancel()
            await asyncio.sleep(0.01)
            assert not task.done()
        finally:
            release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert completed == [True]

    asyncio.run(run())
