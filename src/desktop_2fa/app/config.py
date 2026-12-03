"""Configuration utilities for the Desktop 2FA GUI application."""

from pathlib import Path

from PySide6.QtCore import QSettings

from .language import resolve_language


class GuiPreferencesError(RuntimeError):
    """A fixed message, never raw setting values or paths."""


class GuiPreferences:
    """Non-secret GUI preferences; separate from CLI TOML and the vault."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path

    def _settings(self) -> QSettings:
        if self.path is None:
            settings = QSettings(
                QSettings.Format.IniFormat,
                QSettings.Scope.UserScope,
                "Desktop-2FA",
                "Desktop-2FA",
            )
        else:
            settings = QSettings(str(self.path), QSettings.Format.IniFormat)
        settings.setFallbacksEnabled(False)
        settings.setAtomicSyncRequired(True)
        settings.sync()
        if settings.status() != QSettings.Status.NoError:
            raise GuiPreferencesError("Could not read GUI preferences")
        return settings

    def language(self) -> str:
        value: object = self._settings().value("ui/language", "auto")
        if not isinstance(value, str):
            raise GuiPreferencesError("Invalid GUI language preference")
        try:
            resolve_language(value)
        except ValueError:
            raise GuiPreferencesError("Invalid GUI language preference") from None
        return value

    def save_language(self, preference: str) -> None:
        resolve_language(preference)
        # Refuse to overwrite malformed existing settings.
        self.language()
        settings = self._settings()
        settings.setValue("ui/language", preference)
        settings.sync()
        if settings.status() != QSettings.Status.NoError:
            raise GuiPreferencesError("Could not save GUI language preference")
