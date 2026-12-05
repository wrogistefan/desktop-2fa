"""Synthetic encrypted backup/restore, create-only publication and UI ownership."""

import os
import threading
import time

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit

from desktop_2fa.app.backups import copy_verified
from desktop_2fa.app.vault_session import VaultFailure, _VaultWork
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import (
    ExportRefused,
    VaultDurabilityError,
    VaultIOError,
    VaultValidationError,
)
from tests.test_gui_add_account import PASSWORD, SECRET, wait_until
from tests.test_gui_add_account import form as form


def begin(window, destination, *, restore=False, source=None, password=PASSWORD):
    window.navigate(1)
    window.begin_backup(restore=restore)
    panel = window.backups
    panel.destination = destination
    if source is not None:
        panel.source = source
    panel.password.setText(password)
    panel.retranslate()
    return panel


def test_round_trip_preserves_source_data_parameters_and_password(form, tmp_path):
    window, source, _, _ = form
    before = source.read_bytes()
    snapshot = window.session.vault
    backup, restored = tmp_path / "backup.d2fa", tmp_path / "restored.d2fa"
    panel = begin(window, backup)
    assert panel.password.echoMode() == QLineEdit.EchoMode.Password
    panel.save.click()
    assert not panel.password.text() and not panel.cancel.isEnabled()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is snapshot and window.session.path == source
    assert source.read_bytes() == before and backup.read_bytes() != before
    assert Vault.load(backup, PASSWORD).data == snapshot.data
    assert panel.notice_source and panel.completed is None
    window.lock_session()
    encrypted_backup = backup.read_bytes()
    panel = begin(window, restored, restore=True, source=backup)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is None and window.session.path is None
    assert backup.read_bytes() == encrypted_backup
    assert Vault.load(restored, PASSWORD).data == snapshot.data
    assert panel.completed == restored and not panel.password.text()
    panel.open.click()
    assert window.pages.currentIndex() == 0 and window._selected == restored
    assert window.session.vault is None and not window.password.text()
    window.password.setText(PASSWORD)
    window.submit_form()
    wait_until(lambda: not window.session.busy)
    assert (
        window.session.path == restored and window.session.vault.data == snapshot.data
    )


@pytest.mark.parametrize("restore", [False, True])
@pytest.mark.parametrize(
    "failure", ["password", "corruption", "occupied", "same", "io", "validation"]
)
def test_failed_copy_keeps_all_existing_files(
    form, tmp_path, monkeypatch, restore, failure
):
    window, source, _, _ = form
    destination = tmp_path / "new.d2fa"
    if restore:
        copy = tmp_path / "source-backup.d2fa"
        copy.write_bytes(source.read_bytes())
        source = copy
    if failure == "corruption":
        data = bytearray(source.read_bytes())
        data[-1] ^= 1
        source.write_bytes(data)
    elif failure == "occupied":
        destination.write_bytes(b"SYNTHETIC occupied destination")
    elif failure == "same":
        destination = source
    elif failure == "io":

        def failed(*args, **kwargs):
            raise VaultIOError("synthetic I/O failure")

        monkeypatch.setattr(Vault, "save", failed)
    elif failure == "validation":

        def invalid(*args, **kwargs):
            raise VaultValidationError("synthetic invalid source model")

        monkeypatch.setattr(Vault, "save", invalid)
    snapshot = window.session.vault
    before = {p: p.read_bytes() for p in (source, destination) if p.exists()}
    panel = begin(
        window,
        destination,
        restore=restore,
        source=source,
        password="synthetic wrong" if failure == "password" else PASSWORD,
    )
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert all(p.read_bytes() == data for p, data in before.items())
    if destination not in before:
        assert not destination.exists()
    assert panel.error_source and not panel.password.text() and panel.completed is None
    if failure == "validation":
        assert (
            panel.error_source
            == "This file is damaged or unsupported. Choose another vault."
        )
    # Independent restore failures must not discard an unrelated open vault.
    if restore or failure in ("password", "occupied", "same", "io"):
        assert window.session.vault is snapshot


@pytest.mark.parametrize("restore", [False, True])
def test_destination_created_during_work_is_not_overwritten(
    form, tmp_path, monkeypatch, restore
):
    window, source, _, _ = form
    destination = tmp_path / "racing.d2fa"
    before = source.read_bytes()
    original = Vault.save

    def raced(candidate, path, password, **kwargs):
        destination.write_bytes(b"SYNTHETIC competing creator")
        return original(candidate, path, password, **kwargs)

    monkeypatch.setattr(Vault, "save", raced)
    panel = begin(window, destination, restore=restore, source=source)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert destination.read_bytes() == b"SYNTHETIC competing creator"
    assert source.read_bytes() == before and panel.error_source


@pytest.mark.parametrize("external_change", ["add", "delete"])
def test_stale_export_refused_without_losing_external_edit(
    form, tmp_path, external_change
):
    window, source, _, _ = form
    other = Vault.load(source, PASSWORD)
    if external_change == "add":
        other.add_entry("external", "Synthetic", SECRET)
    else:
        other.entries.clear()
    other.save(source, PASSWORD)
    before = source.read_bytes()
    destination = tmp_path / "stale.d2fa"
    panel = begin(window, destination)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure == VaultFailure.CONFLICT
    assert window.session.vault is None and panel.error_source
    assert source.read_bytes() == before and not destination.exists()


@pytest.mark.parametrize("alias", ["symlink", "hardlink"])
def test_source_destination_alias_refused(form, tmp_path, alias):
    _, source, _, _ = form
    target = tmp_path / "alias.d2fa"
    try:
        if alias == "symlink":
            target.symlink_to(source)
        else:
            os.link(source, target)
    except OSError:
        pytest.skip("Host does not permit this file link")
    before = source.read_bytes()
    with pytest.raises(ExportRefused):
        copy_verified(source, target, PASSWORD, None)
    assert source.read_bytes() == before


@pytest.mark.parametrize("restore", [False, True])
@pytest.mark.parametrize("action", ["cancel", "navigate", "lock"])
def test_unsubmitted_forms_clear_without_writing(form, tmp_path, restore, action):
    window, source, _, _ = form
    destination = tmp_path / "cancelled.d2fa"
    panel = begin(window, destination, restore=restore, source=source)
    if action == "cancel":
        panel.cancel.click()
    elif action == "navigate":
        window.navigate(2)
    else:
        window.lock_session()
    assert (
        not panel.password.text() and panel.source is None and panel.destination is None
    )
    assert not destination.exists()


@pytest.mark.parametrize("action", ["lock", "close"])
@pytest.mark.parametrize("restore", [False, True])
def test_inflight_copy_may_finish_but_cannot_reopen_or_repopulate(
    form, tmp_path, monkeypatch, action, restore
):
    window, source, _, _ = form
    destination = tmp_path / "late.d2fa"
    entered, release = threading.Event(), threading.Event()
    original = Vault.save

    def delayed(candidate, path, password, **kwargs):
        entered.set()
        assert release.wait(10)
        return original(candidate, path, password, **kwargs)

    monkeypatch.setattr(Vault, "save", delayed)
    panel = begin(window, destination, restore=restore, source=source)
    panel.save.click()
    worker = window.session._worker
    try:
        wait_until(entered.is_set)
        if action == "lock":
            window.lock_session()
        else:
            window.close()
        assert not panel.password.text() and panel.mode is None
    finally:
        release.set()
        wait_until(lambda: not window.session.busy)
    assert destination.is_file() and window.session.vault is None
    assert panel.completed is None and not panel.notice_source and panel.mode is None
    assert worker._password == "" and worker.result is None


def test_restore_form_idle_lock_when_no_vault_open(form, tmp_path):
    window, source, _, _ = form
    window.lock_session()
    panel = begin(window, tmp_path / "idle.d2fa", restore=True, source=source)
    window._last_input = time.monotonic() - 301
    window.check_idle()
    assert not panel.password.text() and panel.mode is None


def test_file_dialog_cancel_extension_and_nested_lock(form, tmp_path, monkeypatch):
    window, _, _, _ = form
    panel = begin(window, tmp_path / "unused.d2fa")
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        lambda *a, **k: (str(tmp_path / "suffixless"), ""),
    )
    window.choose_backup_destination()
    assert (
        panel.destination == tmp_path / "suffixless.d2fa" and not panel.password.text()
    )
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: ("", ""))
    window.choose_backup_destination()
    assert panel.destination == tmp_path / "suffixless.d2fa"

    def locked(*args, **kwargs):
        window.lock_session()
        return str(tmp_path / "late"), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", locked)
    window.choose_backup_destination()
    assert panel.destination is None


@pytest.mark.parametrize("restore", [False, True])
def test_uncertain_publication_reports_new_destination_without_touching_source(
    form, tmp_path, monkeypatch, restore
):
    window, source, _, _ = form
    destination = tmp_path / "uncertain.d2fa"
    before = source.read_bytes()
    snapshot = window.session.vault
    original = Vault.save

    def uncertain(candidate, path, password, **kwargs):
        original(candidate, path, password, **kwargs)
        raise VaultDurabilityError("synthetic post-publication failure")

    monkeypatch.setattr(Vault, "save", uncertain)
    panel = begin(window, destination, restore=restore, source=source)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert source.read_bytes() == before and destination.exists()
    assert window.session.failure == VaultFailure.UNCERTAIN_WRITE
    assert (
        panel.error_source
        and panel.completed is None
        and window.session.vault is snapshot
    )


def test_start_failure_releases_password_and_keeps_source_session(
    form, tmp_path, monkeypatch
):
    window, _, _, _ = form
    snapshot = window.session.vault

    def failed(worker):
        raise RuntimeError("synthetic thread-start failure")

    monkeypatch.setattr(_VaultWork, "start", failed)
    panel = begin(window, tmp_path / "start.d2fa")
    panel.save.click()
    assert not window.session.busy and window.session.vault is snapshot
    assert panel.error_source and not panel.password.text()


def test_keyboard_explicit_submit_and_empty_fields(form, tmp_path):
    window, _, _, _ = form
    panel = begin(window, tmp_path / "keyboard.d2fa")
    panel.password.clear()
    panel.save.click()
    assert panel.error_source and not window.session.busy
    panel.password.setText(PASSWORD)
    panel.save.setFocus()
    QTest.keyClick(panel.save, Qt.Key.Key_Return)
    wait_until(lambda: not window.session.busy)
    assert (tmp_path / "keyboard.d2fa").exists()


@pytest.mark.parametrize("language", ["en", "pl", "de", "it", "ja"])
def test_live_language_keeps_paths_password_and_updates_copy_labels(
    form, tmp_path, language
):
    window, source, localization, _ = form
    destination = tmp_path / "language.d2fa"
    panel = begin(window, destination, restore=True, source=source)
    localization.apply(language)
    QApplication.processEvents()
    assert panel.source == source and panel.destination == destination
    assert panel.password.text() == PASSWORD
    assert (
        panel.save.text()
        == {
            "en": "Restore backup",
            "pl": "Przywróć kopię",
            "de": "Sicherung wiederherstellen",
            "it": "Ripristina backup",
            "ja": "バックアップを復元",
        }[language]
    )
    if language != "en":
        assert panel.save.text() != "Restore backup"
    assert "%1" not in panel.destination_label.text()


@pytest.mark.parametrize(
    "kind", ["missing", "unsupported", "directory", "dangling_target"]
)
def test_restore_invalid_input_never_touches_current_vault(form, tmp_path, kind):
    window, current, _, _ = form
    source, destination = tmp_path / "input.d2fa", tmp_path / "new.d2fa"
    if kind == "unsupported":
        data = bytearray(current.read_bytes())
        data[4] = 2
        source.write_bytes(data)
    elif kind == "directory":
        source = tmp_path
    elif kind == "dangling_target":
        source.write_bytes(current.read_bytes())
        try:
            destination.symlink_to(tmp_path / "missing-link-target")
        except OSError:
            pytest.skip("Host does not permit symbolic links")
    before = current.read_bytes()
    snapshot = window.session.vault
    panel = begin(window, destination, restore=True, source=source)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert current.read_bytes() == before and window.session.vault is snapshot
    assert panel.error_source and panel.completed is None
    assert not destination.exists()
    if kind == "dangling_target":
        assert destination.is_symlink()


def test_restore_success_preserves_open_session_until_explicit_open(form, tmp_path):
    window, current, _, _ = form
    source, destination = tmp_path / "other.d2fa", tmp_path / "restored.d2fa"
    other = Vault()
    other.add_entry("different", "Synthetic", SECRET)
    other.save(source, "SYNTHETIC independent backup password")
    snapshot = window.session.vault
    before = current.read_bytes()
    panel = begin(
        window,
        destination,
        restore=True,
        source=source,
        password="SYNTHETIC independent backup password",
    )
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is snapshot and window.session.path == current
    assert current.read_bytes() == before
    assert (
        Vault.load(destination, "SYNTHETIC independent backup password").data
        == other.data
    )
    assert panel.completed == destination
