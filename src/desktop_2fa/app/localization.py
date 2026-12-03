"""Qt translation lifetime and live application; never rebuilds vault/session UI."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from importlib.resources import files

from PySide6.QtCore import QCoreApplication, QThread, QTranslator

from .config import GuiPreferences
from .language import Language, resolve_language
from .windows_language import LanguageDetectionError, windows_ui_languages


class TranslationError(RuntimeError):
    pass


@dataclass(frozen=True)
class LanguageState:
    preference: str
    language: Language
    catalog_fallback: bool
    detection_failed: bool


def _catalog(language: Language) -> tuple[QTranslator | None, bytes]:
    try:
        data = (
            files("desktop_2fa.app.translations")
            .joinpath(f"{language}.qm")
            .read_bytes()
        )
    except (OSError, ModuleNotFoundError):
        return None, b""
    translator = QTranslator()
    if not translator.load(data):
        return None, b""
    return translator, data


class Localization:
    """Owns translator AND backing bytes for the lifetime of installation.

    Call on the GUI thread. Widgets handle LanguageChange by updating labels,
    not by recreating input fields or changing session/authentication state.
    """

    def __init__(
        self,
        app: QCoreApplication,
        preferences: GuiPreferences,
        detector: Callable[[], Sequence[str]] = windows_ui_languages,
    ) -> None:
        self.app = app
        self.preferences = preferences
        self.detector = detector
        self.state = LanguageState("auto", "en", False, False)
        self._translator: QTranslator | None = None
        self._data = b""

    def restore(self) -> LanguageState:
        return self.apply(self.preferences.language(), persist=False)

    def apply(self, preference: str, *, persist: bool = True) -> LanguageState:
        if QThread.currentThread() != self.app.thread():
            raise TranslationError("Language changes require the GUI thread")
        resolve_language(preference)  # Reject invalid manual choice before any I/O.
        tags: Sequence[str] = ()
        detection_failed = False
        if preference == "auto":
            try:
                tags = self.detector()
            except LanguageDetectionError:
                detection_failed = True
        language = resolve_language(preference, tags)
        translator, data = _catalog(language)
        fallback = translator is None
        if fallback:
            language = "en"
            translator, data = _catalog("en")
        if translator is not None and not self.app.installTranslator(translator):
            raise TranslationError("Could not install GUI translation")
        try:
            if persist:
                self.preferences.save_language(preference)
        except Exception:
            if translator is not None:
                self.app.removeTranslator(translator)
            raise
        previous = self._translator
        previous_data = self._data  # Keep old backing bytes alive until removal.
        self._translator, self._data = translator, data
        self.state = LanguageState(preference, language, fallback, detection_failed)
        if previous is not None:
            self.app.removeTranslator(previous)
        del previous_data
        return self.state

    def close(self) -> None:
        if self._translator is not None:
            self.app.removeTranslator(self._translator)
        self._translator, self._data = None, b""
