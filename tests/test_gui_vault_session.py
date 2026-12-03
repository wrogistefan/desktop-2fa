"""Synthetic vault/session regressions, with no default path or user data."""

import importlib
import os
import threading
import time

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QThread, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from desktop_2fa.app.vault_session import VaultFailure, VaultSession
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import (
    CorruptedVault,
    InvalidPassword,
    PermissionDenied,
    UnsupportedFormat,
    VaultConflict,
    VaultDurabilityError,
    VaultIOError,
    VaultNotFound,
)

PASSWORD = "SYNTHETIC test password, never a user credential"


@pytest.mark.parametrize("operation", ["create", "unlock"])
def test_thread_start_failure_releases_password_and_allows_retry(
    session, tmp_path, monkeypatch, operation, capsys
):
    from desktop_2fa.app.vault_session import _VaultWork

    _, owner = session
    original_start = _VaultWork.start
    failed_workers = []

    def fail_start(worker):
        failed_workers.append(worker)
        raise RuntimeError("SYNTHETIC private thread diagnostic")

    monkeypatch.setattr(_VaultWork, "start", fail_start)
    path = tmp_path / "synthetic.bin"
    getattr(owner, operation)(path, PASSWORD)
    assert not owner.busy and owner.failure is VaultFailure.UNEXPECTED
    assert owner.vault is None and owner.path is None and not path.exists()
    assert failed_workers[0]._password == ""
    output = capsys.readouterr()
    assert not output.out and not output.err

    monkeypatch.setattr(_VaultWork, "start", original_start)
    monkeypatch.setattr(Vault, "save", lambda *args, **kwargs: None)
    monkeypatch.setattr(Vault, "load", lambda *args, **kwargs: Vault())
    getattr(owner, operation)(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.vault is not None and owner.failure is None


def wait_until(predicate, timeout=15):
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        QTest.qWait(10)
    assert predicate(), "Synthetic worker did not settle before timeout"


@pytest.fixture
def session():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    instance = VaultSession()
    yield app, instance
    instance.shutdown()
    wait_until(lambda: not instance.busy)
    app.processEvents()


def test_real_create_lock_unlock_and_wrong_password_preserve_file(session, tmp_path):
    _, owner = session
    path = tmp_path / "synthetic-vault.bin"
    owner.create(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.failure is None
    assert owner.vault is not None
    assert owner.path == path
    before = path.read_bytes()
    owner.lock()
    assert owner.vault is None and owner.path is None
    owner.unlock(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.vault is not None and owner.failure is None
    owner.lock()
    owner.unlock(path, "SYNTHETIC incorrect password")
    wait_until(lambda: not owner.busy)
    assert owner.vault is None and owner.path is None
    assert owner.failure is VaultFailure.AUTHENTICATION
    assert path.read_bytes() == before


def test_create_refuses_occupied_destination(session, tmp_path):
    _, owner = session
    path = tmp_path / "occupied.bin"
    path.write_bytes(b"synthetic existing file")
    before = path.read_bytes()
    owner.create(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.failure is VaultFailure.DESTINATION_EXISTS
    assert owner.vault is None
    assert path.read_bytes() == before


@pytest.mark.parametrize("blob", [b"invalid synthetic file", b"D2FA\x7f" + b"x" * 80])
def test_invalid_or_unsupported_file_is_never_reinitialized(session, tmp_path, blob):
    _, owner = session
    path = tmp_path / "invalid.bin"
    path.write_bytes(blob)
    owner.unlock(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.failure is VaultFailure.FORMAT
    assert owner.vault is None
    assert path.read_bytes() == blob


def test_tampered_ciphertext_fails_without_modifying_file(session, tmp_path):
    _, owner = session
    path = tmp_path / "tampered.bin"
    Vault().save(path, PASSWORD, overwrite=False)
    blob = bytearray(path.read_bytes())
    blob[-1] ^= 1
    path.write_bytes(blob)
    owner.unlock(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.failure is VaultFailure.AUTHENTICATION
    assert owner.vault is None
    assert path.read_bytes() == blob


def test_missing_file_is_not_created(session, tmp_path):
    _, owner = session
    path = tmp_path / "absent.bin"
    owner.unlock(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.failure is VaultFailure.NOT_FOUND
    assert not path.exists()


@pytest.mark.parametrize("close", [False, True])
def test_late_result_is_discarded_and_event_loop_remains_live(
    session, tmp_path, monkeypatch, close
):
    app, owner = session
    entered, release = threading.Event(), threading.Event()
    worker_threads = []

    def blocked_load(path, password):
        worker_threads.append(QThread.currentThread())
        entered.set()
        assert release.wait(10)
        return Vault()

    monkeypatch.setattr(Vault, "load", blocked_load)
    ticks = []
    ready = []
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(True))
    timer.start(1)
    owner.ready_to_close.connect(lambda: ready.append(True))
    try:
        owner.unlock(tmp_path / "synthetic.bin", PASSWORD)
        wait_until(entered.is_set)
        wait_until(lambda: len(ticks) >= 3)
        assert worker_threads[0] != app.thread()
        with pytest.raises(RuntimeError):
            owner.unlock(tmp_path / "another.bin", PASSWORD)
        if close:
            assert owner.shutdown() is False
            assert owner.closing
        else:
            owner.lock()
        assert owner.busy
        assert owner.vault is None
        release.set()
        wait_until(lambda: not owner.busy)
        assert owner.vault is None and owner.path is None
        assert owner.failure is None
        assert bool(ready) == close
    finally:
        release.set()
        timer.stop()


@pytest.mark.parametrize(
    "error, expected",
    [
        (InvalidPassword, VaultFailure.AUTHENTICATION),
        (CorruptedVault, VaultFailure.FORMAT),
        (UnsupportedFormat, VaultFailure.FORMAT),
        (VaultNotFound, VaultFailure.NOT_FOUND),
        (PermissionDenied, VaultFailure.PERMISSION),
        (VaultConflict, VaultFailure.CONFLICT),
        (VaultDurabilityError, VaultFailure.UNCERTAIN_WRITE),
        (VaultIOError, VaultFailure.IO),
        (OSError, VaultFailure.IO),
        (ValueError, VaultFailure.INVALID_INPUT),
        (RuntimeError, VaultFailure.UNEXPECTED),
    ],
)
def test_failures_have_fixed_identifiers_and_release_password(
    session, tmp_path, monkeypatch, error, expected, capsys
):
    _, owner = session

    def fail(path, password):
        raise error("SYNTHETIC diagnostic that must not reach UI or logs")

    monkeypatch.setattr(Vault, "load", fail)
    owner.unlock(tmp_path / "synthetic.bin", PASSWORD)
    worker = owner._worker
    wait_until(lambda: not owner.busy)
    assert owner.failure is expected
    assert owner.vault is None
    assert worker._password == ""
    assert worker.result is None
    captured = capsys.readouterr()
    assert not captured.out and not captured.err


def test_io_failure_before_publication_leaves_destination_absent(
    session, tmp_path, monkeypatch
):
    _, owner = session
    vault_module = importlib.import_module("desktop_2fa.vault.vault")

    def fail(*args, **kwargs):
        raise OSError("synthetic temporary-file failure")

    monkeypatch.setattr(vault_module.tempfile, "mkstemp", fail)
    path = tmp_path / "unwritten.bin"
    owner.create(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.failure is VaultFailure.IO
    assert owner.vault is None and not path.exists()


def test_empty_password_and_shutdown_reject_new_work(session, tmp_path):
    _, owner = session
    with pytest.raises(ValueError):
        owner.create(tmp_path / "empty.bin", "")
    assert not owner.busy
    assert owner.shutdown() is True
    with pytest.raises(RuntimeError):
        owner.unlock(tmp_path / "synthetic.bin", PASSWORD)


def test_post_publication_failure_is_uncertain_not_rollback(
    session, tmp_path, monkeypatch
):
    _, owner = session
    vault_module = importlib.import_module("desktop_2fa.vault.vault")

    def fail(path):
        raise OSError("synthetic completion failure")

    monkeypatch.setattr(vault_module, "sync_parent", fail)
    path = tmp_path / "committed.bin"
    owner.create(path, PASSWORD)
    wait_until(lambda: not owner.busy)
    assert owner.failure is VaultFailure.UNCERTAIN_WRITE
    assert owner.vault is None
    assert Vault.load(path, PASSWORD).entries == []


def test_closing_during_create_does_not_claim_to_cancel_publication(
    session, tmp_path, monkeypatch
):
    _, owner = session
    entered, release = threading.Event(), threading.Event()
    original_save = Vault.save

    def blocked_save(vault, path, password, *, overwrite=True):
        entered.set()
        assert release.wait(10)
        original_save(vault, path, password, overwrite=overwrite)

    monkeypatch.setattr(Vault, "save", blocked_save)
    path = tmp_path / "created-after-close-request.bin"
    try:
        owner.create(path, PASSWORD)
        wait_until(entered.is_set)
        assert owner.shutdown() is False
        release.set()
        wait_until(lambda: not owner.busy)
        assert owner.vault is None and owner.path is None
        assert Vault.load(path, PASSWORD).entries == []
    finally:
        release.set()
