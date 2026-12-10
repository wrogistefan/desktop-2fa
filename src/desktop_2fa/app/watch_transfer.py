"""Opt-in Watch configurator; Qt renders status, shared backend owns protocol."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from desktop_2fa.entry_service import parse_otpauth_url
from desktop_2fa.transfer.discovery import Interface
from desktop_2fa.transfer.lifecycle import Status
from desktop_2fa.transfer.protocol.codec import ProtocolError
from desktop_2fa.transfer.session import Action, Event, Outcome, Phase
from desktop_2fa.transfer.source import Source, transfer_error, visible
from desktop_2fa.vault.models import TotpEntry

from .transfer_worker import InterfaceWorker, TransferWorker
from .window import text


def label() -> QLabel:
    result = QLabel()
    result.setWordWrap(True)
    result.setTextFormat(Qt.TextFormat.PlainText)
    return result


class WatchTransfer(QDialog):
    """One visible source and at most one worker; closing clears and joins.

    The parent retains the dialog until shutdown returns True. Closing/locking
    hides sensitive output immediately; no thread is forcibly terminated.
    """

    ready_to_close = Signal()
    outcome_notice = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setModal(True)
        self.resize(800, 700)
        self.setWindowTitle(text("Watch transfer"))
        self.source = Source()
        self.worker: TransferWorker | None = None
        self.enumerator: InterfaceWorker | None = None
        self.status: Status | None = None
        self._closed = True
        self._previewed = False
        self._rows: list[int] = []
        self._temporary = False
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        layout = QVBoxLayout(body)
        scroll.setWidget(body)
        outer.addWidget(scroll)
        self.description = label()
        self.description.setText(
            text(
                "Add selected accounts to Watch. Desktop accounts stay intact. Keep service recovery codes."
            )
        )
        layout.addWidget(self.description)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            [text("Select"), text("Account"), text("TOTP settings")]
        )
        self.table.setMinimumHeight(190)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemChanged.connect(self._selection)
        layout.addWidget(self.table)
        self.select_all = QPushButton(text("Select eligible accounts (up to 50)"))
        self.select_all.clicked.connect(self._select_all)
        layout.addWidget(self.select_all)
        self.editor = QWidget()
        form = QFormLayout(self.editor)
        self.name, self.issuer, self.secret, self.uri = (QLineEdit() for _ in range(4))
        for field in (self.name, self.issuer, self.secret, self.uri):
            field.setMaxLength(8192)
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        self.uri.setEchoMode(QLineEdit.EchoMode.Password)
        self.algorithm, self.digits = QComboBox(), QComboBox()
        self.algorithm.addItems(["SHA1", "SHA256", "SHA512"])
        self.digits.addItem("6", 6)
        self.digits.addItem("8", 8)
        self.period = QLineEdit("30")
        self.period.setMaxLength(5)
        for title, control in (
            ("Account name", self.name),
            ("Issuer", self.issuer),
            ("Base32 secret", self.secret),
            ("OR otpauth URI (leave name, issuer and secret empty)", self.uri),
            ("Algorithm", self.algorithm),
            ("Digits", self.digits),
            ("Period (seconds)", self.period),
        ):
            form.addRow(text(title), control)
        self.add = QPushButton(text("Add temporary account"))
        self.add.clicked.connect(self.add_temporary)
        form.addRow(self.add)
        self.remove = QPushButton(text("Remove selected temporary accounts"))
        self.remove.clicked.connect(self.remove_temporary)
        form.addRow(self.remove)
        layout.addWidget(self.editor)
        self.network = label()
        self.network.setText(
            text(
                "Choose the LAN adapter shared with Watch. VPNs are not detected. Watch connects to this Desktop."
            )
        )
        layout.addWidget(self.network)
        self.interface = QComboBox()
        self.interface.currentIndexChanged.connect(self.invalidate)
        layout.addWidget(self.interface)
        self.refresh = QPushButton(text("Refresh interfaces"))
        self.refresh.clicked.connect(self.refresh_interfaces)
        layout.addWidget(self.refresh)
        self.manual = QCheckBox(text("Manual address mode (no network discovery)"))
        layout.addWidget(self.manual)
        self.preview_button = QPushButton(text("Preview selection"))
        self.preview_button.clicked.connect(self.preview)
        layout.addWidget(self.preview_button)
        self.preview_label = label()
        layout.addWidget(self.preview_label)
        self.start_button = QPushButton(text("Start transfer"))
        self.start_button.clicked.connect(self.start_transfer)
        layout.addWidget(self.start_button)
        self.endpoint, self.state, self.error = label(), label(), label()
        for widget in (self.endpoint, self.state, self.error):
            layout.addWidget(widget)
        self.code = QLineEdit()
        self.code.setEchoMode(QLineEdit.EchoMode.Password)
        self.code.setMaxLength(16)
        self.code.setPlaceholderText(text("8-digit code displayed on Watch"))
        self.code.returnPressed.connect(self.submit_code)
        layout.addWidget(self.code)
        self.code_button = QPushButton(text("Submit Watch code"))
        self.code_button.clicked.connect(self.submit_code)
        layout.addWidget(self.code_button)
        actions = QHBoxLayout()
        self.cancel = QPushButton(text("Cancel request"))
        self.retry = QPushButton(text("Send same accounts again"))
        self.check = QPushButton(text("Check saved status"))
        self.end = QPushButton(text("End session"))
        for button, action in (
            (self.cancel, Action.CANCEL),
            (self.retry, Action.RETRY),
            (self.check, Action.STATUS),
            (self.end, Action.END),
        ):
            button.clicked.connect(
                lambda checked=False, action=action: self.control(action)
            )
            actions.addWidget(button)
        layout.addLayout(actions)
        self.back = QPushButton(text("Close"))
        self.back.clicked.connect(self.close)
        outer.addWidget(self.back)
        self._controls()

    @property
    def active(self) -> bool:
        return not self._closed

    def begin(self, entries: Sequence[TotpEntry] | None) -> bool:
        if self.worker is not None or self.enumerator is not None:
            return False
        self.source.clear()
        self.source = Source(entries or ())
        self._temporary = entries is None
        self.editor.setVisible(self._temporary)
        self._closed = False
        self.status = None
        self.error.clear()
        self.state.setText(
            text(
                "Temporary accounts stay in memory and are cleared when this window closes."
            )
            if self._temporary
            else ""
        )
        self._render_rows()
        self._controls()
        self.refresh_interfaces()
        self.show()
        return True

    def _render_rows(self) -> None:
        self.table.blockSignals(True)
        rows = self.source.rows()
        self._rows = [row.identity for row in rows]
        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            check = QTableWidgetItem()
            check.setFlags(
                Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable
                if row.issue is None
                else Qt.ItemFlag.NoItemFlags
            )
            check.setCheckState(
                Qt.CheckState.Checked
                if row.identity in self.source.selected
                else Qt.CheckState.Unchecked
            )
            self.table.setItem(index, 0, check)
            self.table.setItem(index, 1, QTableWidgetItem(row.label))
            parameters = (
                row.parameters
                if row.issue is None
                else text("Cannot send: unsupported or invalid account")
            )
            self.table.setItem(index, 2, QTableWidgetItem(parameters))
        self.table.resizeColumnsToContents()
        self.table.blockSignals(False)
        self.invalidate()

    def _selection(self, item: QTableWidgetItem) -> None:
        if item.column() != 0 or self.worker is not None or self._closed:
            return
        try:
            self.source.select(
                self._rows[item.row()], item.checkState() == Qt.CheckState.Checked
            )
            self.invalidate()
        except ProtocolError as error:
            self.error.setText(text(transfer_error(error.code)))
            self._render_rows()

    def _select_all(self) -> None:
        if self.worker is not None:
            return
        for row in self.source.rows():
            if row.issue is None and len(self.source.selected) < 50:
                self.source.select(row.identity, True)
        self._render_rows()

    def add_temporary(self) -> None:
        if self.worker is not None or not self._temporary or self._closed:
            return
        try:
            if self.uri.text():
                if self.name.text() or self.issuer.text() or self.secret.text():
                    raise ValueError
                parsed = parse_otpauth_url(self.uri.text())
                entry = TotpEntry(
                    issuer=parsed["issuer"],
                    account_name=parsed["label"],
                    secret=parsed["secret"],
                    algorithm=parsed["algorithm"],
                    digits=parsed["digits"],
                    period=parsed["period"],
                )
            else:
                period = self.period.text()
                if not period.isascii() or not period.isdecimal():
                    raise ValueError
                entry = TotpEntry.model_validate(
                    {
                        "issuer": self.issuer.text(),
                        "account_name": self.name.text(),
                        "secret": self.secret.text(),
                        "algorithm": self.algorithm.currentText(),
                        "digits": self.digits.currentData(),
                        "period": int(period),
                    }
                )
            self.source.append(entry)
            self._render_rows()
            self.name.clear()
            self.issuer.clear()
            self.error.clear()
        except ProtocolError as error:
            self.error.setText(text(transfer_error(error.code)))
        except Exception:
            self.error.setText(
                text("Check the account name, secret and TOTP settings.")
            )
        finally:
            self.secret.clear()
            self.uri.clear()

    def refresh_interfaces(self) -> None:
        if self.enumerator is not None or self.worker is not None or self._closed:
            return
        self.interface.clear()
        self.invalidate()
        worker = InterfaceWorker()
        self.enumerator = worker
        worker.found.connect(self._interfaces)
        worker.failed.connect(self._interfaces_failed)
        worker.finished.connect(self._enumerated)
        try:
            worker.start()
        except Exception:
            self.enumerator = None
            worker.deleteLater()
            self._interfaces_failed()

    def remove_temporary(self) -> None:
        if self.worker is None and self._temporary and not self._closed:
            for identity in self.source.selected:
                self.source.remove(identity)
            self._render_rows()

    def _interfaces(self, values: tuple[Interface, ...]) -> None:
        if self._closed or (
            self.sender() is not None and self.sender() is not self.enumerator
        ):
            return
        self.interface.addItem(text("Choose a LAN adapter"), None)
        for item in values:
            self.interface.addItem(
                f"{visible(item.name)} — {item.address}", item.address
            )
        if not values:
            self._interfaces_failed()

    def _interfaces_failed(self) -> None:
        if not self._closed:
            self.error.setText(
                text(
                    "No LAN adapters available. Check the transfer installation and network connection."
                )
            )

    def _enumerated(self) -> None:
        worker, self.enumerator = self.enumerator, None
        if worker is not None:
            worker.wait()
            worker.deleteLater()
        if self._closed and self.worker is None:
            self.ready_to_close.emit()

    def invalidate(self, *_: object) -> None:
        self._previewed = False
        self.preview_label.clear()
        self.start_button.setEnabled(False)

    def preview(self) -> None:
        if self.worker is not None or self._closed:
            return
        try:
            self.source.validate()
            rows = [
                f"{row.label} — {row.parameters}"
                for row in self.source.rows()
                if row.identity in self.source.selected
            ]
            self.preview_label.setText("\n".join(rows))
            self._previewed = True
            self.start_button.setEnabled(isinstance(self.interface.currentData(), str))
            self.error.clear()
        except ProtocolError as error:
            self.invalidate()
            self.error.setText(text(transfer_error(error.code)))

    def start_transfer(self) -> None:
        address = self.interface.currentData()
        if (
            self.worker is not None
            or self._closed
            or not self._previewed
            or not isinstance(address, str)
        ):
            return
        try:
            offer = self.source.freeze()
            worker = TransferWorker(
                address, offer, advertise=not self.manual.isChecked()
            )
            self.worker = worker
            self.status = None
            worker.changed.connect(self.changed)
            worker.prompted.connect(self._prompt)
            worker.prompt_closed.connect(self._clear_code)
            worker.unavailable.connect(self._unavailable)
            worker.finished.connect(self._finished)
            self.error.clear()
            self.state.setText(text("Preparing transfer…"))
            self._controls()
            worker.start()
        except Exception:
            self.worker = None
            self._unavailable()
            self._controls()

    def _unavailable(self) -> None:
        if not self._closed:
            self.error.setText(
                text(
                    "Transfer unavailable. This installation needs the private Watch transfer component."
                )
            )

    def _prompt(self) -> None:
        if (
            self._closed
            or self.worker is None
            or (self.sender() is not None and self.sender() is not self.worker)
        ):
            return
        self.code.setEnabled(True)
        self.code_button.setEnabled(True)
        self.code.setFocus()
        self.state.setText(text("Enter the 8-digit code displayed on Watch."))

    def submit_code(self) -> None:
        value = self.code.text().replace(" ", "")
        self.code.clear()
        if self.worker is None or self._closed or not self.code.isEnabled():
            return
        if len(value) != 8 or not value.isascii() or not value.isdecimal():
            self.error.setText(text("Enter exactly 8 digits, including leading zeros."))
            return
        code = bytearray(value, "ascii")
        try:
            self.worker.submit_code(code)
        finally:
            code[:] = b"\0" * len(code)
        self.code.setEnabled(False)
        self.code_button.setEnabled(False)
        self.error.clear()
        self.state.setText(text("Authenticating with Watch…"))

    def _clear_code(self) -> None:
        if self.sender() is not None and self.sender() is not self.worker:
            return
        self.code.clear()
        self.code.setEnabled(False)
        self.code_button.setEnabled(False)

    def changed(self, status: Status) -> None:
        if (
            self._closed
            or self.worker is None
            or (self.sender() is not None and self.sender() is not self.worker)
        ):
            return
        previous = self.status.conversation if self.status is not None else None
        snapshot = status.conversation
        if previous is not None and (
            snapshot.session_id != previous.session_id
            or snapshot.generation < previous.generation
        ):
            return
        self.status = status
        self.endpoint.setText(f"Desktop {status.endpoint}" if status.endpoint else "")
        state = {
            Phase.AUTHENTICATING: "Waiting for Watch to connect…",
            Phase.HELLO: "Authenticated. Waiting for Watch…",
            Phase.REPLY: "Accounts sent. Review and approve them on Watch.",
            Phase.REVIEW: "Waiting for saving on Watch. Accounts are not yet confirmed saved.",
            Phase.OFFLINE: "Connection lost. Waiting for Watch to reconnect; the result is not confirmed.",
            Phase.STATUS: "Reconnected. Checking saved status before any retry…",
            Phase.RETRY: "Watch has no receipt. Accounts may already be saved. You can send the same accounts again with Watch approval.",
            Phase.CANCELLING: "Cancellation requested. Wait for confirmation; saving may already have started.",
        }.get(snapshot.phase, "Session ended.")
        if snapshot.outcome == Outcome.SAVED and snapshot.receipt is not None:
            state = (
                text("Confirmed saved")
                + f": {len(snapshot.receipt.added)} / {len(snapshot.receipt.skipped)} "
                + text("added / skipped")
            )
        elif snapshot.phase == Phase.ENDED:
            state = (
                "Could not confirm the result. Accounts may have been added."
                if snapshot.outcome == Outcome.UNKNOWN
                else "Not saved by this transfer. Desktop accounts stay intact."
            )
        self.state.setText(text(state))
        if snapshot.rejection_code is not None:
            self.error.setText(text(transfer_error(snapshot.rejection_code)))
        elif status.problem is not None or snapshot.problem is not None:
            self.error.setText(
                text(
                    "A connection or cleanup error occurred. Check the result above; cancellation does not undo saving."
                )
            )
        self.retry.setEnabled(snapshot.phase == Phase.RETRY)
        self.check.setEnabled(snapshot.phase == Phase.CONFIRMED)
        self.cancel.setEnabled(snapshot.phase not in {Phase.ENDED, Phase.CONFIRMED})

    def control(self, action: Action) -> None:
        if self._closed or self.worker is None:
            return
        if action == Action.END:
            self.worker.stop()
        elif self.status is not None:
            snapshot = self.status.conversation
            self.worker.post(Event(action, snapshot.generation, snapshot.session_id))

    def _controls(self) -> None:
        editing = self.worker is None and not self._closed
        for control in (
            self.table,
            self.select_all,
            self.editor,
            self.interface,
            self.refresh,
            self.manual,
            self.preview_button,
        ):
            control.setEnabled(editing)
        for control in (
            self.start_button,
            self.code,
            self.code_button,
            self.cancel,
            self.retry,
            self.check,
        ):
            control.setEnabled(False)
        self.end.setEnabled(self.worker is not None)

    def _finished(self) -> None:
        worker, self.worker = self.worker, None
        if worker is not None:
            worker.wait()
            worker.deleteLater()
        self.code.clear()
        self.endpoint.clear()
        self.invalidate()
        self._controls()
        if self._closed and self.enumerator is None:
            self.ready_to_close.emit()

    def shutdown(self) -> bool:
        if not self._closed:
            snapshot = self.status.conversation if self.status is not None else None
            if snapshot is not None and snapshot.outcome == Outcome.SAVED:
                notice = "Watch confirmed saving. Desktop accounts stay intact."
            elif self.worker is not None or (
                snapshot is not None and snapshot.outcome == Outcome.UNKNOWN
            ):
                # GUI observations can lag behind sends on the worker thread.
                # Never infer non-delivery from an absent/early queued snapshot.
                notice = "Could not confirm the result. Accounts may have been added."
            else:
                notice = "Not saved by this transfer. Desktop accounts stay intact."
            self.outcome_notice.emit(notice)
        self._closed = True
        self.hide()
        self.source.clear()
        self.table.setRowCount(0)
        self._rows.clear()
        for field in (self.name, self.issuer, self.secret, self.uri, self.code):
            field.clear()
        for output in (self.preview_label, self.endpoint, self.state, self.error):
            output.clear()
        self.status = None
        if self.worker is not None:
            self.worker.stop()
        return self.worker is None and self.enumerator is None

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.shutdown():
            event.accept()
        else:
            event.ignore()

    def join_shutdown(self) -> None:
        """After app.exec exits: do not destroy Qt owners with live workers."""
        self.shutdown()
        for worker in (self.worker, self.enumerator):
            if worker is not None:
                worker.wait()

    def reject(self) -> None:
        self.close()
