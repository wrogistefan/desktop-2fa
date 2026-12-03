"""Optional Qt regression checks for the technical packaging probe."""

import importlib

import pytest


@pytest.mark.parametrize("key_name", ["Key_Return", "Key_Enter", "Key_Space"])
def test_focused_probe_button_activates_from_keyboard(monkeypatch, key_name):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    core = pytest.importorskip("PySide6.QtCore")
    qt_test = pytest.importorskip("PySide6.QtTest")
    probe = importlib.import_module("scripts.gui_spike")
    app = widgets.QApplication.instance() or widgets.QApplication([])
    calls = []
    # Verify keyboard dispatch without running KDF or touching any vault.
    monkeypatch.setattr(probe.Window, "start", lambda self: calls.append(True))
    window = probe.Window(None)
    try:
        window.show()
        window.activateWindow()
        window.setFocus()
        app.processEvents()
        qt_test.QTest.keyClick(window, core.Qt.Key.Key_Tab)
        app.processEvents()
        assert window.button.hasFocus()
        qt_test.QTest.keyClick(window.button, getattr(core.Qt.Key, key_name))
        app.processEvents()
        assert calls == [True]
    finally:
        window.close()
        app.processEvents()
