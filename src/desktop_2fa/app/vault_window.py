"""Approved create/open forms and local session controls for the desktop GUI."""

import time
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QLabel,
    QLineEdit,
    QProgressBar,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from desktop_2fa.vault import Vault
from desktop_2fa.vault_paths import (
    DEFAULT_VAULT_NAME,
    default_vault_directory,
    new_gui_vault_path,
)

from .account_changes import AccountChangeForm
from .accounts import AccountsPanel
from .add_account import AddAccountForm
from .backups import BackupsPanel
from .localization import Localization
from .password_policy import check_creation_password
from .qr_import import QrImportForm
from .vault_session import VaultFailure, VaultSession
from .watch_transfer import WatchTransfer
from .window import DesktopWindow, NavigationButton, text

FAILURE_TEXT = {
    VaultFailure.AUTHENTICATION: "Could not unlock the vault. Check the password and selected file.",
    VaultFailure.FORMAT: "This file is damaged or unsupported. Choose another vault.",
    VaultFailure.NOT_FOUND: "The selected file was not found. Choose it again.",
    VaultFailure.PERMISSION: "Could not access the file. Check permissions and available space.",
    VaultFailure.IO: "Could not access the file. Check permissions and available space.",
    VaultFailure.DESTINATION_EXISTS: "A file already exists there. Choose another name.",
    VaultFailure.CONFLICT: "The file changed or is in use. Select it again.",
    VaultFailure.UNCERTAIN_WRITE: "The file may have been saved. Open it to check before trying again.",
    VaultFailure.INVALID_INPUT: "Enter a non-empty password.",
    VaultFailure.UNEXPECTED: "The operation failed. Try again.",
    VaultFailure.WEAK_PASSWORD: "This password is weak. Choose a stronger one or confirm below.",
    VaultFailure.WEAK_REJECTED: "This password is too weak for your security settings.",
    VaultFailure.DUPLICATE_ENTRY: "An account with this name already exists.",
    VaultFailure.CONFIGURATION: "Could not read security settings. Check the configuration before trying again.",
}


class VaultWindow(DesktopWindow):
    def __init__(
        self, localization: Localization, session: VaultSession | None = None
    ) -> None:
        super().__init__(localization)
        self.session = (
            session
            if session is not None
            else VaultSession(self, creation_policy=check_creation_password)
        )
        self._selected: Path | None = None
        self._create = False
        self._error_source = ""
        self._last_input = time.monotonic()
        self._was_unlocked = False
        self._adding = False
        self._importing = False
        self._qr_vault: Vault | None = None
        self._copying = False
        self._backup_vault: Vault | None = None
        self._changing = False
        self._deleting = False
        self._change_index: int | None = None
        self._change_vault: Vault | None = None
        self._form_pages = QStackedWidget()
        self.page_layouts[0].insertWidget(1, self._form_pages, 1)
        self.locked_labels[0].hide()
        landing, form, unlocked = QWidget(), QWidget(), QWidget()
        for page in (landing, form, unlocked):
            self._form_pages.addWidget(page)
        welcome = QVBoxLayout(landing)
        welcome.setContentsMargins(0, 0, 0, 0)
        self.create_button = NavigationButton()
        self.create_button.setObjectName("primaryAction")
        self.open_button = NavigationButton()
        self.create_button.clicked.connect(lambda: self.choose_file(True))
        self.open_button.clicked.connect(lambda: self.choose_file(False))
        welcome.addWidget(self.create_button)
        welcome.addWidget(self.open_button)
        welcome.addStretch()
        fields = QVBoxLayout(form)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.setSpacing(16)
        self.file_label = QLabel()
        self.file_label.setTextFormat(Qt.TextFormat.PlainText)
        self.file_label.setWordWrap(True)
        fields.addWidget(self.file_label)
        self.password = QLineEdit()
        self.confirm = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_label, self.confirm_label = QLabel(), QLabel()
        self.password_label.setBuddy(self.password)
        self.confirm_label.setBuddy(self.confirm)
        fields.addWidget(self.password_label)
        fields.addWidget(self.password)
        fields.addWidget(self.confirm_label)
        fields.addWidget(self.confirm)
        self.warning = QLabel()
        self.warning.setWordWrap(True)
        fields.addWidget(self.warning)
        self.allow_weak = QCheckBox()
        fields.addWidget(self.allow_weak)
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        fields.addWidget(self.error)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setAccessibleName(text("Working…"))
        fields.addWidget(self.progress)
        self.submit = NavigationButton()
        self.submit.setObjectName("primaryAction")
        self.back = NavigationButton()
        self.submit.clicked.connect(self.submit_form)
        self.password.returnPressed.connect(self.submit_form)
        self.confirm.returnPressed.connect(self.submit_form)
        self.back.clicked.connect(self.cancel_form)
        fields.addWidget(self.submit)
        fields.addWidget(self.back)
        fields.addStretch()
        success = QVBoxLayout(unlocked)
        success.setContentsMargins(0, 0, 0, 0)
        self.success = QLabel()
        self.success.setWordWrap(True)
        success.addWidget(self.success)
        self.add_button = NavigationButton()
        self.add_button.setObjectName("primaryAction")
        self.add_button.clicked.connect(self.show_add_form)
        success.addWidget(self.add_button)
        self.import_button = NavigationButton()
        self.import_button.clicked.connect(self.show_qr_form)
        success.addWidget(self.import_button)
        self.transfer_button = NavigationButton()
        self.transfer_button.clicked.connect(self.show_transfer)
        success.addWidget(self.transfer_button)
        self.temporary_transfer_button = NavigationButton()
        self.temporary_transfer_button.clicked.connect(self.show_temporary_transfer)
        welcome.insertWidget(2, self.temporary_transfer_button)
        self.watch_transfer = WatchTransfer(self)
        self.watch_transfer.ready_to_close.connect(self._transfer_finished)
        self.watch_transfer.outcome_notice.connect(self.set_notice)
        self._closing_transfer = False
        self.add_form = AddAccountForm()
        self._form_pages.addWidget(self.add_form)
        self.add_form.save_requested.connect(self.submit_account)
        self.add_form.cancelled.connect(self.cancel_add)
        self.edit_form, self.delete_form = AccountChangeForm(), AccountChangeForm(
            delete=True
        )
        for change_form in (self.edit_form, self.delete_form):
            self._form_pages.addWidget(change_form)
            change_form.save_requested.connect(self.submit_change)
            change_form.cancelled.connect(self.cancel_change)
        self.qr_form = QrImportForm()
        self._form_pages.addWidget(self.qr_form)
        self.qr_form.file_requested.connect(self.choose_qr_image)
        self.qr_form.paste_requested.connect(self.paste_qr_image)
        self.qr_form.save_requested.connect(self.submit_qr)
        self.qr_form.cancelled.connect(self.cancel_qr)
        self.qr_form.ready_to_close.connect(self.close)
        self.backups = BackupsPanel()
        self.page_layouts[1].insertWidget(1, self.backups)
        self.locked_labels[1].hide()
        self.backups.export_requested.connect(lambda: self.begin_backup(restore=False))
        self.backups.restore_requested.connect(lambda: self.begin_backup(restore=True))
        self.backups.source_requested.connect(self.choose_backup_source)
        self.backups.destination_requested.connect(self.choose_backup_destination)
        self.backups.save_requested.connect(self.submit_backup)
        self.backups.cancelled.connect(self.cancel_backup)
        self.backups.open_requested.connect(self.open_restored)
        self.accounts = AccountsPanel(unlocked)
        self.accounts.edit_requested.connect(
            lambda index: self.show_change_form(index, delete=False)
        )
        self.accounts.delete_requested.connect(
            lambda index: self.show_change_form(index, delete=True)
        )
        success.addWidget(self.accounts, 1)
        self.accounts.ready_to_close.connect(self.close)
        self.lock_button = NavigationButton()
        self.lock_button.clicked.connect(self.lock_session)
        sidebar = self.status.parentWidget()
        sidebar_layout = sidebar.layout() if sidebar is not None else None
        if sidebar_layout is not None:
            sidebar_layout.addWidget(self.lock_button)
        self.session.changed.connect(self.session_changed)
        self.session.ready_to_close.connect(self.close)
        self._idle_timer = QTimer(self)
        self._idle_timer.timeout.connect(self.check_idle)
        self._idle_timer.start(1000)
        application = QApplication.instance()
        if application is not None:
            application.installEventFilter(self)
        self.setStyleSheet(self.styleSheet() + """
            QLineEdit { padding: 10px; background: #161b22;
                border: 2px solid #30363d; border-radius: 6px; }
            QLineEdit:focus { border-color: #58a6ff; }
            QPushButton:disabled { color: #aab7c5; }
            QPushButton#primaryAction { background: #1f6feb; color: white; }
        """)
        self.session_changed()

    def begin_backup(self, *, restore: bool) -> None:
        if self.session.busy or self.session.closing:
            return
        if not restore and (self.session.vault is None or self.session.path is None):
            return
        self._backup_vault = self.session.vault if not restore else None
        self.backups.begin(
            restore=restore, source=None if restore else self.session.path
        )
        self._last_input = time.monotonic()
        (
            self.backups.choose_source if restore else self.backups.choose_destination
        ).setFocus()

    def backup_available(self) -> bool:
        return (
            self.pages.currentIndex() == 1
            and self.backups.mode is not None
            and not self.session.busy
            and not self.session.closing
            and (
                self.backups.mode == "restore"
                or (
                    self.session.vault is not None
                    and self._backup_vault is self.session.vault
                    and self.backups.source == self.session.path
                )
            )
        )

    def choose_backup_source(self) -> None:
        if not self.backup_available() or self.backups.mode != "restore":
            return
        selected, _ = QFileDialog.getOpenFileName(
            self, text("Choose backup"), "", text("Vault files (*.d2fa);;All files (*)")
        )
        if selected and self.backup_available() and self.backups.mode == "restore":
            self.backups.password.clear()
            self.backups.source = Path(selected)
            self.backups.error_source = ""
            self.backups.retranslate()

    def choose_backup_destination(self) -> None:
        if not self.backup_available():
            return
        mode = self.backups.mode
        selected, _ = QFileDialog.getSaveFileName(
            self,
            text("Choose new file"),
            "restored.d2fa" if mode == "restore" else "backup.d2fa",
            text("Vault files (*.d2fa);;All files (*)"),
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if selected and self.backup_available() and self.backups.mode == mode:
            self.backups.password.clear()
            self.backups.destination = new_gui_vault_path(Path(selected))
            self.backups.error_source = ""
            self.backups.retranslate()

    def cancel_backup(self) -> None:
        if self.session.busy:
            return
        self.backups.reset()
        self._backup_vault = None
        self.backups.restore.setFocus()

    def submit_backup(self) -> None:
        if not self.backup_available():
            return
        panel = self.backups
        password = panel.password.text()
        panel.password.clear()
        if panel.source is None or panel.destination is None:
            panel.error_source = "Select a source and a new destination."
        elif not password:
            panel.error_source = "Enter a non-empty password."
        else:
            panel.error_source = ""
            self._copying = True
            if panel.mode == "restore":
                self.session.restore_backup(panel.source, panel.destination, password)
            else:
                self.session.export_backup(panel.destination, password)
        password = ""
        panel.retranslate()

    def open_restored(self) -> None:
        destination = self.backups.completed
        if destination is None or self.session.busy or self.session.closing:
            return
        self.navigate(0)
        self.lock_session()
        self.show_form(destination, create=False)

    def show_qr_form(self) -> None:
        if self.session.vault is None or self.session.busy or self.session.closing:
            return
        self.add_form.reset()
        self.reset_change()
        self.qr_form.reset()
        self._qr_vault = self.session.vault
        self._form_pages.setCurrentIndex(6)
        self.retranslate()
        self.qr_form.choose.setFocus()

    def qr_available(self) -> bool:
        return (
            self.session.vault is not None
            and self._qr_vault is self.session.vault
            and not self.session.busy
            and not self.session.closing
            and self._form_pages.currentIndex() == 6
        )

    def choose_qr_image(self) -> None:
        if not self.qr_available() or self.qr_form.decoding:
            return
        selected, _ = QFileDialog.getOpenFileName(
            self, text("Choose image"), "", text("QR images (*.png *.jpg *.jpeg)")
        )
        # Native dialogs can run a nested event loop; lock may have occurred.
        if selected and self.qr_available():
            self.qr_form.start(Path(selected))

    def paste_qr_image(self) -> None:
        if not self.qr_available() or self.qr_form.decoding:
            return
        try:
            image = QApplication.clipboard().image()
        except Exception:
            if not self.qr_available():
                return
            self.qr_form.reset()
            self.qr_form.error_source = (
                "Could not read the image. Choose another image and try again."
            )
            self.qr_form.retranslate()
            return
        if not self.qr_available():
            return
        if image.isNull():
            self.qr_form.reset()
            self.qr_form.error_source = (
                "The clipboard does not contain an image. Copy a screenshot first."
            )
            self.qr_form.retranslate()
            return
        self.qr_form.start(image)

    def cancel_qr(self) -> None:
        if self.session.busy:
            return
        self.qr_form.reset()
        self._qr_vault = None
        self._form_pages.setCurrentIndex(2 if self.session.vault is not None else 0)
        self.retranslate()
        self.import_button.setFocus()

    def submit_qr(self) -> None:
        if not self.qr_available() or self.qr_form.decoding:
            return
        password = self.qr_form.password.text()
        self.qr_form.password.clear()
        try:
            entry = self.qr_form.prepared()
            if not password:
                raise ValueError("Enter a non-empty password.")
        except ValueError as error:
            self.qr_form.error_source = str(error)
            self.qr_form.retranslate()
        else:
            self._importing = True
            self.qr_form.error_source = ""
            self.session.add_account(entry, password)
        finally:
            password = ""

    def show_add_form(self) -> None:
        if self.session.vault is None or self.session.busy or self.session.closing:
            return
        self.add_form.reset()
        self.qr_form.reset()
        self._form_pages.setCurrentIndex(3)
        self.retranslate()
        self.add_form.issuer.setFocus()

    def cancel_add(self) -> None:
        if self.session.busy:
            return
        self.add_form.reset()
        self._form_pages.setCurrentIndex(2 if self.session.vault is not None else 0)
        self.retranslate()
        self.add_button.setFocus()

    def submit_account(self) -> None:
        if self.session.vault is None or self.session.busy or self.session.closing:
            return
        password = self.add_form.password.text()
        self.add_form.password.clear()
        try:
            entry = self.add_form.prepared()
            if not password:
                raise ValueError("Enter a non-empty password.")
        except ValueError as error:
            # prepare_manual_entry raises only fixed, non-secret messages.
            self.add_form.error_source = str(error)
            self.add_form.retranslate()
        else:
            self.add_form.clear_credentials()
            self.add_form.error_source = ""
            self._adding = True
            self.session.add_account(entry, password)
        finally:
            password = ""

    def reset_change(self) -> None:
        self.edit_form.reset()
        self.delete_form.reset()
        self._change_index, self._change_vault = None, None
        self._changing = False

    def show_change_form(self, index: int, *, delete: bool) -> None:
        vault = self.session.vault
        if (
            vault is None
            or self.session.busy
            or self.session.closing
            or type(index) is not int
            or not 0 <= index < len(vault.entries)
        ):
            return
        self.reset_change()
        self.add_form.reset()
        self.qr_form.reset()
        self._change_index, self._change_vault = index, vault
        self._deleting = delete
        entry = vault.entries[index]
        form = self.delete_form if delete else self.edit_form
        form.populate(entry.issuer or "", entry.account_name or "", index)
        self._form_pages.setCurrentIndex(5 if delete else 4)
        self.retranslate()
        (form.password if delete else form.issuer).setFocus()

    def cancel_change(self) -> None:
        if self.session.busy:
            return
        self.reset_change()
        self._form_pages.setCurrentIndex(2 if self.session.vault is not None else 0)
        self.retranslate()

    def submit_change(self) -> None:
        if (
            self.session.busy
            or self.session.closing
            or self.session.vault is None
            or self._change_vault is not self.session.vault
            or self._change_index is None
            or self._form_pages.currentIndex() != (5 if self._deleting else 4)
        ):
            return
        form = self.delete_form if self._deleting else self.edit_form
        password = form.password.text()
        form.password.clear()
        if not password:
            form.error_source = "Enter a non-empty password."
        elif not self._deleting and (
            not form.issuer.text().strip() or not form.name.text().strip()
        ):
            form.error_source = "Enter a service and account name."
        else:
            form.error_source = ""
            self._changing = True
            if self._deleting:
                self.session.delete_account(
                    self._change_index, password, confirmed=True
                )
            else:
                self.session.edit_account(
                    self._change_index, form.issuer.text(), form.name.text(), password
                )
        password = ""
        form.retranslate()

    def choose_file(self, create: bool) -> None:
        if self.session.busy or self.session.closing:
            return
        directory = ""
        try:
            directory = str(default_vault_directory())
        except OSError:
            # A suggestion must not prevent selecting a different location.
            pass
        if create:
            selected, _ = QFileDialog.getSaveFileName(
                self,
                text("Create vault"),
                str(Path(directory) / DEFAULT_VAULT_NAME),
                text("Vault files (*.d2fa);;All files (*)"),
                options=QFileDialog.Option.DontConfirmOverwrite,
            )
        else:
            selected, _ = QFileDialog.getOpenFileName(
                self,
                text("Open existing vault"),
                directory,
                text("Vault files (*.d2fa);;All files (*)"),
            )
        if selected:
            self.show_form(
                new_gui_vault_path(Path(selected)) if create else Path(selected),
                create=create,
            )

    def clear_inputs(self) -> None:
        self.password.clear()
        self.confirm.clear()
        self.allow_weak.setChecked(False)
        if hasattr(self, "add_form"):
            self.add_form.clear_credentials()
        if hasattr(self, "edit_form"):
            self.edit_form.password.clear()
            self.delete_form.password.clear()
        if hasattr(self, "qr_form"):
            self.qr_form.password.clear()
        if hasattr(self, "backups"):
            self.backups.password.clear()

    def show_form(self, path: Path, *, create: bool) -> None:
        if self.session.busy or self.session.closing:
            return
        self.clear_inputs()
        self._selected, self._create, self._error_source = path, create, ""
        self.file_label.setText(str(path))
        self._form_pages.setCurrentIndex(1)
        self.retranslate()
        self.password.setFocus()

    def submit_form(self) -> None:
        if self.session.busy or self.session.closing or self._selected is None:
            return
        password = self.password.text()
        confirmed = password == self.confirm.text()
        allow_weak = self.allow_weak.isChecked()
        self.clear_inputs()
        if not password or (self._create and not password.strip()):
            self._error_source = "Enter a non-empty password."
        elif self._create and not confirmed:
            self._error_source = "Passwords do not match."
        else:
            self._error_source = ""
            if self._create:
                self.session.create(self._selected, password, allow_weak=allow_weak)
            else:
                self.session.unlock(self._selected, password)
        password = ""
        self.retranslate()

    def cancel_form(self) -> None:
        if self.session.busy:
            return
        self.clear_inputs()
        self._selected, self._error_source = None, ""
        self._form_pages.setCurrentIndex(0)
        self.retranslate()

    def lock_session(self) -> None:
        self.watch_transfer.shutdown()
        self.clear_inputs()
        self.add_form.reset()
        self.reset_change()
        self.qr_form.reset()
        self._importing = False
        self._qr_vault = None
        self.backups.reset()
        self._copying = False
        self._backup_vault = None
        self._adding = False
        self._selected, self._error_source = None, ""
        self.session.lock()
        self._form_pages.setCurrentIndex(0)
        self.retranslate()

    def session_changed(self) -> None:
        unlocked = self.session.vault is not None
        if not unlocked and self._was_unlocked:
            self.watch_transfer.shutdown()
        self.transfer_button.setEnabled(
            unlocked and not self.session.busy and not self.session.closing
        )
        self.temporary_transfer_button.setEnabled(
            not self.session.busy and not self.session.closing
        )
        if self._copying and not self.session.busy:
            self._copying = False
            if self.session.failure is None and self.session.completed_path is not None:
                restored = self.backups.mode == "restore"
                completed = self.session.completed_path
                self.backups.reset()
                self.backups.completed = completed if restored else None
                self.backups.notice_source = (
                    "Backup restored to a new file."
                    if restored
                    else "Encrypted backup exported."
                )
                self._backup_vault = None
            else:
                failure = self.session.failure or VaultFailure.UNEXPECTED
                self.backups.error_source = (
                    "Incorrect backup password or damaged backup."
                    if self.backups.mode == "restore"
                    and failure == VaultFailure.AUTHENTICATION
                    else (
                        "Incorrect vault password."
                        if failure == VaultFailure.AUTHENTICATION
                        else (
                            FAILURE_TEXT[VaultFailure.FORMAT]
                            if failure == VaultFailure.INVALID_INPUT
                            else FAILURE_TEXT[failure]
                        )
                    )
                )
        if (
            self._backup_vault is not None
            and self._backup_vault is not self.session.vault
        ):
            error = self.backups.error_source
            self.backups.reset()
            self.backups.error_source = error
            self._backup_vault = None
        self.backups.update_state(
            unlocked=unlocked, busy=self.session.busy, closing=self.session.closing
        )
        self.accounts.set_vault(self.session.vault)
        self.accounts.set_actions_enabled(
            unlocked and not self.session.busy and not self.session.closing
        )
        if (
            self._qr_vault is not None
            and self._qr_vault is not self.session.vault
            and not self._importing
        ):
            self.qr_form.reset()
            self._qr_vault = None
        if self._importing and not self.session.busy:
            self._importing = False
            if self.session.failure is None and self.session.vault is not None:
                self.qr_form.reset()
                self._qr_vault = None
                self._form_pages.setCurrentIndex(2)
                self.accounts.reveal_entry(len(self.session.vault.entries) - 1)
            else:
                failure = self.session.failure or VaultFailure.UNEXPECTED
                self.qr_form.error_source = {
                    VaultFailure.AUTHENTICATION: "Incorrect vault password.",
                    VaultFailure.INVALID_INPUT: "Check the account fields and try again.",
                }.get(failure, FAILURE_TEXT[failure])
        if self._adding and not self.session.busy:
            self._adding = False
            if self.session.failure is None and self.session.vault is not None:
                self.add_form.reset()
                self._form_pages.setCurrentIndex(2)
                self.accounts.reveal_entry(len(self.session.vault.entries) - 1)
            else:
                failure = self.session.failure or VaultFailure.UNEXPECTED
                self.add_form.error_source = {
                    VaultFailure.AUTHENTICATION: "Incorrect vault password.",
                    VaultFailure.INVALID_INPUT: "Check the account fields and try again.",
                }.get(failure, FAILURE_TEXT[failure])
        if self._changing and not self.session.busy:
            index, deleted = self._change_index, self._deleting
            self._changing = False
            if self.session.failure is None and self.session.vault is not None:
                self.reset_change()
                self._form_pages.setCurrentIndex(2)
                if index is not None:
                    self.accounts.show_saved_change(index, deleted=deleted)
            else:
                failure = self.session.failure or VaultFailure.UNEXPECTED
                change_form = self.delete_form if deleted else self.edit_form
                change_form.error_source = {
                    VaultFailure.AUTHENTICATION: "Incorrect vault password.",
                    VaultFailure.INVALID_INPUT: "Check the account fields and try again.",
                }.get(failure, FAILURE_TEXT[failure])
        if (
            self._change_vault is not None
            and self._change_vault is not self.session.vault
        ):
            self.reset_change()
        if unlocked:
            if not self._was_unlocked:
                self._last_input = time.monotonic()
            if (
                self._form_pages.currentIndex() not in (3, 4, 5, 6)
                or not self._was_unlocked
            ):
                self._form_pages.setCurrentIndex(2)
        elif self.session.closing:
            self.clear_inputs()
        elif self.session.failure is not None:
            self._error_source = FAILURE_TEXT[self.session.failure]
        if not unlocked and self._was_unlocked:
            self.add_form.reset()
            self.qr_form.reset()
            self._qr_vault = None
            self._form_pages.setCurrentIndex(0)
        self._was_unlocked = unlocked
        for control in (
            self.create_button,
            self.open_button,
            self.submit,
            self.back,
            self.password,
            self.confirm,
            self.allow_weak,
        ):
            control.setEnabled(not self.session.busy and not self.session.closing)
        self.lock_button.setEnabled(
            (unlocked or self.session.busy) and not self.session.closing
        )
        self.add_button.setEnabled(
            unlocked and not self.session.busy and not self.session.closing
        )
        self.import_button.setEnabled(
            unlocked and not self.session.busy and not self.session.closing
        )
        self.qr_form.set_saving(self.session.busy or self.session.closing)
        self.add_form.setEnabled(not self.session.busy and not self.session.closing)
        self.add_form.progress.setVisible(self.session.busy)
        for change_form in (self.edit_form, self.delete_form):
            change_form.setEnabled(not self.session.busy and not self.session.closing)
            change_form.progress.setVisible(self.session.busy)
        self.progress.setVisible(self.session.busy)
        self.retranslate()

    def check_idle(self) -> None:
        if (
            self.session.vault is not None
            or self.session.busy
            or self.backups.mode is not None
            or self.watch_transfer.active
        ) and time.monotonic() - self._last_input >= 300:
            self.lock_session()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            hasattr(self, "session")
            and isinstance(watched, QWidget)
            and (watched is self or self.isAncestorOf(watched))
            and event.type()
            in (
                QEvent.Type.KeyPress,
                QEvent.Type.MouseButtonPress,
                QEvent.Type.MouseMove,
                QEvent.Type.Wheel,
                QEvent.Type.TouchBegin,
                QEvent.Type.InputMethod,
            )
        ):
            self._last_input = time.monotonic()
        return super().eventFilter(watched, event)

    def navigate(self, index: int) -> None:
        if hasattr(self, "backups") and index != 1:
            self.backups.reset()
            self._copying = False
            self._backup_vault = None
        if hasattr(self, "password") and index != 0:
            self.clear_inputs()
            if hasattr(self, "add_form"):
                self.add_form.reset()
                self.reset_change()
                self.qr_form.reset()
                self._qr_vault = None
                if self.session.vault is not None and not self.session.busy:
                    self._form_pages.setCurrentIndex(2)
        super().navigate(index)

    def retranslate(self) -> None:
        super().retranslate()
        if not hasattr(self, "lock_button"):
            return
        self.add_button.setText(text("Add account"))
        self.transfer_button.setText(text("Send accounts to Watch"))
        self.temporary_transfer_button.setText(text("Temporary Watch transfer"))
        self.import_button.setText(text("Import QR"))
        self.qr_form.retranslate()
        self.backups.retranslate()
        self.add_form.retranslate()
        self.edit_form.retranslate()
        self.delete_form.retranslate()
        self.create_button.setText(text("Create vault"))
        self.open_button.setText(text("Open existing vault"))
        self.password_label.setText(text("Password"))
        self.confirm_label.setText(text("Repeat password"))
        self.warning.setText(text("Keep your password safe. It cannot be reset."))
        self.allow_weak.setText(text("I accept using a weak password."))
        for control in (
            self.confirm,
            self.confirm_label,
            self.warning,
            self.allow_weak,
        ):
            control.setVisible(self._create)
        self.submit.setText(text("Create vault" if self._create else "Unlock vault"))
        self.back.setText(text("Back"))
        self.lock_button.setText(text("Lock"))
        self.error.setText(text(self._error_source) if self._error_source else "")
        self.progress.setAccessibleName(text("Working…"))
        if self.session.closing:
            status = "Finishing the operation before closing…"
        elif self.session.busy:
            status = "Working…"
        elif self.session.vault is not None:
            status = "Vault unlocked"
        else:
            status = "Vault locked"
        self.status.setText(text(status))
        self.locked_labels[1].hide()
        if self._form_pages.currentIndex() == 1:
            self.headings[0].setText(
                text("Create vault" if self._create else "Unlock vault")
            )
        elif self._form_pages.currentIndex() == 3:
            self.headings[0].setText(text("Add account"))
        elif self._form_pages.currentIndex() == 6:
            self.headings[0].setText(text("Import QR"))
        elif self._form_pages.currentIndex() in (4, 5):
            self.headings[0].setText(
                text(
                    "Delete account"
                    if self._form_pages.currentIndex() == 5
                    else "Edit account"
                )
            )
        count = len(self.session.vault.entries) if self.session.vault is not None else 0
        self.success.setText(
            text("Vault unlocked")
            + "\n"
            + QApplication.translate("Desktop2FA", "%n account(s)", None, count)
        )
        self.accounts.retranslate()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._closing_transfer = True
        if not self.watch_transfer.shutdown():
            self.accounts.shutdown()
            self.session.shutdown()
            event.ignore()
            return
        self.clear_inputs()
        self.backups.reset()
        self._copying = False
        self._backup_vault = None
        self.reset_change()
        if not self.qr_form.shutdown():
            self.accounts.shutdown()
            self.session.shutdown()
            event.ignore()
            return
        if not self.accounts.shutdown():
            self.session.shutdown()
            event.ignore()
            return
        if not self.session.shutdown():
            event.ignore()
            return
        self._idle_timer.stop()
        application = QApplication.instance()
        if application is not None:
            application.removeEventFilter(self)
        super().closeEvent(event)

    def show_transfer(self) -> None:
        if (
            self.session.vault is not None
            and not self.session.busy
            and not self.session.closing
        ):
            if self.watch_transfer.begin(self.session.vault.entries):
                self._last_input = time.monotonic()

    def show_temporary_transfer(self) -> None:
        if not self.session.busy and not self.session.closing:
            if self.watch_transfer.begin(None):
                self._last_input = time.monotonic()

    def _transfer_finished(self) -> None:
        if self._closing_transfer:
            self.close()
