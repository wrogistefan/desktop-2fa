"""Approved create-only encrypted backups and restore-to-new-file forms."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QLineEdit, QProgressBar, QVBoxLayout, QWidget

from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import ExportRefused, VaultConflict

from .window import NavigationButton, text


def copy_verified(
    source: Path, destination: Path, password: str, revisions: dict[str, bytes] | None
) -> None:
    """Authenticate a fresh snapshot; never mutate source or an occupied target.

    revisions is the displayed vault's encrypted revision for export, and None
    for an independent restore. A backup captures the snapshot read here; it does
    not synchronize later edits made by another process.
    """
    if source.resolve() == destination.resolve():
        raise ExportRefused("Source and destination must differ")
    try:
        destination.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ExportRefused("Destination already exists")
    candidate = Vault.load(source, password)
    if revisions is not None and any(
        revisions.get(key) != revision for key, revision in candidate._revisions.items()
    ):
        raise VaultConflict("Source revision changed")
    candidate.save(destination, password, overwrite=False)


class BackupsPanel(QWidget):
    export_requested = Signal()
    restore_requested = Signal()
    source_requested = Signal()
    destination_requested = Signal()
    save_requested = Signal()
    cancelled = Signal()
    open_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.mode: str | None = None
        self.source: Path | None = None
        self.destination: Path | None = None
        self.completed: Path | None = None
        self.error_source = ""
        self.notice_source = ""
        self.busy = False
        self.unlocked = False
        self.closing = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.export, self.restore = NavigationButton(), NavigationButton()
        self.export.clicked.connect(self.export_requested.emit)
        self.restore.clicked.connect(self.restore_requested.emit)
        layout.addWidget(self.export)
        layout.addWidget(self.restore)
        self.form = QWidget()
        fields = QVBoxLayout(self.form)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.setSpacing(12)
        self.source_label, self.destination_label = QLabel(), QLabel()
        for label in (self.source_label, self.destination_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
        self.choose_source, self.choose_destination = (
            NavigationButton(),
            NavigationButton(),
        )
        self.choose_source.clicked.connect(self.source_requested.emit)
        self.choose_destination.clicked.connect(self.destination_requested.emit)
        fields.addWidget(self.source_label)
        fields.addWidget(self.choose_source)
        fields.addWidget(self.destination_label)
        fields.addWidget(self.choose_destination)
        self.warning = QLabel()
        self.warning.setWordWrap(True)
        fields.addWidget(self.warning)
        self.password_label = QLabel()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_label.setBuddy(self.password)
        fields.addWidget(self.password_label)
        fields.addWidget(self.password)
        self.save, self.cancel = NavigationButton(), NavigationButton()
        self.save.setObjectName("primaryAction")
        self.save.clicked.connect(self.save_requested.emit)
        self.password.returnPressed.connect(self.save_requested.emit)
        self.cancel.clicked.connect(self.cancelled.emit)
        fields.addWidget(self.save)
        fields.addWidget(self.cancel)
        layout.addWidget(self.form)
        self.error, self.notice = QLabel(), QLabel()
        for label in (self.error, self.notice):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            layout.addWidget(label)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        layout.addWidget(self.progress)
        self.open = NavigationButton()
        self.open.clicked.connect(self.open_requested.emit)
        layout.addWidget(self.open)
        layout.addStretch()
        self.retranslate()

    def reset(self) -> None:
        self.mode, self.source, self.destination, self.completed = (
            None,
            None,
            None,
            None,
        )
        self.error_source, self.notice_source = "", ""
        self.password.clear()
        self.retranslate()

    def begin(self, *, restore: bool, source: Path | None = None) -> None:
        self.reset()
        self.mode = "restore" if restore else "export"
        self.source = source
        self.retranslate()

    def update_state(self, *, unlocked: bool, busy: bool, closing: bool) -> None:
        self.unlocked, self.busy, self.closing = unlocked, busy, closing
        self.retranslate()

    def retranslate(self) -> None:
        self.export.setText(text("Export backup"))
        self.restore.setText(text("Restore backup"))
        self.export.setVisible(self.mode is None)
        self.restore.setVisible(self.mode is None)
        self.export.setEnabled(self.unlocked and not self.busy and not self.closing)
        self.restore.setEnabled(not self.busy and not self.closing)
        self.form.setVisible(self.mode is not None)
        self.form.setEnabled(not self.busy and not self.closing)
        self.choose_source.setVisible(self.mode == "restore")
        self.choose_source.setText(text("Choose backup"))
        self.choose_destination.setText(text("Choose new file"))
        self.source_label.setText(
            text("Source: %1").replace(
                "%1", str(self.source) if self.source else text("Not selected")
            )
        )
        self.destination_label.setText(
            text("Destination: %1").replace(
                "%1",
                str(self.destination) if self.destination else text("Not selected"),
            )
        )
        self.warning.setText(
            text(
                "The new file keeps the source password. Existing files are never replaced."
            )
        )
        self.password_label.setText(
            text(
                "Backup password"
                if self.mode == "restore"
                else "Vault password to confirm saving"
            )
        )
        self.save.setText(
            text("Restore backup" if self.mode == "restore" else "Export backup")
        )
        self.cancel.setText(text("Cancel"))
        self.open.setText(text("Open restored vault"))
        self.open.setVisible(self.completed is not None)
        self.open.setEnabled(not self.busy and not self.closing)
        self.error.setText(text(self.error_source) if self.error_source else "")
        self.notice.setText(text(self.notice_source) if self.notice_source else "")
        self.progress.setVisible(self.busy)
        self.progress.setAccessibleName(text("Working…"))
