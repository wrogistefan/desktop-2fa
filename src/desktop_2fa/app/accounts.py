"""Account rows and explicitly requested background clipboard work."""

import threading
import time
from collections import Counter
from collections.abc import Callable

from PySide6.QtCore import Qt, QThread, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from desktop_2fa.vault import Vault

from .account_codes import code_at, display_name
from .clipboard import copy_code
from .window import NavigationButton, text

PAGE_SIZE = 50


class _CopyWork(QThread):
    def __init__(
        self, owner: QWidget, code: str, setter: Callable[[str], bool]
    ) -> None:
        super().__init__(owner)
        self._code = code
        self._setter = setter
        self.cancelled = threading.Event()
        self.success = False

    def run(self) -> None:
        try:
            if not self.cancelled.is_set():
                self.success = self._setter(self._code)
        except Exception:
            self.success = False
        finally:
            self._code = ""


class AccountRow(QWidget):
    def __init__(self, index: int, parent: QWidget) -> None:
        super().__init__(parent)
        self.index = index
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(16)
        names = QVBoxLayout()
        self.issuer, self.account = QLabel(), QLabel()
        for label in (self.issuer, self.account):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            label.setSizePolicy(
                QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
            )
            names.addWidget(label)
        layout.addLayout(names, 1)
        values = QVBoxLayout()
        self.code, self.validity = QLabel(), QLabel()
        self.code.setTextFormat(Qt.TextFormat.PlainText)
        self.code.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.code.setStyleSheet("font-size: 24px; font-weight: 600;")
        self.validity.setTextFormat(Qt.TextFormat.PlainText)
        self.validity.setWordWrap(True)
        self.validity.setFixedWidth(144)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setAccessibleName(text("Code validity"))
        values.addWidget(self.code)
        values.addWidget(self.validity)
        values.addWidget(self.progress)
        layout.addLayout(values)
        self.copy = NavigationButton()
        layout.addWidget(self.copy)
        actions = QVBoxLayout()
        self.edit, self.delete = NavigationButton(), NavigationButton()
        actions.addWidget(self.edit)
        actions.addWidget(self.delete)
        layout.addLayout(actions)

    def clear(self) -> None:
        self.code.clear()
        self.issuer.clear()
        self.account.clear()
        self.validity.clear()
        self.progress.setValue(0)
        self.copy.setEnabled(False)
        self.edit.setEnabled(False)
        self.delete.setEnabled(False)


class AccountsPanel(QWidget):
    ready_to_close = Signal()
    edit_requested = Signal(int)
    delete_requested = Signal(int)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        clock: Callable[[], float] = time.time,
        clipboard: Callable[[str], bool] = copy_code,
    ) -> None:
        super().__init__(parent)
        self.clock, self.clipboard = clock, clipboard
        self._vault: Vault | None = None
        self._generation = 0
        self._closing = False
        self._copy: _CopyWork | None = None
        self._copy_context: tuple[int, int, int] | None = None
        self._message = ""
        self._actions_enabled = True
        self._page = 0
        self._matches: list[int] = []
        self.rows: dict[int, AccountRow] = {}
        self._duplicates: Counter[tuple[str, str]] = Counter()
        contents = QVBoxLayout(self)
        contents.setContentsMargins(0, 0, 0, 0)
        contents.setSpacing(16)
        self.search = QLineEdit()
        contents.addWidget(self.search)
        self.notice = QLabel()
        self.notice.setWordWrap(True)
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        contents.addWidget(self.notice)
        self.pager = QWidget(self)
        paging = QHBoxLayout(self.pager)
        paging.setContentsMargins(0, 0, 0, 0)
        self.previous = NavigationButton()
        self.page_label = QLabel()
        self.page_label.setTextFormat(Qt.TextFormat.PlainText)
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.next = NavigationButton()
        paging.addWidget(self.previous)
        paging.addWidget(self.page_label, 1)
        paging.addWidget(self.next)
        contents.addWidget(self.pager)
        self.previous.clicked.connect(lambda: self.change_page(-1))
        self.next.clicked.connect(lambda: self.change_page(1))
        self.list_layout = QVBoxLayout()
        self.list_layout.setSpacing(12)
        contents.addLayout(self.list_layout)
        self.empty = QLabel()
        self.empty.setWordWrap(True)
        contents.addWidget(self.empty)
        contents.addStretch()
        self.search.textChanged.connect(self.filter_changed)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self.retranslate()

    @property
    def busy(self) -> bool:
        return self._copy is not None

    def set_vault(self, vault: Vault | None) -> None:
        if vault is self._vault:
            return
        self._generation += 1
        self._vault = vault
        self._message = ""
        if self._copy is not None:
            self._copy.cancelled.set()
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._duplicates = (
            Counter(
                (
                    display_name(entry.issuer or ""),
                    display_name(entry.account_name or ""),
                )
                for entry in vault.entries
            )
            if vault is not None
            else Counter()
        )
        self.filter_changed()
        if vault is None:
            self._timer.stop()
        elif not self._closing:
            self._timer.start(250)

    def filter_changed(self) -> None:
        self._generation += 1
        if self._copy is not None:
            self._copy.cancelled.set()
        self._page = 0
        self._message = ""
        query = self.search.text().casefold()
        self._matches = (
            [
                index
                for index, entry in enumerate(self._vault.entries)
                if query
                in ((entry.issuer or "") + " " + (entry.account_name or "")).casefold()
            ]
            if self._vault is not None
            else []
        )
        self.rebuild()

    def set_actions_enabled(self, enabled: bool) -> None:
        self._actions_enabled = enabled
        self.refresh()

    def request_change(self, index: int, generation: int, delete: bool) -> None:
        if (
            generation != self._generation
            or not self._actions_enabled
            or self._vault is None
            or self._closing
            or index not in self.rows
        ):
            return
        (self.delete_requested if delete else self.edit_requested).emit(index)

    def show_saved_change(self, index: int, *, deleted: bool) -> None:
        self.search.clear()
        if self._vault is not None and self._vault.entries:
            index = min(index, len(self._vault.entries) - 1)
            self.change_page(index // PAGE_SIZE - self._page)
            self.rows[index].edit.setFocus()
        self._message = "Account deleted." if deleted else "Account updated."
        self.retranslate()

    def reveal_entry(self, index: int) -> None:
        """Show a newly saved entry even when earlier search/paging hid it."""
        self.search.clear()
        if index in self._matches:
            self.change_page(self._matches.index(index) // PAGE_SIZE - self._page)
            self.rows[index].copy.setFocus()
            self._message = "Account added."
            self.retranslate()

    def change_page(self, delta: int) -> None:
        target = self._page + delta
        if target < 0 or target * PAGE_SIZE >= len(self._matches):
            return
        self._generation += 1
        if self._copy is not None:
            self._copy.cancelled.set()
        self._message = ""
        self._page = target
        self.rebuild()

    def rebuild(self) -> None:
        for row in self.rows.values():
            row.clear()
            self.list_layout.removeWidget(row)
            row.hide()
            row.deleteLater()
        self.rows.clear()
        if self._vault is not None:
            for index in self._matches[
                self._page * PAGE_SIZE : (self._page + 1) * PAGE_SIZE
            ]:
                row = AccountRow(index, self)
                row.copy.clicked.connect(
                    lambda checked=False, i=index, g=self._generation: self.copy_row(
                        i, generation=g
                    )
                )
                row.edit.clicked.connect(
                    lambda checked=False, i=index, g=self._generation: self.request_change(
                        i, g, False
                    )
                )
                row.delete.clicked.connect(
                    lambda checked=False, i=index, g=self._generation: self.request_change(
                        i, g, True
                    )
                )
                self.list_layout.addWidget(row)
                self.rows[index] = row
        self.retranslate()

    def retranslate(self) -> None:
        page_count = (len(self._matches) + PAGE_SIZE - 1) // PAGE_SIZE
        self.pager.setVisible(self._vault is not None and page_count > 1)
        self.previous.setText(text("Previous"))
        self.next.setText(text("Next"))
        for button in (self.previous, self.next):
            button.setMinimumWidth(
                button.fontMetrics().horizontalAdvance(button.text()) + 40
            )
        self.previous.setEnabled(self._vault is not None and self._page > 0)
        self.next.setEnabled(self._vault is not None and self._page + 1 < page_count)
        self.page_label.setText(
            text("Page %1 of %2")
            .replace("%1", str(self._page + 1 if page_count else 0))
            .replace("%2", str(page_count))
        )
        self.search.setPlaceholderText(text("Search service or account"))
        self.search.setAccessibleName(text("Search service or account"))
        self.notice.setText(text(self._message) if self._message else "")
        self.empty.setText(
            text(
                "No matching accounts."
                if self.search.text()
                else "This vault has no accounts yet."
            )
        )
        self.empty.setVisible(self._vault is not None and not self._matches)
        if self._vault is not None:
            for index, row in self.rows.items():
                entry = self._vault.entries[index]
                key = (
                    display_name(entry.issuer or ""),
                    display_name(entry.account_name or ""),
                )
                row.issuer.setText(key[0] or text("No service name"))
                account = key[1] or text("No account name")
                if self._duplicates[key] > 1:
                    account += " · " + text("Entry %1").replace("%1", str(index + 1))
                row.account.setText(account)
                row.copy.setText(text("Copy"))
                row.copy.setMinimumWidth(
                    row.copy.fontMetrics().horizontalAdvance(row.copy.text()) + 40
                )
                row.copy.setAccessibleName(
                    text("Copy code, entry %1").replace("%1", str(index + 1))
                )
                for button, source, accessible in (
                    (row.edit, "Edit", "Edit account, entry %1"),
                    (row.delete, "Delete", "Delete account, entry %1"),
                ):
                    button.setText(text(source))
                    button.setAccessibleName(
                        text(accessible).replace("%1", str(index + 1))
                    )
                    button.setMinimumWidth(
                        button.fontMetrics().horizontalAdvance(button.text()) + 40
                    )
                row.progress.setAccessibleName(text("Code validity"))
        self.refresh()

    def refresh(self) -> None:
        if self._vault is None or self._closing:
            return
        try:
            timestamp = int(self.clock())
        except Exception:
            timestamp = -1
        for index, row in self.rows.items():
            row.edit.setEnabled(self._actions_enabled)
            row.delete.setEnabled(self._actions_enabled)
            try:
                entry = self._vault.entries[index]
                code, remaining = code_at(entry, timestamp)
            except Exception:
                row.code.setText("—")
                row.validity.setText(text("Code unavailable. Check this account."))
                row.progress.setValue(0)
                row.copy.setEnabled(False)
            else:
                row.code.setText(code)
                row.validity.setText(
                    text("Valid for %1 s").replace("%1", str(remaining))
                )
                row.progress.setValue(remaining * 1000 // entry.period)
                row.copy.setEnabled(not self.busy)

    def copy_row(self, index: int, *, generation: int | None = None) -> None:
        if generation is not None and generation != self._generation:
            return
        if self._vault is None or self._closing or self.busy or index not in self.rows:
            return
        try:
            timestamp = int(self.clock())
            entry = self._vault.entries[index]
            code, _ = code_at(entry, timestamp)
        except Exception:
            self._message = "Code unavailable. Check this account."
            self.retranslate()
            return
        self._message = ""
        worker = _CopyWork(self, code, self.clipboard)
        self._copy_context = (self._generation, timestamp // entry.period, entry.period)
        self._copy = worker
        worker.finished.connect(self.copy_finished, Qt.ConnectionType.QueuedConnection)
        try:
            worker.start()
        except Exception:
            self._copy, self._copy_context = None, None
            worker._code = ""
            worker.deleteLater()
            self._message = "Copy failed. Clipboard unavailable. Try again."
        self.retranslate()

    @Slot()
    def copy_finished(self) -> None:
        worker = self._copy
        context = self._copy_context
        if worker is None:
            return
        worker.wait()
        self._copy, self._copy_context = None, None
        if (
            context is not None
            and context[0] == self._generation
            and not self._closing
            and self._vault is not None
        ):
            try:
                current = int(self.clock()) // context[2]
            except Exception:
                current = -1
            if not worker.success:
                self._message = "Copy failed. Clipboard unavailable. Try again."
            elif current != context[1]:
                self._message = "Code changed while copying. Copy again."
            else:
                self._message = "Copied. Clipboard history may retain the code."
        worker.deleteLater()
        self.retranslate()
        if self._closing:
            self.ready_to_close.emit()

    def shutdown(self) -> bool:
        self._closing = True
        self._timer.stop()
        self.set_vault(None)
        return not self.busy
