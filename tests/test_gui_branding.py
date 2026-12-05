"""Approved multi-resolution icon resources; no user preferences or vaults."""

import struct
from importlib.resources import files

import pytest

pytest.importorskip("PySide6.QtWidgets")
from desktop_2fa.app.branding import application_icon
from tests.test_gui_shell import shell as shell


def test_approved_icon_is_available_in_window_and_all_windows_sizes(shell):
    _, _, window = shell
    icon = application_icon()
    assert not icon.isNull() and not window.windowIcon().isNull()
    expected = {16, 20, 24, 32, 40, 48, 64, 128, 256}
    assert {size.width() for size in icon.availableSizes()} == expected
    for size in expected:
        assert not icon.pixmap(size, size).isNull()
    source = files("desktop_2fa.app").joinpath("resources")
    svg = source.joinpath("desktop2fa.svg").read_text(encoding="utf-8")
    assert 'font-size="23"' in svg and 'font-size="25">2</tspan>FA' in svg
    data = source.joinpath("desktop2fa.ico").read_bytes()
    assert struct.unpack_from("<HHH", data) == (0, 1, len(expected))
    for index in range(len(expected)):
        _, _, _, _, _, _, length, offset = struct.unpack_from(
            "<BBBBHHII", data, 6 + index * 16
        )
        assert offset + length <= len(data)
        assert data[offset : offset + 8] == b"\x89PNG\r\n\x1a\n"
