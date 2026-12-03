"""Shell behavior with isolated, non-secret preferences; no vault is opened."""

import os

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from desktop_2fa.app.config import GuiPreferences, GuiPreferencesError
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.window import DesktopWindow


@pytest.fixture
def shell(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    service = Localization(app, GuiPreferences(tmp_path / "gui.ini"), lambda: ["en"])
    service.restore()
    window = DesktopWindow(service)
    window.show()
    app.processEvents()
    yield app, service, window
    window.close()
    service.close()
    app.processEvents()


@pytest.mark.parametrize("key", [Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space])
def test_focused_navigation_activates_with_keyboard(shell, key):
    app, _, window = shell
    window.buttons[0].setFocus()
    QTest.keyClick(window.buttons[0], Qt.Key.Key_Tab)
    app.processEvents()
    assert app.focusWidget() is window.buttons[1]
    QTest.keyClick(window.buttons[1], key)
    assert window.pages.currentIndex() == 1
    assert [b.isChecked() for b in window.buttons] == [False, True, False, False]


def test_language_changes_in_place_and_persists(shell):
    app, service, window = shell
    window.navigate(2)
    original_pages = [window.pages.widget(i) for i in range(4)]
    for language, title in [
        ("pl", "Ustawienia"),
        ("de", "Einstellungen"),
        ("it", "Impostazioni"),
        ("ja", "設定"),
        ("en", "Settings"),
    ]:
        window.language_combo.setCurrentIndex(window.language_combo.findData(language))
        app.processEvents()
        assert window.headings[2].text() == title
        assert service.preferences.language() == language
        assert window.pages.currentIndex() == 2
        assert [window.pages.widget(i) for i in range(4)] == original_pages
    assert window.status.text() == "Vault locked"
    assert window.locked_labels[0].text() == "Unlock your vault to continue."


def test_save_failure_keeps_previous_language_and_explains_error(shell, monkeypatch):
    app, service, window = shell

    def fail(preference):
        raise GuiPreferencesError("synthetic failure")

    monkeypatch.setattr(service.preferences, "save_language", fail)
    window.language_combo.setCurrentIndex(window.language_combo.findData("ja"))
    app.processEvents()
    assert service.state.language == "en"
    assert window.language_combo.currentData() == "auto"
    assert window.notice.text() == "Could not save language preference."


def test_successful_language_change_clears_previous_notice(shell):
    app, _, window = shell
    window.set_notice("Could not read language preference.")
    app.processEvents()
    assert window.notice.text() == "Could not read language preference."
    window.language_combo.setCurrentIndex(window.language_combo.findData("pl"))
    app.processEvents()
    assert window.notice.text() == ""


def test_startup_error_survives_language_events(shell):
    from PySide6.QtCore import QEvent

    app, _, window = shell
    window.set_notice("Could not read language preference.")
    app.sendEvent(window, QEvent(QEvent.Type.LanguageChange))
    app.processEvents()
    assert window.notice.text() == "Could not read language preference."


def test_shell_import_does_not_load_vault_or_transfer():
    # Imports are checked separately from other tests in a fresh interpreter.
    import subprocess
    import sys
    from pathlib import Path

    code = """
import sys
sys.path.insert(0, sys.argv[1])
import desktop_2fa.app.window
assert not any(n.startswith(('desktop_2fa.vault', 'desktop_2fa.transfer')) for n in sys.modules)
"""
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            code,
            str(Path(__file__).resolve().parents[1] / "src"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
