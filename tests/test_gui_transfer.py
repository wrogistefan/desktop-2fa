"""Synthetic Qt transfer ownership tests; no personal vault or network."""

import os
import time
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import desktop_2fa.app.watch_transfer as ui
from desktop_2fa.app.config import GuiPreferences
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.vault_window import VaultWindow
from desktop_2fa.transfer.discovery import Interface
from desktop_2fa.transfer.lifecycle import Status
from desktop_2fa.transfer.protocol.codec import ErrorCode
from desktop_2fa.transfer.session import Outcome, Partition, Phase
from desktop_2fa.transfer.watch_client import Snapshot
from desktop_2fa.vault import Vault
from desktop_2fa.vault.models import TotpEntry, VaultData


def until(predicate):
    deadline = time.monotonic() + 10
    while not predicate() and time.monotonic() < deadline:
        QTest.qWait(10)
    assert predicate(), "Synthetic transfer operation timed out"


class Interfaces(QThread):
    found = Signal(object)
    failed = Signal()

    def run(self):
        self.found.emit((Interface("Synthetic LAN", "192.0.2.10"),))


@pytest.fixture
def window(tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    localization = Localization(
        app, GuiPreferences(tmp_path / "gui.ini"), lambda: ["en"]
    )
    localization.restore()
    monkeypatch.setattr(ui, "InterfaceWorker", Interfaces)
    view = VaultWindow(localization)
    view.session.vault = Vault(
        VaultData(
            entries=[
                TotpEntry(
                    issuer="Synthetic", account_name="synthetic-test", secret="AA"
                )
            ]
        )
    )
    view.session_changed()
    view.show()
    yield view
    view.close()
    until(
        lambda: view.watch_transfer.worker is None
        and view.watch_transfer.enumerator is None
    )
    app.processEvents()
    localization.close()


def prepare(window):
    window.show_transfer()
    panel = window.watch_transfer
    until(lambda: panel.enumerator is None)
    panel.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
    panel.interface.setCurrentIndex(1)
    panel.preview()
    return panel


def test_preview_selection_and_lock_clear_copied_data(window):
    before = window.session.vault.data.model_dump()
    panel = prepare(window)
    assert panel.start_button.isEnabled()
    assert "synthetic-test" in panel.preview_label.text()
    assert window.session.vault.data.model_dump() == before
    window.lock_session()
    assert not panel.active and panel.source.count == 0
    assert panel.preview_label.text() == "" and panel.table.rowCount() == 0


def test_temporary_without_vault_expires_on_idle(window, monkeypatch):
    window.lock_session()
    window.show_temporary_transfer()
    panel = window.watch_transfer
    until(lambda: panel.enumerator is None)
    panel.name.setText("synthetic-temp")
    panel.issuer.setText("Synthetic")
    panel.secret.setText("AA")
    panel.add_temporary()
    assert panel.source.count == 1 and panel.secret.text() == ""
    # Control both timestamps: (real_uptime + 300) - real_uptime can round
    # below 300 at a float exponent boundary. Do not patch shared time globally.
    clock = SimpleNamespace(now=1299.5)
    monkeypatch.setattr(
        "desktop_2fa.app.vault_window.time",
        SimpleNamespace(monotonic=lambda: clock.now),
    )
    window._last_input = 1000.0
    window.check_idle()
    assert panel.active and panel.source.count == 1
    clock.now = 1300.0
    window.check_idle()
    assert not panel.active and panel.source.count == 0
    assert window.session.vault is None


def test_missing_native_does_not_break_normal_vault(window, monkeypatch):
    import desktop_2fa.app.transfer_worker as worker_module

    def unavailable():
        raise ValueError("SYNTHETIC private provider details")

    def factory(address, offer, *, advertise):
        return worker_module.TransferWorker(
            address, offer, advertise=advertise, loader=unavailable
        )

    monkeypatch.setattr(ui, "TransferWorker", factory)
    panel = prepare(window)
    panel.start_transfer()
    until(lambda: panel.worker is None)
    assert "private Watch transfer component" in panel.error.text()
    assert window.session.vault is not None and not window.session.busy
    assert panel.code.text() == "" and not panel.code.isEnabled()


def test_outcome_and_fixed_error_are_separate(window):
    panel = prepare(window)
    panel.worker = object()
    try:
        snapshot = Snapshot(
            "1" * 32,
            1,
            Phase.ENDED,
            Outcome.UNKNOWN,
            None,
            None,
            None,
            ErrorCode.UNSUPPORTED_VERSION,
        )
        panel.changed(Status(snapshot, None, False, None))
        assert "may have been added" in panel.state.text()
        assert "incompatible" in panel.error.text()
        saved = Snapshot(
            "1" * 32,
            2,
            Phase.CONFIRMED,
            Outcome.SAVED,
            None,
            Partition(("2" * 32,), ()),
            None,
        )
        panel.changed(Status(saved, None, False, None))
        assert "Confirmed saved" in panel.state.text()
        panel.changed(Status(snapshot, None, False, None))
        assert "Confirmed saved" in panel.state.text()
    finally:
        panel.worker = None


def test_stop_during_native_load_never_starts_listener(window, monkeypatch):
    import threading

    from desktop_2fa.app import transfer_worker

    entered, release = threading.Event(), threading.Event()
    workers = []

    def load():
        entered.set()
        assert release.wait(5)
        return object()

    def factory(address, offer, *, advertise):
        worker = transfer_worker.TransferWorker(
            address, offer, advertise=advertise, loader=load
        )
        workers.append(worker)
        return worker

    def forbidden(*args, **kwargs):
        pytest.fail("A stopped transfer must not create a listener")

    monkeypatch.setattr(ui, "TransferWorker", factory)
    monkeypatch.setattr(transfer_worker, "Transfer", forbidden)
    panel = prepare(window)
    panel.start_transfer()
    until(entered.is_set)
    try:
        window.lock_session()
        assert not panel.isVisible() and panel.source.count == 0
        assert panel.worker is not None  # The Qt owner must survive cleanup.
    finally:
        release.set()
    until(lambda: panel.worker is None)
    assert workers[0]._offer is None


def test_close_defers_window_destruction_until_transfer_joins(window, monkeypatch):
    import threading

    from desktop_2fa.app import transfer_worker

    entered, release = threading.Event(), threading.Event()

    def load():
        entered.set()
        assert release.wait(5)
        return object()

    monkeypatch.setattr(
        ui,
        "TransferWorker",
        lambda address, offer, *, advertise: transfer_worker.TransferWorker(
            address, offer, advertise=advertise, loader=load
        ),
    )
    panel = prepare(window)
    panel.start_transfer()
    until(entered.is_set)
    try:
        assert not window.close()
        assert window.isVisible() and not panel.isVisible()
    finally:
        release.set()
    until(lambda: panel.worker is None and not window.isVisible())


def test_temporary_duplicates_and_removal_are_local(window):
    window.lock_session()
    window.show_temporary_transfer()
    panel = window.watch_transfer
    until(lambda: panel.enumerator is None)
    for _ in range(2):
        panel.name.setText("synthetic-temp")
        panel.issuer.setText("Synthetic")
        panel.secret.setText("AA")
        panel.add_temporary()
    assert panel.source.count == 1 and "duplicate" in panel.error.text()
    panel.remove_temporary()
    assert panel.source.count == 0 and window.session.vault is None


def test_closing_live_transfer_never_infers_non_delivery(window):
    panel = prepare(window)
    observed = []
    panel.outcome_notice.connect(observed.append)

    class Pending:
        def stop(self):
            pass

    panel.worker = Pending()
    panel.status = None  # The worker may have progressed beyond queued GUI status.
    try:
        assert not panel.shutdown()
        assert "may have been added" in observed[-1]
        assert panel.source.count == 0
    finally:
        panel.worker = None
