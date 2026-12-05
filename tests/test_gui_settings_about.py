"""Approved settings and offline metadata use isolated preferences and resources."""

import io
import tomllib
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPlainTextEdit

from desktop_2fa import __version__
from desktop_2fa.app import about
from desktop_2fa.app.about import LegalTextUnavailable, legal_text
from desktop_2fa.app.config import GuiPreferences
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.window import text
from tests.test_gui_shell import shell as shell

ROOT = Path(__file__).resolve().parents[1]


def test_offline_metadata_matches_project_and_exact_legal_documents(shell):
    _, _, window = shell
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]["version"]
    assert about.PRODUCT_VERSION == __version__ == version
    assert version in window.about.text()
    assert "Development preview" not in window.about.text()
    assert (
        "Łukasz Perek" in window.about.text()
        and "Apache License 2.0" in window.about.text()
    )
    for name in ("LICENSE", "NOTICE"):
        canonical = (ROOT / name).read_bytes()
        bundled = ROOT / "src/desktop_2fa/app/legal" / name
        assert bundled.read_bytes() == canonical
        assert canonical.decode("utf-8") in legal_text()


def test_locked_access_and_plain_readonly_license_no_active_links(shell):
    app, _, window = shell
    window.buttons[2].click()
    assert window.pages.currentIndex() == 2 and window.language_combo.isEnabled()
    assert "5 minutes" in " ".join(
        label.text() for label, _ in window.settings_descriptions
    )
    window.buttons[3].click()
    window.license_button.setFocus()
    QTest.keyClick(window.license_button, Qt.Key.Key_Return)
    app.processEvents()
    dialog = window.license_dialog
    assert dialog is not None and dialog.isVisible()
    viewer = dialog.findChild(QPlainTextEdit)
    assert viewer.isReadOnly() and viewer.toPlainText() == legal_text().replace(
        "\r\n", "\n"
    )
    window.show_license()
    assert window.license_dialog is dialog
    QTest.keyClick(window.license_close, Qt.Key.Key_Return)
    app.processEvents()
    assert window.license_dialog is None and app.focusWidget() is window.license_button


@pytest.mark.parametrize(
    "language,license_label",
    [
        ("en", "License"),
        ("pl", "Licencja"),
        ("de", "Lizenz"),
        ("it", "Licenza"),
        ("ja", "ライセンス"),
    ],
)
def test_live_languages_persist_and_retranslate_open_license(
    shell, language, license_label
):
    app, service, window = shell
    window.navigate(3)
    window.show_license()
    viewer = window.license_dialog.findChild(QPlainTextEdit)
    original = viewer.toPlainText()
    window.language_combo.setCurrentIndex(window.language_combo.findData(language))
    app.processEvents()
    assert service.preferences.language() == language
    assert window.license_button.text() == license_label
    assert window.license_dialog.windowTitle() == license_label
    assert viewer.toPlainText() == original
    assert __version__ in window.about.text() and "%1" not in window.about.text()
    assert window.about.text() == "\n".join(
        [
            about.PRODUCT_NAME,
            "",
            text("Version: %1").replace("%1", __version__),
            "",
            text("Author: %1").replace("%1", about.AUTHOR),
            text("License: %1").replace("%1", about.LICENSE_NAME),
        ]
    )
    window.license_dialog.close()
    app.processEvents()
    assert window.license_dialog is None


def test_manual_language_survives_restart_and_can_return_to_windows_auto(shell):
    app, service, window = shell
    window.navigate(2)
    window.language_combo.setCurrentIndex(window.language_combo.findData("ja"))
    app.processEvents()
    assert GuiPreferences(service.preferences.path).language() == "ja"
    restored = Localization(
        app, GuiPreferences(service.preferences.path), lambda: ["fr-FR", "de-DE"]
    )
    try:
        assert restored.restore().language == "ja"
        assert restored.apply("auto").language == "de"
        assert restored.preferences.language() == "auto"
    finally:
        restored.close()


@pytest.mark.parametrize(
    "failure",
    ["missing", "invalid_utf8", "empty", "oversized", "runtime", "import", "value"],
)
def test_bad_legal_resource_has_fixed_error_and_retry(shell, monkeypatch, failure):
    _, _, window = shell
    original = about.files

    class BrokenResource:
        def joinpath(self, *parts):
            return self

        def open(self, mode):
            if failure in {"runtime", "import", "value"}:
                error = {
                    "runtime": RuntimeError,
                    "import": ImportError,
                    "value": ValueError,
                }[failure]
                raise error("synthetic loader path that must stay hidden")
            if failure == "missing":
                raise FileNotFoundError("synthetic path that must stay hidden")
            return io.BytesIO(
                {
                    "invalid_utf8": b"\xff",
                    "empty": b"",
                    "oversized": b"x" * (64 * 1024 + 1),
                }[failure]
            )

    monkeypatch.setattr(about, "files", lambda name: BrokenResource())
    with pytest.raises(LegalTextUnavailable):
        legal_text()
    window.show_license()
    assert window.license_dialog is None
    assert (
        window.license_error.text()
        == "Could not read the bundled license. Reinstall the application."
    )
    assert "synthetic path" not in window.license_error.text()
    monkeypatch.setattr(about, "files", original)
    window.show_license()
    assert window.license_dialog is not None and not window.license_error.text()
    window.license_dialog.close()


def test_settings_and_about_never_persist_a_vault_location(shell):
    app, service, window = shell
    for index in (2, 3, 2):
        window.navigate(index)
    window.language_combo.setCurrentIndex(window.language_combo.findData("pl"))
    app.processEvents()
    settings = service.preferences._settings()
    assert settings.allKeys() == ["ui/language"]


def test_parent_close_closes_license_window(shell):
    app, _, window = shell
    window.show_license()
    window.close()
    app.processEvents()
    assert window.license_dialog is None and not window.isVisible()


def test_license_close_does_not_focus_hidden_about_action(shell):
    app, _, window = shell
    window.navigate(3)
    window.show_license()
    window.navigate(2)
    window.license_dialog.close()
    app.processEvents()
    assert window.pages.currentIndex() == 2 and window.license_dialog is None
    assert app.focusWidget() is not window.license_button


def test_queued_focus_is_invalidated_by_navigation_away_and_back(shell):
    app, _, window = shell
    window.navigate(3)
    window.show_license()
    window.license_dialog.close()
    window.navigate(2)
    window.navigate(3)
    window.activateWindow()
    window.buttons[3].setFocus()
    app.processEvents()
    assert app.focusWidget() is window.buttons[3]
