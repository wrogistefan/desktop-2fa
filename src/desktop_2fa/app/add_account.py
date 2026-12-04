"""Approved manual-account form; validation reuses the shared TOTP rules."""

from typing import Literal, cast

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QLabel,
    QLineEdit,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from desktop_2fa.entry_service import ParsedOtpauth
from desktop_2fa.utils.base32 import InvalidSecret, normalize_base32

from .window import NavigationButton, text


def prepare_manual_entry(
    issuer: str, name: str, secret: str, algorithm: str, digits: int, period: str
) -> ParsedOtpauth:
    if not issuer.strip() or not name.strip():
        raise ValueError("Enter a service and account name.")
    if algorithm not in ("SHA1", "SHA256", "SHA512") or digits not in (6, 7, 8):
        raise ValueError("Choose supported TOTP parameters.")
    if not period.isascii() or not period.isdecimal():
        raise ValueError("Enter a positive period in seconds.")
    try:
        seconds = int(period)
    except ValueError:
        raise ValueError("Enter a positive period in seconds.") from None
    if seconds <= 0:
        raise ValueError("Enter a positive period in seconds.")
    try:
        normalized = normalize_base32(secret)
    except InvalidSecret:
        raise ValueError("Enter a valid Base32 TOTP key.") from None
    return {
        "issuer": issuer.strip(),
        "label": name.strip(),
        "secret": normalized,
        "algorithm": cast(Literal["SHA1", "SHA256", "SHA512"], algorithm),
        "digits": cast(Literal[6, 7, 8], digits),
        "period": seconds,
    }


class AddAccountForm(QWidget):
    save_requested = Signal()
    cancelled = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.error_source = ""
        contents = QVBoxLayout(self)
        contents.setContentsMargins(0, 0, 0, 0)
        contents.setSpacing(16)
        self.issuer, self.name, self.secret, self.password = (
            QLineEdit(),
            QLineEdit(),
            QLineEdit(),
            QLineEdit(),
        )
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.labels: list[tuple[QLabel, str]] = []
        for control, source in (
            (self.issuer, "Service"),
            (self.name, "Account name"),
            (self.secret, "TOTP key"),
        ):
            self.add_field(contents, control, source)
        self.advanced = NavigationButton()
        self.advanced.setCheckable(True)
        self.options = QWidget()
        options = QVBoxLayout(self.options)
        options.setContentsMargins(0, 0, 0, 0)
        self.algorithm, self.digits, self.period = (
            QComboBox(),
            QComboBox(),
            QLineEdit("30"),
        )
        for algorithm_value in ("SHA1", "SHA256", "SHA512"):
            self.algorithm.addItem(algorithm_value, algorithm_value)
        for digit_count in (6, 7, 8):
            self.digits.addItem(str(digit_count), digit_count)
        for option_control, source in (
            (self.algorithm, "Algorithm"),
            (self.digits, "Code digits"),
            (self.period, "Period (seconds)"),
        ):
            self.add_field(options, option_control, source)
        self.advanced.toggled.connect(self.options.setVisible)
        contents.addWidget(self.advanced)
        contents.addWidget(self.options)
        self.options.hide()
        self.add_field(contents, self.password, "Vault password to confirm saving")
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        contents.addWidget(self.error)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        contents.addWidget(self.progress)
        self.save, self.cancel = NavigationButton(), NavigationButton()
        self.save.setObjectName("primaryAction")
        self.save.clicked.connect(lambda: self.save_requested.emit())
        self.cancel.clicked.connect(lambda: self.cancelled.emit())
        self.password.returnPressed.connect(self.save_requested.emit)
        contents.addWidget(self.save)
        contents.addWidget(self.cancel)
        contents.addStretch()
        self.retranslate()

    def add_field(self, layout: QVBoxLayout, control: QWidget, source: str) -> None:
        label = QLabel()
        label.setBuddy(control)
        self.labels.append((label, source))
        layout.addWidget(label)
        layout.addWidget(control)

    def prepared(self) -> ParsedOtpauth:
        return prepare_manual_entry(
            self.issuer.text(),
            self.name.text(),
            self.secret.text(),
            str(self.algorithm.currentData()),
            self.digits.currentData(),
            self.period.text(),
        )

    def clear_credentials(self) -> None:
        self.secret.clear()
        self.password.clear()

    def reset(self) -> None:
        self.clear_credentials()
        self.issuer.clear()
        self.name.clear()
        self.algorithm.setCurrentIndex(0)
        self.digits.setCurrentIndex(0)
        self.period.setText("30")
        self.advanced.setChecked(False)
        self.error_source = ""
        self.retranslate()

    def retranslate(self) -> None:
        for label, source in self.labels:
            label.setText(text(source))
        self.progress.setAccessibleName(text("Working…"))
        self.advanced.setText(text("Advanced options"))
        self.save.setText(text("Add account"))
        self.cancel.setText(text("Cancel"))
        self.error.setText(text(self.error_source) if self.error_source else "")
