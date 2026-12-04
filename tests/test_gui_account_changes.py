"""Selected-row edits/deletions use synthetic vaults and controlled failures."""

import threading

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit

from desktop_2fa.app.account_changes import change_selected
from desktop_2fa.app.vault_session import VaultFailure, _VaultWork
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import EntryAlreadyExists, VaultDurabilityError
from tests.test_gui_add_account import PASSWORD, wait_until
from tests.test_gui_add_account import form as form


def start(window, *, delete=False, index=0, password=PASSWORD):
    window.show_change_form(index, delete=delete)
    panel = window.delete_form if delete else window.edit_form
    if not delete:
        panel.issuer.setText("Changed service")
        panel.name.setText("changed-account")
    panel.password.setText(password)
    return panel


def test_label_edit_preserves_exact_legacy_key_and_parameters():
    vault = Vault()
    vault.add_entry(
        "name", "issuer", "JBSWY3DPEHPK3PXP", algorithm="SHA512", digits=8, period=45
    )
    for key in ("", "jbswy3dpehpk3pxp", "ßß"):
        vault.entries[0].secret = key
        before = vault.entries[0].model_dump()
        change_selected(vault, 0, (" Service ", " account "))
        after = vault.entries[0].model_dump()
        assert after == {**before, "issuer": "Service", "account_name": "account"}


@pytest.mark.parametrize("index", [-1, 1, True, None])
def test_invalid_selected_index_does_not_mutate(index):
    vault = Vault()
    vault.add_entry("name", "issuer", "JBSWY3DPEHPK3PXP")
    before = vault.data.model_dump()
    with pytest.raises(ValueError):
        change_selected(vault, index, None)
    assert vault.data.model_dump() == before


def test_collision_and_blank_labels_do_not_mutate():
    vault = Vault()
    for name in ("first", "second"):
        vault.add_entry(name, "Same", "JBSWY3DPEHPK3PXP")
    before = vault.data.model_dump()
    for labels, error in [
        (("Service", "second"), EntryAlreadyExists),
        ((" ", "third"), ValueError),
        (("Service", ""), ValueError),
    ]:
        with pytest.raises(error):
            change_selected(vault, 0, labels)
        assert vault.data.model_dump() == before


@pytest.mark.parametrize("delete", [False, True])
@pytest.mark.parametrize("form", [2], indirect=True)
def test_success_changes_exact_selected_row_after_authenticated_save(form, delete):
    window, path, _, _ = form
    snapshot = window.session.vault
    before = [entry.model_dump() for entry in snapshot.entries]
    panel = start(window, delete=delete, index=1)
    assert panel.password.echoMode() == QLineEdit.EchoMode.Password
    panel.save.click()
    assert not panel.password.text() and window.session.vault is snapshot
    assert not panel.save.isEnabled() and not panel.cancel.isEnabled()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is None
    loaded = Vault.load(path, PASSWORD)
    expected = (
        before[:1]
        if delete
        else [
            before[0],
            {
                **before[1],
                "issuer": "Changed service",
                "account_name": "changed-account",
            },
        ]
    )
    assert [entry.model_dump() for entry in loaded.entries] == expected
    assert [entry.model_dump() for entry in snapshot.entries] == before
    assert window._change_vault is None and window._change_index is None
    assert window._form_pages.currentIndex() == 2
    focused_index = min(1, len(loaded.entries) - 1)
    assert window.focusWidget() is window.accounts.rows[focused_index].edit


@pytest.mark.parametrize("delete", [False, True])
def test_wrong_password_keeps_snapshot_and_file(form, delete):
    window, path, _, _ = form
    snapshot, before = window.session.vault, path.read_bytes()
    panel = start(window, delete=delete, password="SYNTHETIC wrong password")
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.AUTHENTICATION
    assert window.session.vault is snapshot and path.read_bytes() == before
    assert (
        not panel.password.text() and panel.error.text() == "Incorrect vault password."
    )
    assert panel.save.isEnabled()


@pytest.mark.parametrize("delete", [False, True])
def test_cancel_and_empty_password_make_no_write(form, delete):
    window, path, _, _ = form
    before = path.read_bytes()
    panel = start(window, delete=delete, password="")
    panel.save.click()
    assert not window.session.busy and path.read_bytes() == before
    assert panel.error.text() == "Enter a non-empty password."
    panel.password.setText(PASSWORD)
    panel.cancel.click()
    assert not panel.password.text() and window._change_index is None
    assert path.read_bytes() == before


@pytest.mark.parametrize("form", [2], indirect=True)
def test_duplicate_name_refusal_and_legacy_duplicate_selection(form):
    window, path, _, _ = form
    panel = start(window, index=1)
    panel.name.setText("existing-0")
    before = path.read_bytes()
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.DUPLICATE_ENTRY
    assert path.read_bytes() == before
    # An unchanged historical duplicate is still an exact row, not a name lookup.
    vault = window.session.vault
    vault.entries[1].account_name = vault.entries[0].account_name
    vault.save(path, PASSWORD)
    window.accounts.set_vault(None)
    window.accounts.set_vault(vault)
    panel = start(window, index=1)
    panel.name.setText("existing-0")
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is None
    loaded = Vault.load(path, PASSWORD)
    assert loaded.entries[0].issuer == "Synthetic service"
    assert loaded.entries[1].issuer == "Changed service"


@pytest.mark.parametrize("delete", [False, True])
def test_io_failure_preserves_state_and_allows_retry(form, monkeypatch, delete):
    window, path, _, _ = form
    original = Vault.save
    before, snapshot = path.read_bytes(), window.session.vault

    def fail(*args, **kwargs):
        raise OSError("SYNTHETIC private diagnostic")

    monkeypatch.setattr(Vault, "save", fail)
    panel = start(window, delete=delete)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.IO
    assert window.session.vault is snapshot and path.read_bytes() == before
    assert "private diagnostic" not in panel.error.text()
    monkeypatch.setattr(Vault, "save", original)
    panel.password.setText(PASSWORD)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is None


@pytest.mark.parametrize("delete", [False, True])
def test_external_revision_refused_before_mutation(form, delete):
    window, path, _, _ = form
    panel = start(window, delete=delete)
    external = Vault.load(path, PASSWORD)
    external.entries[0].issuer = "External service"
    external.save(path, PASSWORD)
    before = path.read_bytes()
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.CONFLICT
    assert window.session.vault is None and window._change_vault is None
    assert path.read_bytes() == before and not panel.password.text()


@pytest.mark.parametrize("delete", [False, True])
def test_uncertain_publication_requires_reload(form, monkeypatch, delete):
    window, path, _, _ = form
    original = Vault.save

    def uncertain(candidate, target, password, **kwargs):
        original(candidate, target, password, **kwargs)
        raise VaultDurabilityError("SYNTHETIC uncertain save")

    monkeypatch.setattr(Vault, "save", uncertain)
    panel = start(window, delete=delete)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.UNCERTAIN_WRITE
    assert window.session.vault is None and window._change_vault is None
    loaded = Vault.load(path, PASSWORD)
    assert len(loaded.entries) == (0 if delete else 1)


@pytest.mark.parametrize("action", ["lock", "close"])
@pytest.mark.parametrize("delete", [False, True])
def test_late_write_result_is_not_displayed(form, monkeypatch, action, delete):
    window, path, _, _ = form
    entered, release = threading.Event(), threading.Event()
    original = Vault.load.__func__

    def blocked(cls, *args, **kwargs):
        entered.set()
        assert release.wait(10)
        return original(cls, *args, **kwargs)

    monkeypatch.setattr(Vault, "load", classmethod(blocked))
    panel = start(window, delete=delete)
    panel.save.click()
    wait_until(entered.is_set)
    try:
        window.lock_session() if action == "lock" else window.close()
        assert window.session.vault is None and window._change_vault is None
        assert not panel.password.text() and not panel.issuer.text()
    finally:
        release.set()
    wait_until(lambda: not window.session.busy)
    assert window.session.vault is None
    assert len(original(Vault, path, PASSWORD).entries) == (0 if delete else 1)


def test_delete_requires_button_not_password_enter(form):
    window, path, _, _ = form
    panel = start(window, delete=True)
    before = path.read_bytes()
    QTest.keyClick(panel.password, Qt.Key.Key_Return)
    assert not window.session.busy and path.read_bytes() == before
    panel.save.setFocus()
    QTest.keyClick(panel.save, Qt.Key.Key_Return)
    wait_until(lambda: not window.session.busy)
    assert not window.session.vault.entries
    assert not window.accounts.rows


@pytest.mark.parametrize("form", [51], indirect=True)
def test_paging_and_stale_row_callbacks(form):
    window, _, _, _ = form
    panel = window.accounts
    generation = panel._generation
    panel.change_page(1)
    panel.request_change(0, generation, True)
    assert window._change_index is None
    panel.rows[50].edit.click()
    change = window.edit_form
    change.name.setText("last-account")
    change.password.setText(PASSWORD)
    change.save.click()
    wait_until(lambda: not window.session.busy)
    assert 50 in panel.rows and panel._page == 1
    panel.rows[50].delete.click()
    window.delete_form.password.setText(PASSWORD)
    window.delete_form.save.click()
    wait_until(lambda: not window.session.busy)
    assert panel._page == 0 and len(panel.rows) == 50


def test_live_translation_keeps_form_and_cancel_clears_state(form):
    window, path, localization, _ = form
    before = path.read_bytes()
    panel = start(window)
    localization.apply("pl")
    assert (
        panel.issuer.text() == "Changed service" and panel.password.text() == PASSWORD
    )
    panel.cancel.click()
    assert window._change_vault is None and path.read_bytes() == before
    assert not panel.password.text()


def test_failed_worker_start_keeps_snapshot_and_releases_password(form, monkeypatch):
    window, path, _, _ = form
    before, snapshot = path.read_bytes(), window.session.vault

    def fail(worker):
        raise RuntimeError("SYNTHETIC start failure")

    monkeypatch.setattr(_VaultWork, "start", fail)
    panel = start(window)
    panel.save.click()
    assert window.session.failure is VaultFailure.UNEXPECTED
    assert window.session.vault is snapshot and path.read_bytes() == before
    assert not panel.password.text() and not window.session.busy


def test_session_delete_requires_explicit_confirmation(form):
    window, path, _, _ = form
    before = path.read_bytes()
    with pytest.raises(ValueError, match="Confirm account deletion"):
        window.session.delete_account(0, PASSWORD)
    assert not window.session.busy and path.read_bytes() == before


@pytest.mark.parametrize("delete", [False, True])
def test_change_between_authentication_and_publication_is_refused(
    form, monkeypatch, delete
):
    window, path, _, _ = form
    external = Vault.load(path, PASSWORD)
    external.entries[0].issuer = "External winner"
    original = Vault.save
    expected = []

    def race(candidate, target, password, **kwargs):
        original(external, target, password)
        expected.append(target.read_bytes())
        return original(candidate, target, password, **kwargs)

    monkeypatch.setattr(Vault, "save", race)
    start(window, delete=delete).save.click()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is VaultFailure.CONFLICT
    assert window.session.vault is None and path.read_bytes() == expected[0]


def test_long_legacy_labels_are_not_silently_truncated(form):
    window, _, _, _ = form
    label = "Synthetic " * 4000
    window.edit_form.populate(label, label, 0)
    assert window.edit_form.issuer.text() == label
    assert window.edit_form.name.text() == label
    window.reset_change()
    assert not window.edit_form.name.text()
