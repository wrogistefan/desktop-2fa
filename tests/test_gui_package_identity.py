"""OS identity detection and shell behavior; no packages or user state changed."""

import ctypes
from types import SimpleNamespace

import pytest

from desktop_2fa.app import package_identity


class Query:
    def __init__(self, result: int, length: int) -> None:
        self.result = result
        self.length = length

    def __call__(self, length, buffer):
        ctypes.cast(length, ctypes.POINTER(ctypes.c_uint32)).contents.value = (
            self.length
        )
        assert buffer is None
        return self.result


@pytest.mark.parametrize("result,length,expected", [(15700, 0, False), (122, 80, True)])
def test_os_distinguishes_packaged_and_unpacked(monkeypatch, result, length, expected):
    monkeypatch.setattr(package_identity.sys, "platform", "win32")
    monkeypatch.setattr(
        ctypes,
        "WinDLL",
        lambda *args, **kwargs: SimpleNamespace(
            GetCurrentPackageFullName=Query(result, length)
        ),
        raising=False,
    )
    assert package_identity.has_package_identity() is expected


@pytest.mark.parametrize("result,length", [(5, 0), (0, 0), (122, 0)])
def test_unexpected_detection_result_is_not_assumed_unpacked(
    monkeypatch, result, length
):
    monkeypatch.setattr(package_identity.sys, "platform", "win32")
    monkeypatch.setattr(
        ctypes,
        "WinDLL",
        lambda *args, **kwargs: SimpleNamespace(
            GetCurrentPackageFullName=Query(result, length)
        ),
        raising=False,
    )
    with pytest.raises(OSError, match="package identity"):
        package_identity.has_package_identity()


def test_other_platforms_do_not_call_windows(monkeypatch):
    monkeypatch.setattr(package_identity.sys, "platform", "linux")
    assert not package_identity.has_package_identity()


@pytest.mark.parametrize(
    "state,expected", [(True, []), (False, ["Desktop2FA.Desktop"]), (None, [])]
)
def test_packaged_or_unknown_identity_never_gets_custom_aumid(
    monkeypatch, state, expected
):
    pytest.importorskip("PySide6.QtGui")
    from desktop_2fa.app import branding

    calls = []

    class Setter:
        def __call__(self, value):
            calls.append(value)

    def detect():
        if state is None:
            raise OSError("synthetic detection failure")
        return state

    monkeypatch.setattr(branding.sys, "platform", "win32")
    monkeypatch.setattr(package_identity, "has_package_identity", detect)
    monkeypatch.setattr(
        ctypes,
        "windll",
        SimpleNamespace(
            shell32=SimpleNamespace(SetCurrentProcessExplicitAppUserModelID=Setter())
        ),
        raising=False,
    )
    branding.set_windows_app_identity()
    assert calls == expected
