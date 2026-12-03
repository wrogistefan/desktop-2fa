"""Manual additions use temporary synthetic vaults and public RFC key material."""

import os
import threading
import time

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from desktop_2fa.app.add_account import prepare_manual_entry
from desktop_2fa.app.config import GuiPreferences
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.vault_session import VaultFailure, VaultSession, _VaultWork
from desktop_2fa.app.vault_window import VaultWindow
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import VaultDurabilityError

PASSWORD = "SYNTHETIC strong passphrase for account tests 864219"
SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


def wait_until(predicate):
    deadline = time.monotonic() + 15
    while not predicate() and time.monotonic() < deadline:
        QTest.qWait(10)
    assert predicate(), "Synthetic operation timed out"


@pytest.fixture
def form(tmp_path, request):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    localization = Localization(
        app, GuiPreferences(tmp_path / "gui.ini"), lambda: ["en"]
    )
    localization.restore()
    path = tmp_path / "synthetic.bin"
    vault = Vault()
    for index in range(getattr(request, "param", 1)):
        vault.add_entry(
            f"existing-{index}",
            "Synthetic service",
            SECRET,
            algorithm="SHA256",
            digits=7,
            period=45,
        )
    vault.save(path, PASSWORD)
    session = VaultSession()
    session.vault, session.path = Vault.load(path, PASSWORD), path
    window = VaultWindow(localization, session)
    window.show()
    app.processEvents()
    yield window, path, localization, app
    window.close()
    wait_until(lambda: not session.busy)
    app.processEvents()
    localization.close()


def fill(window, *, name="new-account", password=PASSWORD):
    window.show_add_form()
    window.add_form.issuer.setText("Synthetic new service")
    window.add_form.name.setText(name)
    window.add_form.secret.setText(SECRET.lower())
    window.add_form.password.setText(password)


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"issuer": " "}, "Enter a service and account name."),
        ({"name": ""}, "Enter a service and account name."),
        ({"secret": "SYNTHETIC invalid key!"}, "Enter a valid Base32 TOTP key."),
        ({"secret": ""}, "Enter a valid Base32 TOTP key."),
        ({"secret": "ßß"}, "Enter a valid Base32 TOTP key."),
        ({"algorithm": "MD5"}, "Choose supported TOTP parameters."),
        ({"digits": 5}, "Choose supported TOTP parameters."),
        ({"period": "0"}, "Enter a positive period in seconds."),
        ({"period": "-1"}, "Enter a positive period in seconds."),
        ({"period": "1.5"}, "Enter a positive period in seconds."),
        ({"period": "３０"}, "Enter a positive period in seconds."),
        ({"period": "9" * 5000}, "Enter a positive period in seconds."),
    ],
)
def test_invalid_manual_input_has_fixed_errors(changes, message):
    values = dict(
        issuer="Synthetic",
        name="test",
        secret=SECRET,
        algorithm="SHA1",
        digits=6,
        period="30",
    )
    values.update(changes)
    with pytest.raises(ValueError) as error:
        prepare_manual_entry(**values)
    assert str(error.value) == message


def test_valid_input_normalizes_key_and_preserves_parameters():
    value = prepare_manual_entry(
        " Synthetic ", " account ", SECRET.lower(), "SHA512", 8, "45"
    )
    assert value == dict(
        issuer="Synthetic",
        label="account",
        secret=SECRET,
        algorithm="SHA512",
        digits=8,
        period=45,
    )


def test_real_add_authenticates_and_refreshes_only_after_success(form):
    window, path, _, _ = form
    snapshot = window.session.vault
    fill(window)
    assert window.add_form.secret.echoMode() == QLineEdit.EchoMode.Password
    assert window.add_form.password.echoMode() == QLineEdit.EchoMode.Password
    QTest.keyClick(window.add_form.password, Qt.Key.Key_Return)
    assert window.session.busy and window.session.vault is snapshot
    assert len(snapshot.entries) == 1
    assert not window.add_form.secret.text() and not window.add_form.password.text()
    assert not window.add_form.cancel.isEnabled()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is None
    assert window._form_pages.currentIndex() == 2
    assert len(snapshot.entries) == 1
    saved = Vault.load(path, PASSWORD)
    assert len(saved.entries) == 2
    assert (
        saved.entries[0].algorithm,
        saved.entries[0].digits,
        saved.entries[0].period,
    ) == ("SHA256", 7, 45)
    assert (
        saved.entries[1].algorithm,
        saved.entries[1].digits,
        saved.entries[1].period,
    ) == ("SHA1", 6, 30)
    assert window.accounts.notice.text() == "Account added."
    assert 1 in window.accounts.rows


def test_advanced_parameters_survive_real_save(form):
    window, path, _, _ = form
    fill(window)
    window.add_form.advanced.click()
    assert window.add_form.options.isVisible()
    window.add_form.algorithm.setCurrentIndex(2)
    window.add_form.digits.setCurrentIndex(1)
    window.add_form.period.setText("47")
    window.add_form.save.click()
    wait_until(lambda: not window.session.busy)
    entry = Vault.load(path, PASSWORD).entries[-1]
    assert (entry.algorithm, entry.digits, entry.period) == ("SHA512", 7, 47)


@pytest.mark.parametrize(
    "name,password,failure",
    [
        ("new-account", "SYNTHETIC wrong password", VaultFailure.AUTHENTICATION),
        ("existing-0", PASSWORD, VaultFailure.DUPLICATE_ENTRY),
    ],
)
def test_refused_add_preserves_bytes_and_displayed_snapshot(
    form, name, password, failure, capsys
):
    window, path, _, _ = form
    before, snapshot = path.read_bytes(), window.session.vault
    fill(window, name=name, password=password)
    window.add_form.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is failure
    assert path.read_bytes() == before and window.session.vault is snapshot
    assert len(snapshot.entries) == 1 and window._form_pages.currentIndex() == 3
    assert window.add_form.error.text()
    assert not window.add_form.secret.text() and not window.add_form.password.text()
    output = capsys.readouterr()
    assert SECRET not in output.out + output.err + window.add_form.error.text()
    assert password not in output.out + output.err + window.add_form.error.text()


def test_io_failure_then_retry_does_not_duplicate_or_mutate_snapshot(form, monkeypatch):
    window, path, _, _ = form
    before, snapshot = path.read_bytes(), window.session.vault
    original = Vault.save

    def fail(*args, **kwargs):
        raise OSError("SYNTHETIC private exception detail")

    monkeypatch.setattr(Vault, "save", fail)
    fill(window)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.IO
    assert path.read_bytes() == before and len(snapshot.entries) == 1
    assert window.session.vault is snapshot
    assert "private" not in window.add_form.error.text()
    monkeypatch.setattr(Vault, "save", original)
    window.add_form.secret.setText(SECRET)
    window.add_form.password.setText(PASSWORD)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert (
        window.session.failure is None and len(Vault.load(path, PASSWORD).entries) == 2
    )


def test_external_revision_is_refused_and_requires_unlock(form):
    window, path, _, _ = form
    external = Vault.load(path, PASSWORD)
    external.add_entry("external", "Synthetic external", SECRET)
    external.save(path, PASSWORD)
    before = path.read_bytes()
    fill(window)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.CONFLICT
    assert window.session.vault is None and not window.accounts.rows
    assert path.read_bytes() == before
    assert window._form_pages.currentIndex() == 0


def test_revision_change_between_authentication_and_save_is_refused(form, monkeypatch):
    window, path, _, _ = form
    original = Vault.save
    external = Vault.load(path, PASSWORD)
    published = []

    def race(candidate, target, password, **kwargs):
        external.add_entry("external", "Synthetic external", SECRET)
        original(external, path, PASSWORD)
        published.append(path.read_bytes())
        return original(candidate, target, password, **kwargs)

    monkeypatch.setattr(Vault, "save", race)
    fill(window)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.CONFLICT
    assert path.read_bytes() == published[0]
    assert [entry.account_name for entry in Vault.load(path, PASSWORD).entries] == [
        "existing-0",
        "external",
    ]


def test_post_publication_uncertainty_requires_reload(form, monkeypatch):
    window, path, _, _ = form
    original = Vault.save

    def uncertain(candidate, target, password, **kwargs):
        original(candidate, target, password, **kwargs)
        raise VaultDurabilityError("SYNTHETIC uncertain publication")

    monkeypatch.setattr(Vault, "save", uncertain)
    fill(window)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.UNCERTAIN_WRITE
    assert window.session.vault is None
    assert len(Vault.load(path, PASSWORD).entries) == 2
    assert "may have been saved" in window.error.text()


@pytest.mark.parametrize("action", ["lock", "close"])
def test_lock_or_close_rejects_late_result_without_destroying_worker(
    form, monkeypatch, action
):
    window, path, _, app = form
    entered, release = threading.Event(), threading.Event()
    original = Vault.save

    def delayed(candidate, target, password, **kwargs):
        entered.set()
        assert release.wait(10)
        return original(candidate, target, password, **kwargs)

    monkeypatch.setattr(Vault, "save", delayed)
    fill(window)
    window.submit_account()
    try:
        wait_until(entered.is_set)
        if action == "lock":
            window.lock_session()
        else:
            window.close()
            assert window.isVisible()
        app.processEvents()
        assert window.session.vault is None
        assert not window.add_form.password.text() and not window.add_form.secret.text()
    finally:
        release.set()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is None and not window.accounts.rows
    assert len(Vault.load(path, PASSWORD).entries) == 2
    if action == "close":
        assert not window.isVisible()


def test_cancel_and_invalid_fields_never_write(form):
    window, path, _, _ = form
    before = path.read_bytes()
    fill(window)
    window.add_form.name.clear()
    window.submit_account()
    assert not window.session.busy and path.read_bytes() == before
    assert window.add_form.secret.text() and not window.add_form.password.text()
    assert window.add_form.error.text() == "Enter a service and account name."
    window.add_form.cancel.click()
    assert not window.add_form.secret.text() and not window.add_form.name.text()
    assert window._form_pages.currentIndex() == 2 and path.read_bytes() == before


def test_live_language_change_preserves_fields_and_translates_errors(form):
    window, path, localization, app = form
    fill(window)
    window.add_form.error_source = "Incorrect vault password."
    localization.apply("pl")
    app.processEvents()
    assert window.add_form.save.text() == "Dodaj konto"
    assert window.add_form.name.text() == "new-account"
    assert window.add_form.secret.text() == SECRET.lower()
    assert window.add_form.password.text() == PASSWORD
    assert window.add_form.error.text() == "Niepoprawne hasło skarbca."
    window.navigate(2)
    assert not window.add_form.secret.text() and not window.add_form.password.text()


@pytest.mark.parametrize("form", [0, 50], indirect=True)
def test_added_account_is_revealed_on_its_page_after_global_search(form):
    window, path, _, _ = form
    previous_count = len(window.session.vault.entries)
    window.accounts.search.setText("does not match")
    fill(window)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is None
    assert window.accounts.search.text() == ""
    assert window.accounts._page == previous_count // 50
    assert previous_count in window.accounts.rows
    assert len(Vault.load(path, PASSWORD).entries) == previous_count + 1


def test_worker_start_failure_releases_credentials_and_allows_retry(form, monkeypatch):
    window, path, _, _ = form
    before, snapshot = path.read_bytes(), window.session.vault
    workers = []
    original = _VaultWork.start

    def failed(worker):
        workers.append(worker)
        raise RuntimeError("SYNTHETIC start failure")

    monkeypatch.setattr(_VaultWork, "start", failed)
    fill(window)
    window.submit_account()
    assert not window.session.busy and window.session.failure is VaultFailure.UNEXPECTED
    assert workers[0]._password == "" and workers[0]._entry is None
    assert window.session.vault is snapshot and path.read_bytes() == before
    monkeypatch.setattr(_VaultWork, "start", original)
    fill(window)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is None


def test_empty_password_is_refused_before_any_worker(form):
    window, path, _, _ = form
    before = path.read_bytes()
    fill(window, password="")
    window.submit_account()
    assert not window.session.busy and path.read_bytes() == before
    assert window.add_form.error.text() == "Enter a non-empty password."


def test_locked_session_cannot_add_or_create_an_empty_replacement(form):
    window, path, _, _ = form
    before = path.read_bytes()
    fill(window)
    prepared = window.add_form.prepared()
    window.lock_session()
    assert not window.add_button.isEnabled()
    window.submit_account()
    with pytest.raises(RuntimeError, match="Unlock the vault"):
        window.session.add_account(prepared, PASSWORD)
    assert not window.session.busy and window.session.vault is None
    assert path.read_bytes() == before


def test_damaged_file_is_not_overwritten_with_old_snapshot(form):
    window, path, _, _ = form
    damaged = b"SYNTHETIC damaged data, never a real vault"
    path.write_bytes(damaged)
    fill(window)
    window.submit_account()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.FORMAT
    assert window.session.vault is None and path.read_bytes() == damaged
