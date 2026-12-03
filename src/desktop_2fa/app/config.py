"""Configuration utilities for the Desktop 2FA GUI application."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from .language import resolve_language

if TYPE_CHECKING:
    from PySide6.QtCore import QSettings


def _qt_settings_type() -> type[QSettings]:
    # Keep the historical module importable for CLI-only installations.
    from PySide6.QtCore import QSettings

    settings_type: type[QSettings] = QSettings
    return settings_type


class GuiPreferencesError(RuntimeError):
    """A fixed message, never raw setting values or paths."""


class GuiPreferences:
    """Non-secret GUI preferences; separate from CLI TOML and the vault."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path

    def _settings(self) -> QSettings:
        settings_type = _qt_settings_type()
        if self.path is None:
            settings = settings_type(
                settings_type.Format.IniFormat,
                settings_type.Scope.UserScope,
                "Desktop-2FA",
                "Desktop-2FA",
            )
        else:
            settings = settings_type(str(self.path), settings_type.Format.IniFormat)
        settings.setFallbacksEnabled(False)
        settings.setAtomicSyncRequired(True)
        settings.sync()
        if settings.status() != settings_type.Status.NoError:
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
        if settings.status() != _qt_settings_type().Status.NoError:
            raise GuiPreferencesError("Could not save GUI language preference")
