"""Synthetic account rows; controlled clocks and stub clipboard only."""

import base64
import os
import threading
import time

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from desktop_2fa.app.account_codes import code_at, display_name
from desktop_2fa.app.accounts import AccountsPanel
from desktop_2fa.app.config import GuiPreferences
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.vault_session import VaultSession
from desktop_2fa.app.vault_window import VaultWindow
from desktop_2fa.vault import Vault
from desktop_2fa.vault.models import TotpEntry, VaultData

RFC_KEY = base64.b32encode(b"12345678901234567890").decode()


def test_copy_thread_start_failure_releases_code_and_allows_retry(
    panel, monkeypatch, capsys
):
    from desktop_2fa.app.accounts import _CopyWork

    _, widget, _, copied = panel
    widget.set_vault(vault(entry()))
    original_start = _CopyWork.start
    failed = []

    def fail_start(worker):
        failed.append(worker)
        raise RuntimeError("SYNTHETIC private clipboard diagnostic")

    monkeypatch.setattr(_CopyWork, "start", fail_start)
    widget.copy_row(0)
    assert not widget.busy and widget._copy_context is None
    assert failed[0]._code == ""
    assert widget._message == "Copy failed. Clipboard unavailable. Try again."
    assert not copied
    assert "SYNTHETIC private" not in str(capsys.readouterr())
    monkeypatch.setattr(_CopyWork, "start", original_start)
    widget.copy_row(0)
    wait_until(lambda: not widget.busy)
    assert len(copied) == 1


def entry(**kwargs):
    return TotpEntry(
        **{
            "issuer": "Synthetic service",
            "account_name": "demo@example.invalid",
            "secret": RFC_KEY,
            **kwargs,
        }
    )


def vault(*entries):
    return Vault(VaultData(entries=list(entries)))


def wait_until(predicate):
    deadline = time.monotonic() + 15
    while not predicate() and time.monotonic() < deadline:
        QTest.qWait(10)
    assert predicate(), "Synthetic clipboard worker timed out"


@pytest.fixture(scope="module")
def qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def panel(qt_app):
    app = qt_app
    clock, copied = [29], []
    widget = AccountsPanel(
        clock=lambda: clock[0], clipboard=lambda code: copied.append(code) or True
    )
    widget.show()
    yield app, widget, clock, copied
    widget.shutdown()
    wait_until(lambda: not widget.busy)
    widget.close()
    widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


@pytest.mark.parametrize(
    "algorithm,key,expected",
    [
        ("SHA1", b"12345678901234567890", "94287082"),
        ("SHA256", b"12345678901234567890123456789012", "46119246"),
        ("SHA512", b"12345678901234567890" * 3 + b"1234", "90693936"),
    ],
)
def test_rfc_6238_public_vectors(algorithm, key, expected):
    item = entry(secret=base64.b32encode(key).decode(), digits=8, algorithm=algorithm)
    assert code_at(item, 59) == (expected, 1)


@pytest.mark.parametrize("period", [30, 45, 60])
@pytest.mark.parametrize("digits", [6, 7, 8])
@pytest.mark.parametrize("algorithm", ["SHA1", "SHA256", "SHA512"])
def test_rows_and_copy_preserve_parameters_and_period_boundaries(
    panel, period, digits, algorithm
):
    _, widget, clock, copied = panel
    item = entry(period=period, digits=digits, algorithm=algorithm)
    before = item.model_dump()
    clock[0] = period - 1
    widget.set_vault(vault(item))
    assert widget.rows[0].code.text() == code_at(item, period - 1)[0]
    assert widget.rows[0].validity.text() == "Valid for 1 s"
    assert not copied
    clock[0] = period
    widget.refresh()
    assert widget.rows[0].validity.text() == f"Valid for {period} s"
    assert widget.rows[0].progress.value() == 1000
    assert widget.rows[0].code.text() == code_at(item, period)[0]
    # Copy re-reads time even if a refresh callback has not run yet.
    clock[0] = 2 * period
    widget.rows[0].copy.click()
    wait_until(lambda: not widget.busy)
    assert copied == [code_at(item, 2 * period)[0]]
    assert item.model_dump() == before


def test_duplicates_are_explicit_and_copy_uses_original_row(panel):
    _, widget, clock, copied = panel
    first, second = entry(), entry(secret="MZXQ====")
    widget.set_vault(
        vault(
            first, second, entry(issuer="Other", account_name="other@example.invalid")
        )
    )
    assert "Entry 1" in widget.rows[0].account.text()
    assert "Entry 2" in widget.rows[1].account.text()
    widget.search.setText("DEMO@EXAMPLE.INVALID")
    assert list(widget.rows) == [0, 1]
    widget.rows[1].copy.click()
    wait_until(lambda: not widget.busy)
    assert copied == [code_at(second, clock[0])[0]]


@pytest.mark.parametrize("key", [Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space])
def test_focused_copy_button_supports_keyboard_activation(panel, key):
    app, widget, clock, copied = panel
    item = entry()
    widget.set_vault(vault(item))
    button = widget.rows[0].copy
    button.setFocus()
    app.processEvents()
    QTest.keyClick(button, key)
    wait_until(lambda: not widget.busy)
    assert copied == [code_at(item, clock[0])[0]]


def test_search_covers_all_entries_and_page_never_creates_thousands_of_widgets(panel):
    _, widget, _, copied = panel
    widget.set_vault(
        vault(
            *(entry(account_name=f"synthetic-{i}@example.invalid") for i in range(63))
        )
    )
    assert list(widget.rows) == list(range(50))
    assert widget.pager.isVisible()
    assert not widget.previous.isEnabled() and widget.next.isEnabled()
    assert widget.page_label.text() == "Page 1 of 2"
    generation = widget._generation
    QTest.keyClick(widget.next, Qt.Key.Key_Return)
    assert list(widget.rows) == list(range(50, 63))
    assert widget.previous.isEnabled() and not widget.next.isEnabled()
    assert widget.page_label.text() == "Page 2 of 2"
    widget.change_page(1)
    assert widget._page == 1
    widget.copy_row(0, generation=generation)
    assert not copied and not widget.busy
    widget.search.setText("synthetic-62@")
    assert list(widget.rows) == [62] and widget._page == 0
    assert not widget.pager.isVisible()
    widget.search.setText(RFC_KEY)
    assert not widget.rows  # Secrets are never search fields.


@pytest.mark.parametrize("count", [0, 1, 50, 51, 100, 101])
def test_paging_bounds_and_lock(panel, count):
    _, widget, _, copied = panel
    widget.set_vault(vault(*(entry() for _ in range(count))))
    assert widget.pager.isVisible() == (count > 50)
    widget.change_page(-1)
    assert widget._page == 0
    if count > 50:
        widget.next.click()
        widget.previous.click()
        assert widget._page == 0 and list(widget.rows) == list(range(50))
    widget.set_vault(None)
    assert not widget.pager.isVisible() and not widget.rows and not copied


def test_language_switch_preserves_page_and_translates_navigation(panel, tmp_path):
    app, widget, _, copied = panel
    service = Localization(app, GuiPreferences(tmp_path / "gui.ini"), lambda: ["en"])
    widget.set_vault(vault(*(entry() for _ in range(51))))
    widget.next.click()
    row = widget.rows[50]
    try:
        service.apply("pl", persist=False)
        widget.retranslate()
        assert widget.previous.text() == "Poprzednia"
        assert widget.next.text() == "Następna"
        assert widget.page_label.text() == "Strona 2 z 2"
        assert widget._page == 1 and widget.rows[50] is row and not copied
    finally:
        service.close()


@pytest.mark.parametrize("secret", ["", "ß======"])
def test_invalid_legacy_entry_is_not_rewritten_and_other_rows_still_work(panel, secret):
    _, widget, _, _ = panel
    invalid = entry(secret=secret)
    widget.set_vault(vault(invalid, entry()))
    assert widget.rows[0].code.text() == "—"
    assert not widget.rows[0].copy.isEnabled()
    assert widget.rows[1].copy.isEnabled()
    assert invalid.secret == secret


@pytest.mark.parametrize("raises", [False, True])
def test_clipboard_failure_is_fixed_and_code_reference_is_released(
    panel, raises, capsys
):
    _, widget, _, _ = panel

    def fail(code):
        if raises:
            raise RuntimeError("SYNTHETIC private platform diagnostic")
        return False

    widget.clipboard = fail
    widget.set_vault(vault(entry()))
    widget.copy_row(0)
    worker = widget._copy
    wait_until(lambda: not widget.busy)
    assert widget.notice.text() == "Copy failed. Clipboard unavailable. Try again."
    assert worker._code == ""
    output = capsys.readouterr()
    assert not output.out and not output.err


@pytest.mark.parametrize(
    "change", ["lock", "filter", "rollover", "clock_backwards", "new_vault"]
)
def test_pending_copy_cannot_restore_stale_ui(panel, change):
    _, widget, clock, copied = panel
    entered, release = threading.Event(), threading.Event()

    def blocked_copy(code):
        entered.set()
        assert release.wait(10)
        copied.append(code)
        return True

    widget.clipboard = blocked_copy
    widget.set_vault(vault(entry()))
    old_row = widget.rows[0]
    try:
        widget.copy_row(0)
        wait_until(entered.is_set)
        if change == "lock":
            widget.set_vault(None)
            assert old_row.code.text() == old_row.issuer.text() == ""
            assert not widget.rows and not widget.search.text()
        elif change == "filter":
            widget.search.setText("no such account")
        elif change == "rollover":
            clock[0] = 30
        elif change == "clock_backwards":
            clock[0] = -1
        else:
            widget.set_vault(vault(entry(secret="MY======")))
        release.set()
        wait_until(lambda: not widget.busy)
        if change in ("rollover", "clock_backwards"):
            assert widget.notice.text() == "Code changed while copying. Copy again."
        else:
            assert widget.notice.text() == ""
    finally:
        release.set()


def test_queued_row_callback_cannot_copy_from_a_different_session(panel):
    _, widget, _, copied = panel
    widget.set_vault(vault(entry()))
    generation = widget._generation
    widget.set_vault(None)
    widget.set_vault(vault(entry(secret="MY======")))
    widget.copy_row(0, generation=generation)
    assert not widget.busy and not copied


def test_labels_are_plain_bounded_and_control_characters_visible(panel):
    _, widget, _, _ = panel
    widget.set_vault(
        vault(entry(issuer="<b>Synthetic</b>\u202e", account_name="a" * 1000))
    )
    assert widget.rows[0].issuer.textFormat() == Qt.TextFormat.PlainText
    assert widget.rows[0].issuer.text() == "<b>Synthetic</b>\\u202e"
    assert len(widget.rows[0].account.text()) == 161
    assert display_name("日本語\\test\n") == "日本語\\\\test\\u000a"


def test_language_change_preserves_search_and_row_identity(panel, tmp_path):
    app, widget, _, copied = panel
    service = Localization(app, GuiPreferences(tmp_path / "gui.ini"), lambda: ["en"])
    widget.set_vault(vault(entry()))
    widget.search.setText("demo")
    row = widget.rows[0]
    try:
        service.apply("ja", persist=False)
        widget.retranslate()
        assert widget.search.text() == "demo" and widget.rows[0] is row
        assert not copied
    finally:
        service.close()


def test_window_waits_for_clipboard_and_clears_codes_on_close(panel, tmp_path):
    app, _, _, _ = panel
    service = Localization(app, GuiPreferences(tmp_path / "gui.ini"), lambda: ["en"])
    session = VaultSession()
    window = VaultWindow(service, session)
    entered, release = threading.Event(), threading.Event()

    def blocked_copy(code):
        entered.set()
        assert release.wait(10)
        return True

    window.accounts.clipboard = blocked_copy
    window.accounts.clock = lambda: 29
    session.vault = vault(entry())
    window.show()
    session.changed.emit()
    try:
        window.accounts.copy_row(0)
        wait_until(entered.is_set)
        assert not window.close()
        assert window.isVisible() and session.vault is None
        assert not window.accounts.rows
        release.set()
        wait_until(lambda: not window.accounts.busy)
        wait_until(lambda: not window.isVisible())
    finally:
        release.set()
        wait_until(lambda: not window.accounts.busy)
        window.close()
        service.close()
