"""Approved vault flows using only temporary, synthetic credentials and files."""

import os
import threading
import time
from functools import partial
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit

from desktop_2fa.app.config import GuiPreferences
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.password_policy import check_creation_password
from desktop_2fa.app.vault_session import VaultFailure, VaultSession
from desktop_2fa.app.vault_window import VaultWindow
from desktop_2fa.vault import Vault

PASSWORD = "SYNTHETIC strong passphrase with several unrelated words 6289"


def wait_until(predicate):
    deadline = time.monotonic() + 15
    while not predicate() and time.monotonic() < deadline:
        QTest.qWait(10)
    assert predicate(), "Synthetic operation timed out"


@pytest.fixture
def form(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    service = Localization(app, GuiPreferences(tmp_path / "gui.ini"), lambda: ["en"])
    service.restore()
    session = VaultSession(
        creation_policy=partial(
            check_creation_password, config_path=tmp_path / "config.toml"
        )
    )
    window = VaultWindow(service, session)
    window.show()
    app.processEvents()
    yield app, window, tmp_path
    window.close()
    wait_until(lambda: not session.busy)
    app.processEvents()
    service.close()


def test_real_create_unlock_wrong_password_and_manual_lock(form):
    _, window, folder = form
    path = folder / "synthetic.bin"
    window.show_form(path, create=True)
    assert window.password.echoMode() == QLineEdit.EchoMode.Password
    assert window.confirm.echoMode() == QLineEdit.EchoMode.Password
    window.password.setText(PASSWORD)
    window.confirm.setText(PASSWORD)
    QTest.keyClick(window.confirm, Qt.Key.Key_Return)
    assert not window.password.text() and not window.confirm.text()
    assert window.session.busy and not window.submit.isEnabled()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is not None
    assert window.status.text() == "Vault unlocked"
    assert window._form_pages.currentIndex() == 2
    before = path.read_bytes()
    window.lock_button.click()
    assert window.session.vault is None and window._form_pages.currentIndex() == 0
    window.show_form(path, create=False)
    window.password.setText("SYNTHETIC wrong password")
    window.submit.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is None
    assert "Check the password" in window.error.text()
    assert path.read_bytes() == before
    window.password.setText(PASSWORD)
    window.submit.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is not None


def test_mismatch_and_cancel_clear_inputs_without_creating_file(form):
    _, window, folder = form
    path = folder / "absent.bin"
    window.show_form(path, create=True)
    window.password.setText(PASSWORD)
    window.confirm.setText("SYNTHETIC mismatch")
    window.submit_form()
    assert window.error.text() == "Passwords do not match."
    assert not window.session.busy and not path.exists()
    assert not window.password.text() and not window.confirm.text()
    window.password.setText(PASSWORD)
    window.cancel_form()
    assert not window.password.text()
    assert window._selected is None


def test_dialog_cancellation_is_a_noop_and_selection_opens_form(form, monkeypatch):
    _, window, folder = form
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: ("", ""))
    window.choose_file(False)
    assert window._selected is None and window._form_pages.currentIndex() == 0
    path = folder / "chosen.bin"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
    window.choose_file(True)
    assert window._selected == path and window._create
    assert not path.exists()


def test_weak_password_requires_explicit_confirmation(form):
    _, window, folder = form
    path = folder / "weak-synthetic.bin"
    window.show_form(path, create=True)
    for confirmed in (False, True):
        window.password.setText("SYNTHETIC")
        window.confirm.setText("SYNTHETIC")
        window.allow_weak.setChecked(confirmed)
        window.submit_form()
        wait_until(lambda: not window.session.busy)
        if not confirmed:
            assert window.session.failure is VaultFailure.WEAK_PASSWORD
            assert not path.exists()
        else:
            assert window.session.vault is not None and path.exists()


def test_language_switch_preserves_form_and_inputs_but_navigation_clears_them(form):
    app, window, folder = form
    window.show_form(folder / "synthetic.bin", create=True)
    window.password.setText(PASSWORD)
    original = window.password
    window.localization.apply("ja")
    app.processEvents()
    assert window.password is original and window.password.text() == PASSWORD
    assert window.submit.text() == "保管庫を作成"
    window.navigate(2)
    assert not window.password.text()


@pytest.mark.parametrize("close", [False, True])
def test_idle_lock_or_close_discards_pending_unlock(form, monkeypatch, close):
    _, window, folder = form
    entered, release = threading.Event(), threading.Event()

    def blocked_load(path, password):
        entered.set()
        assert release.wait(10)
        return Vault()

    monkeypatch.setattr(Vault, "load", blocked_load)
    try:
        window.show_form(folder / "synthetic.bin", create=False)
        window.password.setText(PASSWORD)
        window.submit_form()
        wait_until(entered.is_set)
        if close:
            assert not window.close()
            assert window.isVisible() and window.session.closing
        else:
            window._last_input = time.monotonic() - 301
            window.check_idle()
            assert window._form_pages.currentIndex() == 0
        assert not window.password.text()
        release.set()
        wait_until(lambda: not window.session.busy)
        assert window.session.vault is None
        if close:
            wait_until(lambda: not window.isVisible())
    finally:
        release.set()


def test_existing_destination_is_unchanged_and_error_is_actionable(form):
    _, window, folder = form
    path = folder / "occupied.bin"
    path.write_bytes(b"SYNTHETIC existing data")
    window.show_form(path, create=True)
    window.password.setText(PASSWORD)
    window.confirm.setText(PASSWORD)
    window.submit_form()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is None
    assert window.error.text() == "A file already exists there. Choose another name."
    assert path.read_bytes() == b"SYNTHETIC existing data"


@pytest.mark.parametrize(
    "content, allow, expected",
    [
        ("", False, VaultFailure.WEAK_PASSWORD),
        ("", True, None),
        ("[security]\nreject_weak_passwords = true", True, VaultFailure.WEAK_REJECTED),
        ("[broken", True, VaultFailure.CONFIGURATION),
        (
            '[security]\nreject_weak_passwords = "false"',
            True,
            VaultFailure.CONFIGURATION,
        ),
    ],
)
def test_password_policy_respects_existing_rejection_setting(
    tmp_path, content, allow, expected
):
    path = tmp_path / "synthetic-config.toml"
    path.write_text(content, encoding="utf-8")
    assert check_creation_password("SYNTHETIC", allow, config_path=path) is expected


@pytest.mark.parametrize(
    "name,expected",
    [
        ("new-vault", "new-vault.d2fa"),
        ("new.d2fa", "new.d2fa"),
        ("legacy.bin", "legacy.bin"),
        ("my.vault", "my.vault"),
    ],
)
def test_save_dialog_default_extension_and_explicit_names(
    form, monkeypatch, name, expected
):
    _, window, folder = form
    calls = []

    def choose(*args, **kwargs):
        calls.append(args)
        return str(folder / name), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", choose)
    window.choose_file(True)
    assert calls[0][2] == str(folder / ".desktop-2fa" / "vault.d2fa")
    assert "*.d2fa" in calls[0][3] and "All files (*)" in calls[0][3]
    assert window._selected == folder / expected
    assert not (folder / expected).exists()


@pytest.mark.parametrize("name", ["legacy", "legacy.bin", "current.d2fa"])
def test_open_dialog_never_rewrites_legacy_name(form, monkeypatch, name):
    _, window, folder = form
    calls = []

    def choose(*args, **kwargs):
        calls.append(args)
        return str(folder / name), ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", choose)
    window.choose_file(False)
    assert calls[0][2] == str(folder / ".desktop-2fa")
    assert window._selected == folder / name


@pytest.mark.parametrize("create", [False, True])
def test_default_dialog_cancellation_never_selects_or_changes_vaults(
    form, monkeypatch, create
):
    _, window, folder = form
    directory = folder / ".desktop-2fa"
    directory.mkdir()
    original = {"vault": b"SYNTHETIC legacy", "vault.d2fa": b"SYNTHETIC current"}
    for name, contents in original.items():
        (directory / name).write_bytes(contents)
    monkeypatch.setenv("DESKTOP_2FA_VAULT", str(folder / "cli-only.d2fa"))
    calls = []

    def cancel(*args, **kwargs):
        calls.append(args)
        return "", ""

    monkeypatch.setattr(
        QFileDialog, "getSaveFileName" if create else "getOpenFileName", cancel
    )
    window.choose_file(create)
    expected = directory / "vault.d2fa" if create else directory
    assert calls[0][2] == str(expected)
    assert window._selected is None and window.session.vault is None
    assert {p.name: p.read_bytes() for p in directory.iterdir()} == original


@pytest.mark.parametrize("create", [False, True])
def test_unavailable_default_still_allows_explicit_file_selection(
    form, monkeypatch, create
):
    _, window, folder = form

    def unavailable_home():
        raise RuntimeError("Synthetic unavailable home")

    monkeypatch.setattr(Path, "home", unavailable_home)
    selected = folder / "custom.d2fa"
    calls = []

    def choose(*args, **kwargs):
        calls.append(args)
        return str(selected), ""

    monkeypatch.setattr(
        QFileDialog, "getSaveFileName" if create else "getOpenFileName", choose
    )
    window.choose_file(create)
    assert calls[0][2] == ("vault.d2fa" if create else "")
    assert window._selected == selected and window._create == create
    assert not selected.exists() and window.session.vault is None


@pytest.mark.parametrize("create", [False, True])
def test_suggesting_directory_never_inspects_or_creates_files(
    form, monkeypatch, create
):
    _, window, folder = form
    calls = []

    def forbidden(*args, **kwargs):
        raise AssertionError("A dialog suggestion must not perform filesystem I/O")

    def cancel(*args, **kwargs):
        calls.append(args)
        return "", ""

    with monkeypatch.context() as isolated:
        for operation in ("mkdir", "stat", "lstat"):
            isolated.setattr(Path, operation, forbidden)
        isolated.setattr(
            QFileDialog, "getSaveFileName" if create else "getOpenFileName", cancel
        )
        window.choose_file(create)
    directory = folder / ".desktop-2fa"
    assert calls[0][2] == str(directory / "vault.d2fa" if create else directory)
    assert not directory.exists() and window._selected is None
