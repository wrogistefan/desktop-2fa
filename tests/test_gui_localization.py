"""Optional Qt tests; all settings and broken catalogs use temporary paths."""

import importlib
import re
from xml.etree import ElementTree as ET

import pytest

qt = pytest.importorskip("PySide6.QtCore")
config = importlib.import_module("desktop_2fa.app.config")
localization = importlib.import_module("desktop_2fa.app.localization")
language = importlib.import_module("desktop_2fa.app.language")
windows = importlib.import_module("desktop_2fa.app.windows_language")


@pytest.fixture(scope="module")
def app():
    import os

    widgets = pytest.importorskip("PySide6.QtWidgets")
    previous = os.environ.get("QT_QPA_PLATFORM")
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    application = widgets.QApplication.instance() or widgets.QApplication([])
    yield application
    if previous is None:
        os.environ.pop("QT_QPA_PLATFORM", None)
    else:
        os.environ["QT_QPA_PLATFORM"] = previous


@pytest.fixture
def service(app, tmp_path):
    preferences = config.GuiPreferences(tmp_path / "gui.ini")
    instance = localization.Localization(app, preferences, lambda: ["fr-FR", "pl-PL"])
    yield instance
    instance.close()
    app.processEvents()


def translated(source, n=-1):
    return qt.QCoreApplication.translate("Desktop2FA", source, None, n)


def test_default_and_persisted_manual_choice_across_instances(app, tmp_path):
    path = tmp_path / "gui.ini"
    preferences = config.GuiPreferences(path)
    assert preferences.language() == "auto"
    assert not path.exists()
    preferences.save_language("ja")
    assert config.GuiPreferences(path).language() == "ja"
    preferences.save_language("auto")
    assert config.GuiPreferences(path).language() == "auto"


@pytest.mark.parametrize("content", ["[ui]\nlanguage=fr\n", "[broken"])
def test_invalid_settings_are_explicit_and_preserved(tmp_path, content):
    path = tmp_path / "gui.ini"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(config.GuiPreferencesError):
        config.GuiPreferences(path).save_language("ja")
    assert path.read_text(encoding="utf-8") == content


def test_inaccessible_settings_fail_without_creating_a_default_file(tmp_path):
    parent = tmp_path / "blocked"
    parent.write_text("synthetic blocking file", encoding="utf-8")
    with pytest.raises(config.GuiPreferencesError):
        config.GuiPreferences(parent / "gui.ini").save_language("ja")
    assert parent.read_text(encoding="utf-8") == "synthetic blocking file"


def test_invalid_manual_choice_does_not_create_settings(tmp_path):
    path = tmp_path / "gui.ini"
    with pytest.raises(ValueError):
        config.GuiPreferences(path).save_language("unexpected")
    assert not path.exists()


def test_qsettings_write_status_failure_is_reported(tmp_path, monkeypatch):
    class DeniedSettings(qt.QSettings):
        def setValue(self, key, value):
            self.write_failed = True

        def status(self):
            if getattr(self, "write_failed", False):
                return qt.QSettings.Status.AccessError
            return super().status()

    path = tmp_path / "gui.ini"
    monkeypatch.setattr(config, "_qt_settings_type", lambda: DeniedSettings)
    with pytest.raises(
        config.GuiPreferencesError, match="Could not save GUI language preference"
    ):
        config.GuiPreferences(path).save_language("ja")
    assert not path.exists()


def test_restore_and_return_to_automatic_recompute_preferences(service):
    assert service.restore().language == "pl"
    assert service.apply("ja").language == "ja"
    service.detector = lambda: ["de-AT"]
    assert service.apply("auto").language == "de"
    service.close()
    assert service.restore().language == "de"


def test_detector_failure_uses_visible_english_fallback(service):
    def fail():
        raise windows.LanguageDetectionError("synthetic failure")

    service.detector = fail
    state = service.apply("auto", persist=False)
    assert state.language == "en" and state.detection_failed
    # A manual preference must not depend on Windows detection availability.
    state = service.apply("ja", persist=False)
    assert state.language == "ja" and not state.detection_failed


def test_save_failure_rolls_back_active_translation_and_state(service, monkeypatch):
    service.apply("de")
    previous = service.state

    def fail(preference):
        raise config.GuiPreferencesError("Could not save GUI language preference")

    monkeypatch.setattr(service.preferences, "save_language", fail)
    with pytest.raises(config.GuiPreferencesError):
        service.apply("ja")
    assert service.state == previous
    assert translated("Accounts") == "Konten"
    assert service.preferences.language() == "de"


def test_missing_catalog_keeps_english_ui_with_explicit_fallback(service, monkeypatch):
    original = localization._catalog
    monkeypatch.setattr(
        localization,
        "_catalog",
        lambda code: (None, b"") if code == "ja" else original(code),
    )
    state = service.apply("ja", persist=False)
    assert state.language == "en" and state.catalog_fallback
    assert translated("Accounts") == "Accounts"


def test_missing_translation_package_uses_source_english(service, monkeypatch):
    def missing(package):
        raise ModuleNotFoundError("SYNTHETIC missing translation package")

    monkeypatch.setattr(localization, "files", missing)
    state = service.apply("ja", persist=False)
    assert state.language == "en" and state.catalog_fallback
    assert translated("Accounts") == "Accounts"


def test_corrupt_or_missing_catalog_is_not_installed(tmp_path, monkeypatch):
    (tmp_path / "de.qm").write_bytes(b"synthetic invalid catalog")
    monkeypatch.setattr(localization, "files", lambda package: tmp_path)
    assert localization._catalog("de") == (None, b"")
    assert localization._catalog("ja") == (None, b"")


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("en", "Accounts"),
        ("pl", "Konta"),
        ("de", "Konten"),
        ("it", "Account"),
        ("ja", "アカウント"),
    ],
)
def test_all_bundled_qm_catalogs_translate(service, code, expected):
    state = service.apply(code, persist=False)
    assert not state.catalog_fallback
    assert translated("Accounts") == expected


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (1, "1 konto"),
        (2, "2 konta"),
        (5, "5 kont"),
        (12, "12 kont"),
        (22, "22 konta"),
        (101, "101 kont"),
    ],
)
def test_qt_selects_polish_plural_forms(service, count, expected):
    service.apply("pl", persist=False)
    assert translated("%n account(s)", count) == expected


def test_japanese_plural_form(service):
    service.apply("ja", persist=False)
    assert translated("%n account(s)", 22) == "22 件のアカウント"


def test_catalog_completeness_placeholders_and_compiled_output(service):
    root = localization.files("desktop_2fa.app.translations")
    expected_sources = None
    for code in language.SUPPORTED_LANGUAGES:
        catalog = ET.fromstring(root.joinpath(f"{code}.ts").read_bytes())
        messages = catalog.findall("context/message")
        sources = {message.findtext("source") for message in messages}
        if expected_sources is None:
            expected_sources = sources
        assert sources == expected_sources
        service.apply(code, persist=False)
        for message in messages:
            source = message.findtext("source")
            target = message.find("translation")
            assert source and target is not None
            assert target.get("type") not in {"unfinished", "obsolete", "vanished"}
            forms = target.findall("numerusform")
            texts = [form.text for form in forms] if forms else [target.text]
            for text in texts:
                assert text
                assert sorted(re.findall(r"%(?:n|[1-9]\d*)", source)) == sorted(
                    re.findall(r"%(?:n|[1-9]\d*)", text)
                )
            if not forms:
                assert translated(source) == target.text


def test_live_retranslation_preserves_existing_input_focus_and_cursor(service, app):
    from PySide6.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget

    class View(QWidget):
        def __init__(self):
            super().__init__()
            self.label = QLabel(translated("Accounts"))
            self.input = QLineEdit("synthetic unsaved input")
            layout = QVBoxLayout(self)
            layout.addWidget(self.label)
            layout.addWidget(self.input)

        def changeEvent(self, event):
            if event.type() == qt.QEvent.Type.LanguageChange:
                self.label.setText(translated("Accounts"))
            super().changeEvent(event)

    view = View()
    try:
        view.show()
        view.activateWindow()
        view.input.setFocus()
        view.input.setCursorPosition(3)
        app.processEvents()
        service.apply("ja", persist=False)
        app.processEvents()
        assert view.label.text() == "アカウント"
        assert view.input.text() == "synthetic unsaved input"
        assert view.input.cursorPosition() == 3
        assert app.focusWidget() is view.input
    finally:
        view.close()
