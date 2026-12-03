"""Optional Qt regression checks for the technical packaging probe."""

import importlib
import json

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


@pytest.fixture
def probe_window(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    core = pytest.importorskip("PySide6.QtCore")
    probe = importlib.import_module("scripts.gui_spike")
    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = probe.Window(None)
    window.show()
    app.processEvents()
    yield app, window
    monkeypatch.setattr(window.worker, "isRunning", lambda: False)
    window.close()
    window.deleteLater()
    core.QCoreApplication.sendPostedEvents(None, core.QEvent.Type.DeferredDelete)
    app.processEvents()


def test_report_write_error_exits_with_fixed_diagnostic(
    probe_window, monkeypatch, tmp_path, capsys
):
    app, window = probe_window
    exits = []
    monkeypatch.setattr(type(app), "exit", lambda code: exits.append(code))
    window.report = tmp_path  # A directory is not a writable report file.
    window.finish(True)
    assert exits == [1]
    assert capsys.readouterr().err == "Could not write synthetic probe report.\n"


def test_timeout_stays_failed_until_worker_finishes(
    probe_window, monkeypatch, tmp_path
):
    app, window = probe_window
    exits = []
    monkeypatch.setattr(type(app), "exit", lambda code: exits.append(code))
    monkeypatch.setattr(window.worker, "isRunning", lambda: True)
    window.report = tmp_path / "synthetic-report.json"
    window.ticks = 1
    window.timeout()
    window.timeout()
    assert not exits
    window.worker.completed.emit(True)
    monkeypatch.setattr(window.worker, "isRunning", lambda: False)
    window.worker.finished.emit()
    assert exits == [1]
    assert json.loads(window.report.read_text())["passed"] is False


def test_repeated_close_waits_for_worker(probe_window, monkeypatch):
    _, window = probe_window
    monkeypatch.setattr(window.worker, "isRunning", lambda: True)
    assert not window.close()
    assert not window.close()
    assert window.isVisible()
    monkeypatch.setattr(window.worker, "isRunning", lambda: False)
    window.worker.finished.emit()
    assert not window.isVisible()
