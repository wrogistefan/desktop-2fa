"""Local vault work off the Qt event loop, with explicit result ownership."""

from collections.abc import Callable
from enum import Enum
from pathlib import Path
from typing import Literal

from PySide6.QtCore import QObject, QThread, Signal, Slot

from desktop_2fa.entry_service import ParsedOtpauth, add_prepared
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import (
    CorruptedVault,
    EntryAlreadyExists,
    ExportRefused,
    InvalidPassword,
    PermissionDenied,
    UnsupportedFormat,
    VaultConflict,
    VaultDurabilityError,
    VaultIOError,
    VaultNotFound,
)

from .account_changes import change_selected
from .backups import copy_verified

WRITE_OPERATIONS = {"add", "edit", "delete"}
COPY_OPERATIONS = {"export", "restore"}
Operation = Literal["create", "unlock", "add", "edit", "delete", "export", "restore"]


class VaultFailure(Enum):
    """Fixed identifiers only; never raw exceptions, passwords or file paths."""

    AUTHENTICATION = "authentication"
    FORMAT = "format"
    NOT_FOUND = "not_found"
    PERMISSION = "permission"
    DESTINATION_EXISTS = "destination_exists"
    CONFLICT = "conflict"
    UNCERTAIN_WRITE = "uncertain_write"
    IO = "io"
    INVALID_INPUT = "invalid_input"
    UNEXPECTED = "unexpected"
    WEAK_PASSWORD = "weak_password"
    WEAK_REJECTED = "weak_rejected"
    CONFIGURATION = "configuration"
    DUPLICATE_ENTRY = "duplicate_entry"


class _VaultWork(QThread):
    def __init__(
        self,
        owner: QObject,
        operation: Operation,
        path: Path,
        password: str,
        generation: int,
        creation_policy: Callable[[str, bool], VaultFailure | None] | None,
        allow_weak: bool,
        entry: ParsedOtpauth | None = None,
        revisions: dict[str, bytes] | None = None,
        index: int | None = None,
        labels: tuple[str, str] | None = None,
        destination: Path | None = None,
    ) -> None:
        super().__init__(owner)
        self.operation = operation
        self.path = path
        self.generation = generation
        self._password = password
        self._creation_policy = creation_policy
        self._allow_weak = allow_weak
        self._entry = entry
        self._revisions = revisions
        self._index, self._labels = index, labels
        self.destination = destination
        self.completed_path: Path | None = None
        self.result: Vault | None = None
        self.failure: VaultFailure | None = None

    def run(self) -> None:
        try:
            if self.operation == "create":
                if self._creation_policy is not None:
                    self.failure = self._creation_policy(
                        self._password, self._allow_weak
                    )
                    if self.failure is not None:
                        return
                vault = Vault()
                # Atomic create-only publication; never replace an existing file.
                vault.save(self.path, self._password, overwrite=False)
                self.result = vault
            elif self.operation in COPY_OPERATIONS:
                if self.destination is None or (
                    self.operation == "export" and self._revisions is None
                ):
                    raise ValueError("Copy context is required")
                copy_verified(
                    self.path,
                    self.destination,
                    self._password,
                    self._revisions if self.operation == "export" else None,
                )
                self.completed_path = self.destination
            elif self.operation in WRITE_OPERATIONS:
                candidate = Vault.load(self.path, self._password)
                if self._revisions is None or any(
                    self._revisions.get(key) != revision
                    for key, revision in candidate._revisions.items()
                ):
                    raise VaultConflict("Vault revision changed")
                if self.operation == "add":
                    if self._entry is None:
                        raise ValueError("Account input is required")
                    add_prepared(candidate, self._entry)
                else:
                    if self._index is None or (
                        self.operation == "edit" and self._labels is None
                    ):
                        raise ValueError("Selected account is required")
                    change_selected(
                        candidate,
                        self._index,
                        self._labels if self.operation == "edit" else None,
                    )
                candidate.save(self.path, self._password)
                self.result = candidate
            else:
                self.result = Vault.load(self.path, self._password)
        except EntryAlreadyExists:
            self.failure = VaultFailure.DUPLICATE_ENTRY
        except InvalidPassword:
            self.failure = VaultFailure.AUTHENTICATION
        except (UnsupportedFormat, CorruptedVault):
            self.failure = VaultFailure.FORMAT
        except VaultNotFound:
            self.failure = VaultFailure.NOT_FOUND
        except PermissionDenied:
            self.failure = VaultFailure.PERMISSION
        except ExportRefused:
            self.failure = VaultFailure.DESTINATION_EXISTS
        except VaultConflict:
            self.failure = VaultFailure.CONFLICT
        except VaultDurabilityError:
            self.failure = VaultFailure.UNCERTAIN_WRITE
        except (VaultIOError, OSError):
            self.failure = VaultFailure.IO
        except (ValueError, TypeError):
            self.failure = VaultFailure.INVALID_INPUT
        except Exception:
            # Do not log exception details or transmit them through Qt signals.
            self.failure = VaultFailure.UNEXPECTED
        finally:
            self._password = ""  # Release reference; Python cannot guarantee erasure.
            self._entry = None
            self._labels = None


class VaultSession(QObject):
    """One operation at a time; passwords are never retained in an open session.

    Call from the owning GUI thread. Before deleting this owner or quitting Qt,
    call shutdown(). If False, defer close until ready_to_close is emitted.
    Lock/close invalidates an in-flight result but cannot cancel native KDF/I/O;
    a create already in progress may still publish its requested new file.
    """

    changed = Signal()
    ready_to_close = Signal()

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        creation_policy: Callable[[str, bool], VaultFailure | None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.vault: Vault | None = None
        self.path: Path | None = None
        self.failure: VaultFailure | None = None
        self._worker: _VaultWork | None = None
        self.completed_path: Path | None = None
        self._generation = 0
        self._closing = False
        self._creation_policy = creation_policy

    @property
    def busy(self) -> bool:
        return self._worker is not None

    @property
    def closing(self) -> bool:
        return self._closing

    def _check_thread(self) -> None:
        if QThread.currentThread() != self.thread():
            raise RuntimeError("Vault session requires its owning GUI thread")

    def create(self, path: Path, password: str, *, allow_weak: bool = False) -> None:
        self._start("create", path, password, allow_weak=allow_weak)

    def unlock(self, path: Path, password: str) -> None:
        self._start("unlock", path, password)

    def add_account(self, entry: ParsedOtpauth, password: str) -> None:
        self._check_thread()
        if self.vault is None or self.path is None:
            raise RuntimeError("Unlock the vault before adding an account")
        self._start("add", self.path, password, entry=entry)

    def export_backup(self, destination: Path, password: str) -> None:
        self._check_thread()
        if self.vault is None or self.path is None:
            raise RuntimeError("Unlock the vault before export")
        self._start("export", self.path, password, destination=destination)

    def restore_backup(self, source: Path, destination: Path, password: str) -> None:
        self._start("restore", source, password, destination=destination)

    def edit_account(self, index: int, issuer: str, name: str, password: str) -> None:
        self._change_account("edit", index, password, labels=(issuer, name))

    def delete_account(
        self, index: int, password: str, *, confirmed: bool = False
    ) -> None:
        if confirmed is not True:
            raise ValueError("Confirm account deletion")
        self._change_account("delete", index, password)

    def _change_account(
        self,
        operation: Operation,
        index: int,
        password: str,
        *,
        labels: tuple[str, str] | None = None,
    ) -> None:
        self._check_thread()
        if self.vault is None or self.path is None:
            raise RuntimeError("Unlock the vault before changing an account")
        if type(index) is not int or not 0 <= index < len(self.vault.entries):
            raise ValueError("Select an account first.")
        self._start(operation, self.path, password, index=index, labels=labels)

    def _start(
        self,
        operation: Operation,
        path: Path,
        password: str,
        *,
        allow_weak: bool = False,
        entry: ParsedOtpauth | None = None,
        index: int | None = None,
        labels: tuple[str, str] | None = None,
        destination: Path | None = None,
    ) -> None:
        self._check_thread()
        if self.busy or self._closing:
            raise RuntimeError("Vault session is busy or closing")
        if not isinstance(password, str):
            raise TypeError("Password must be a string")
        if not password:
            raise ValueError("Password must not be empty")
        self._generation += 1
        revisions = dict(self.vault._revisions) if self.vault is not None else None
        self.failure = None
        self.completed_path = None
        if operation not in WRITE_OPERATIONS | COPY_OPERATIONS:
            self.vault, self.path = None, None
        worker = _VaultWork(
            self,
            operation,
            path,
            password,
            self._generation,
            self._creation_policy,
            allow_weak,
            entry.copy() if entry is not None else None,
            revisions,
            index,
            labels,
            destination,
        )
        worker.finished.connect(self._finished)
        self._worker = worker
        try:
            worker.start()
        except Exception:
            self._worker = None
            worker._password = ""
            worker._entry = None
            worker._labels = None
            self.failure = VaultFailure.UNEXPECTED
            worker.deleteLater()
        self.changed.emit()

    def lock(self) -> None:
        self._check_thread()
        self._generation += 1
        self.vault, self.path, self.failure = None, None, None
        self.completed_path = None
        self.changed.emit()

    def shutdown(self) -> bool:
        self._check_thread()
        self._closing = True
        self.lock()
        return not self.busy

    @Slot()
    def _finished(self) -> None:
        worker = self._worker
        if worker is None:
            return
        # finished is queued to this object's GUI thread; run() has returned.
        # Join the final thread teardown before allowing owner destruction.
        worker.wait()
        self._worker = None
        if worker.generation == self._generation and not self._closing:
            if worker.operation in COPY_OPERATIONS:
                self.completed_path = worker.completed_path
            elif worker.operation not in WRITE_OPERATIONS or worker.result is not None:
                self.vault = worker.result
                self.path = worker.path if worker.result is not None else None
            self.failure = worker.failure
            if (
                worker.operation in WRITE_OPERATIONS or worker.operation == "export"
            ) and worker.failure in {
                VaultFailure.CONFLICT,
                VaultFailure.FORMAT,
                VaultFailure.NOT_FOUND,
            }:
                self.vault, self.path = None, None
            if (
                worker.operation in WRITE_OPERATIONS
                and worker.failure == VaultFailure.UNCERTAIN_WRITE
            ):
                self.vault, self.path = None, None
        worker.result = None
        worker.deleteLater()
        self.changed.emit()
        if self._closing:
            self.ready_to_close.emit()
