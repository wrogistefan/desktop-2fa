"""Neutral technical language preview. No vault, secrets or product design."""

import argparse
import json
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from desktop_2fa.app.config import GuiPreferences, GuiPreferencesError
from desktop_2fa.app.language import SUPPORTED_LANGUAGES
from desktop_2fa.app.localization import Localization, TranslationError


def tr(source: str, n: int = -1) -> str:
    return QCoreApplication.translate("Desktop2FA", source, None, n)


class Preview(QWidget):
    def __init__(self, localization: Localization) -> None:
        super().__init__()
        self.localization = localization
        self.resize(540, 360)
        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel("Technical preview — synthetic data only; not product design.")
        )
        self.language_label = QLabel()
        layout.addWidget(self.language_label)
        self.languages = QComboBox()
        for name, value in (
            ("Automatic (Windows)", "auto"),
            ("English", "en"),
            ("Polski", "pl"),
            ("Deutsch", "de"),
            ("Italiano", "it"),
            ("日本語", "ja"),
        ):
            self.languages.addItem(name, value)
        layout.addWidget(self.languages)
        self.labels = [QLabel() for _ in range(5)]
        for label in self.labels:
            layout.addWidget(label)
        self.count = QLabel()
        layout.addWidget(self.count)
        self.input = QLineEdit("Synthetic unsaved text")
        layout.addWidget(self.input)
        self.banner = QLabel()
        self.banner.setWordWrap(True)
        layout.addWidget(self.banner)
        self.languages.currentIndexChanged.connect(self.change_language)
        try:
            self.localization.restore()
            self.show_status()
        except (GuiPreferencesError, TranslationError):
            self.banner.setText(tr("Could not read language preference."))
        self.retranslate()
        self.sync_choice()

    def sync_choice(self) -> None:
        blocked = self.languages.blockSignals(True)
        self.languages.setCurrentIndex(
            self.languages.findData(self.localization.state.preference)
        )
        self.languages.blockSignals(blocked)

    def change_language(self, index: int) -> None:
        try:
            self.localization.apply(str(self.languages.itemData(index)))
        except (GuiPreferencesError, TranslationError):
            self.sync_choice()
            self.banner.setText(tr("Could not change language."))
            return
        self.retranslate()
        self.show_status()

    def show_status(self) -> None:
        state = self.localization.state
        self.banner.setText(
            tr("Translations unavailable. English is shown.")
            if state.catalog_fallback
            else (
                tr("Windows language detection unavailable. English is shown.")
                if state.detection_failed
                else ""
            )
        )

    def retranslate(self) -> None:
        self.setWindowTitle(tr("Language preview"))
        self.language_label.setText(tr("Language"))
        self.languages.setAccessibleName(tr("Language"))
        self.languages.setItemText(0, tr("Automatic (Windows)"))
        for label, source in zip(
            self.labels,
            ("Accounts", "Backups", "Settings", "About", "Lock"),
            strict=True,
        ):
            label.setText(tr(source))
        self.count.setText(tr("%n account(s)", 22))

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.LanguageChange and hasattr(self, "labels"):
            self.retranslate()
        super().changeEvent(event)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--settings", type=Path, help="Explicit non-secret test INI path"
    )
    parser.add_argument("--smoke-report", type=Path)
    args = parser.parse_args()
    app = QApplication([])
    with tempfile.TemporaryDirectory(prefix="d2fa-language-preview-") as directory:
        path = args.settings or Path(directory) / "gui.ini"
        service = Localization(app, GuiPreferences(path))
        window = Preview(service)
        window.show()

        def smoke() -> None:
            checked = []
            for code in SUPPORTED_LANGUAGES:
                window.languages.setCurrentIndex(window.languages.findData(code))
                app.processEvents()
                if service.state.language != code or service.state.catalog_fallback:
                    break
                if not all(label.text() for label in window.labels):
                    break
                checked.append(code)
            success = checked == list(SUPPORTED_LANGUAGES)
            success = success and GuiPreferences(path).language() == "ja"
            success = success and window.input.text() == "Synthetic unsaved text"
            args.smoke_report.write_text(
                json.dumps({"passed": success, "languages_checked": checked}, indent=2),
                encoding="utf-8",
            )
            app.exit(0 if success else 1)

        if args.smoke_report:
            QTimer.singleShot(100, smoke)
        try:
            return app.exec()
        finally:
            service.close()


if __name__ == "__main__":
    raise SystemExit(main())
