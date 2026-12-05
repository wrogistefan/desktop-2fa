"""Approved desktop shell, without vault operations or secret data."""

from PySide6.QtCore import QCoreApplication, QEvent, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QFont, QKeyEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .about import (
    AUTHOR,
    LICENSE_NAME,
    PRODUCT_NAME,
    PRODUCT_VERSION,
    LegalTextUnavailable,
    legal_text,
)
from .branding import application_icon
from .config import GuiPreferencesError
from .localization import Localization, TranslationError


def text(source: str) -> str:
    return QCoreApplication.translate("Desktop2FA", source)


class NavigationButton(QPushButton):
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
            event.accept()
            return
        super().keyPressEvent(event)


class DesktopWindow(QMainWindow):
    def __init__(self, localization: Localization) -> None:
        super().__init__()
        self.localization = localization
        self._notice_source = ""
        self._navigation_generation = 0
        self.setWindowTitle("Desktop-2FA")
        self.setWindowIcon(application_icon())
        self.setFont(QFont("Segoe UI", 11))
        self.resize(1100, 740)
        self.setMinimumSize(800, 560)
        self.setStyleSheet("""
            QWidget { background: #0d1117; color: #e6edf3; }
            QWidget#sidebar { background: #161b22; }
            QLabel { background: transparent; }
            QLabel#brand { font-size: 22px; font-weight: 600; }
            QLabel#heading { font-size: 28px; font-weight: 600; }
            QLabel#status { color: #aab7c5; }
            QLabel#sectionHeading { font-size: 18px; font-weight: 600; }
            QPushButton { text-align: left; padding: 12px 16px;
                border: 2px solid transparent; border-radius: 6px;
                background: #161b22; }
            QPushButton:hover { background: #21262d; }
            QPushButton:checked { background: #1f6feb; color: white; }
            QPushButton:focus, QComboBox:focus { border: 2px solid #58a6ff; }
            QComboBox { padding: 10px; border: 2px solid #30363d;
                border-radius: 6px; background: #161b22; }
            QComboBox QAbstractItemView { background: #161b22;
                selection-background-color: #1f6feb; }
            QScrollArea { border: none; }
        """)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(224)
        navigation = QVBoxLayout(sidebar)
        navigation.setContentsMargins(20, 28, 20, 24)
        navigation.setSpacing(12)
        brand = QLabel("Desktop-2FA")
        brand.setObjectName("brand")
        navigation.addWidget(brand)
        navigation.addSpacing(28)
        self.pages = QStackedWidget()
        self.buttons: list[NavigationButton] = []
        self.headings: list[QLabel] = []
        self.page_layouts: list[QVBoxLayout] = []
        for index in range(4):
            button = NavigationButton()
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            navigation.addWidget(button)
            self.buttons.append(button)
            page = QWidget()
            contents = QVBoxLayout(page)
            contents.setContentsMargins(36, 32, 36, 32)
            contents.setSpacing(24)
            heading = QLabel()
            heading.setObjectName("heading")
            heading.setWordWrap(True)
            contents.addWidget(heading)
            self.headings.append(heading)
            self.page_layouts.append(contents)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.pages.addWidget(scroll)
        navigation.addStretch()
        self.status = QLabel()
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        navigation.addWidget(self.status)
        layout.addWidget(sidebar)
        layout.addWidget(self.pages, 1)
        self.locked_labels = [QLabel(), QLabel()]
        for i, label in enumerate(self.locked_labels):
            label.setWordWrap(True)
            self.page_layouts[i].addWidget(label)
            self.page_layouts[i].addStretch()
        self.language_label = QLabel()
        self.language_label.setObjectName("sectionHeading")
        self.language_combo = QComboBox()
        for language_name, value in (
            ("", "auto"),
            ("English", "en"),
            ("Polski", "pl"),
            ("Deutsch", "de"),
            ("Italiano", "it"),
            ("日本語", "ja"),
        ):
            self.language_combo.addItem(language_name, value)
        self.language_label.setBuddy(self.language_combo)
        self.page_layouts[2].addWidget(self.language_label)
        self.page_layouts[2].addWidget(self.language_combo)
        self.notice = QLabel()
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        self.notice.setWordWrap(True)
        self.page_layouts[2].addWidget(self.notice)
        self.settings_descriptions: list[tuple[QLabel, str]] = []
        for source in (
            "Automatic mode follows Windows language preferences. English is used when no supported language is available.",
            "Security",
            "The vault locks after 5 minutes without activity. You can also lock it manually.",
            "Vault file",
            "Choose the vault file when creating or opening a vault. Keep your encrypted backups in a separate location.",
        ):
            label = QLabel()
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            if source in ("Security", "Vault file"):
                label.setObjectName("sectionHeading")
            self.settings_descriptions.append((label, source))
            self.page_layouts[2].addWidget(label)
        self.page_layouts[2].addStretch()
        self.about = QLabel()
        self.about.setTextFormat(Qt.TextFormat.PlainText)
        self.about.setWordWrap(True)
        self.page_layouts[3].addWidget(self.about)
        self.license_button = NavigationButton()
        self.license_button.clicked.connect(self.show_license)
        self.page_layouts[3].addWidget(self.license_button)
        self.license_error = QLabel()
        self.license_error.setTextFormat(Qt.TextFormat.PlainText)
        self.license_error.setWordWrap(True)
        self.page_layouts[3].addWidget(self.license_error)
        self.license_dialog: QDialog | None = None
        self.license_close: NavigationButton | None = None
        self._license_error = False
        self.page_layouts[3].addStretch()
        self.language_combo.currentIndexChanged.connect(self.change_language)
        self.retranslate()
        self.navigate(0)

    def show_license(self) -> None:
        if self.license_dialog is not None:
            self.license_dialog.raise_()
            self.license_dialog.activateWindow()
            return
        try:
            contents = legal_text()
        except LegalTextUnavailable:
            self._license_error = True
            self.retranslate()
            return
        self._license_error = False
        dialog = QDialog(self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.resize(780, 560)
        layout = QVBoxLayout(dialog)
        viewer = QPlainTextEdit()
        viewer.setReadOnly(True)
        viewer.setPlainText(contents)
        layout.addWidget(viewer)
        close = NavigationButton()
        close.clicked.connect(dialog.close)
        layout.addWidget(close)
        self.license_dialog, self.license_close = dialog, close
        dialog.finished.connect(self.license_closed)
        self.retranslate()
        dialog.show()
        close.setFocus()

    def license_closed(self) -> None:
        self.license_dialog, self.license_close = None, None
        # Native window activation follows dialog teardown; do not focus a hidden
        # About action when the user has navigated away or closed the parent.
        generation = self._navigation_generation
        QTimer.singleShot(0, self, lambda: self.restore_license_focus(generation))

    def restore_license_focus(self, generation: int) -> None:
        if (
            generation == self._navigation_generation
            and self.isVisible()
            and self.pages.currentIndex() == 3
            and self.license_dialog is None
        ):
            self.activateWindow()
            self.license_button.setFocus()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.license_dialog is not None:
            self.license_dialog.close()
        super().closeEvent(event)

    def navigate(self, index: int) -> None:
        self._navigation_generation += 1
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.buttons):
            button.setChecked(i == index)

    def change_language(self, index: int) -> None:
        try:
            self.localization.apply(self.language_combo.itemData(index))
        except (GuiPreferencesError, OSError):
            self.set_notice("Could not save language preference.")
        except TranslationError:
            self.set_notice("Could not change language.")
        else:
            self.set_notice("")

    def set_notice(self, source: str) -> None:
        self._notice_source = source
        self.retranslate()

    def retranslate(self) -> None:
        for button, heading, source in zip(
            self.buttons, self.headings, ("Accounts", "Backups", "Settings", "About")
        ):
            button.setText(text(source))
            heading.setText(text(source))
        self.status.setText(text("Vault locked"))
        for label in self.locked_labels:
            label.setText(text("Unlock your vault to continue."))
        self.language_label.setText(text("Language"))
        self.language_combo.blockSignals(True)
        self.language_combo.setItemText(0, text("Automatic (Windows)"))
        self.language_combo.setCurrentIndex(
            self.language_combo.findData(self.localization.state.preference)
        )
        self.language_combo.blockSignals(False)
        state = self.localization.state
        if state.catalog_fallback:
            notice = "Translations unavailable. English is shown."
        elif state.detection_failed:
            notice = "Windows language detection unavailable. English is shown."
        else:
            notice = ""
        notice = self._notice_source or notice
        self.notice.setText(text(notice) if notice else "")
        for label, source in self.settings_descriptions:
            label.setText(text(source))
        self.about.setText(
            PRODUCT_NAME
            + "\n\n"
            + text("Version: %1").replace("%1", PRODUCT_VERSION)
            + "\n"
            + text("Development preview")
            + "\n\n"
            + text("Author: %1").replace("%1", AUTHOR)
            + "\n"
            + text("License: %1").replace("%1", LICENSE_NAME)
        )
        self.license_button.setText(text("License"))
        self.license_error.setText(
            text("Could not read the bundled license. Reinstall the application.")
            if self._license_error
            else ""
        )
        if self.license_dialog is not None and self.license_close is not None:
            self.license_dialog.setWindowTitle(text("License"))
            self.license_close.setText(text("Close"))

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.LanguageChange and hasattr(self, "about"):
            self.retranslate()
        super().changeEvent(event)
