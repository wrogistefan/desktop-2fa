"""Approved label editing and explicit selected-account deletion."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QLineEdit, QProgressBar, QVBoxLayout, QWidget

from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import EntryAlreadyExists

from .account_codes import display_name
from .window import NavigationButton, text


def change_selected(vault: Vault, index: int, labels: tuple[str, str] | None) -> None:
    """Apply to an authenticated candidate only; None means confirmed deletion."""
    if type(index) is not int or not 0 <= index < len(vault.entries):
        raise ValueError("Select an account first.")
    if labels is None:
        del vault.entries[index]
        return
    issuer, name = (value.strip() for value in labels)
    if not issuer or not name:
        raise ValueError("Enter a service and account name.")
    entry = vault.entries[index]
    # Allow unchanged legacy duplicate names when only the service is corrected.
    if name != entry.account_name and any(
        other.account_name == name
        for i, other in enumerate(vault.entries)
        if i != index
    ):
        raise EntryAlreadyExists("Account name is occupied")
    # Modify only approved labels; retain even historical secret text byte-for-byte.
    entry.issuer, entry.account_name = issuer, name


class AccountChangeForm(QWidget):
    save_requested = Signal()
    cancelled = Signal()

    def __init__(self, *, delete: bool = False) -> None:
        super().__init__()
        self.delete = delete
        self.error_source = ""
        self._index: int | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        self.selection = QLabel()
        layout.addWidget(self.selection)
        self.issuer, self.name, self.password = QLineEdit(), QLineEdit(), QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.issuer.setReadOnly(delete)
        self.name.setReadOnly(delete)
        self.labels: list[tuple[QLabel, str]] = []
        for control, source in ((self.issuer, "Service"), (self.name, "Account name")):
            label = QLabel()
            label.setBuddy(control)
            self.labels.append((label, source))
            layout.addWidget(label)
            layout.addWidget(control)
        self.warning = QLabel()
        self.warning.setTextFormat(Qt.TextFormat.PlainText)
        self.warning.setWordWrap(True)
        layout.addWidget(self.warning)
        password_label = QLabel()
        password_label.setBuddy(self.password)
        self.labels.append((password_label, "Vault password to confirm saving"))
        layout.addWidget(password_label)
        layout.addWidget(self.password)
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.save, self.cancel = NavigationButton(), NavigationButton()
        self.save.setObjectName("primaryAction")
        self.save.clicked.connect(self.save_requested.emit)
        self.cancel.clicked.connect(self.cancelled.emit)
        # Deletion requires its explicit button, including keyboard activation.
        if not delete:
            self.password.returnPressed.connect(self.save_requested.emit)
        layout.addWidget(self.save)
        layout.addWidget(self.cancel)
        layout.addStretch()
        self.retranslate()

    def reset(self) -> None:
        self._index = None
        self.issuer.clear()
        self.name.clear()
        self.password.clear()
        self.error_source = ""
        self.retranslate()

    def populate(self, issuer: str, name: str, index: int) -> None:
        self.reset()
        self._index = index
        self.retranslate()
        # Do not silently truncate valid legacy labels at QLineEdit's default limit.
        self.issuer.setMaxLength(max(32767, len(issuer)))
        self.name.setMaxLength(max(32767, len(name)))
        self.issuer.setText(display_name(issuer) if self.delete else issuer)
        self.name.setText(display_name(name) if self.delete else name)

    def retranslate(self) -> None:
        self.selection.setText(
            text("Entry %1").replace("%1", str(self._index + 1))
            if self._index is not None
            else ""
        )
        for label, source in self.labels:
            label.setText(text(source))
        self.warning.setText(
            text(
                "This permanently removes the local account. It does not disable two-factor authentication at the service. Keep your recovery codes."
                if self.delete
                else "The TOTP key and code settings remain unchanged."
            )
        )
        self.save.setText(text("Delete account" if self.delete else "Save changes"))
        self.cancel.setText(text("Cancel"))
        self.progress.setAccessibleName(text("Working…"))
        self.error.setText(text(self.error_source) if self.error_source else "")
