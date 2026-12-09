"""Synthetic headless transfer screens; fake controller is not a crypto peer."""

import asyncio
import time
from types import SimpleNamespace

import pytest
from textual.widgets import Button, Checkbox, DataTable, Input, Label, Select

import desktop_2fa.ui_textual.transfer_screen as ui
from desktop_2fa.transfer.discovery import Interface
from desktop_2fa.transfer.lifecycle import Status
from desktop_2fa.transfer.pairing import CodePrompt
from desktop_2fa.transfer.session import Action, Outcome, Partition, Phase
from desktop_2fa.transfer.transport import Endpoint
from desktop_2fa.transfer.watch_client import Snapshot
from desktop_2fa.ui_textual.app import D2FAApp
from desktop_2fa.vault import Vault
from desktop_2fa.vault.models import TotpEntry, VaultData

SECRET = "JBSWY3DPEHPK3PXP"


class FakeTransfer:
    instances = None

    def __init__(self, address, offer, *, library, request_code, changed, advertise):
        self.address, self.offer = address, offer
        self.request_code, self.changed = request_code, changed
        self.advertise = advertise
        self.session = SimpleNamespace(session_id="1" * 32, generation=1)
        self.posts = []
        self.stopped = self.joined = False
        self.stop_event = asyncio.Event()
        self.cleanup_release = asyncio.Event()
        self.cleanup_release.set()
        self.outcome = Outcome.NOT_SAVED
        self.receipt = None
        self.instances.append(self)

    def emit(self, phase, outcome=None, *, receipt=None, problem=None):
        self.outcome = outcome if outcome is not None else self.outcome
        self.receipt = receipt if receipt is not None else self.receipt
        self.snapshot = Snapshot(
            self.session.session_id,
            self.session.generation,
            phase,
            self.outcome,
            None,
            self.receipt,
            None,
        )
        self.status = Status(
            self.snapshot,
            Endpoint(self.address, 45678) if phase != Phase.ENDED else None,
            self.advertise and phase != Phase.ENDED,
            problem,
        )
        self.changed(self.status)

    async def run(self):
        self.emit(Phase.AUTHENTICATING)
        cancelled = False
        try:
            await self.stop_event.wait()
        except asyncio.CancelledError:
            cancelled = True
        cleanup = asyncio.create_task(self.cleanup_release.wait())
        while not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                cancelled = True
        self.joined = True
        if cancelled:
            raise asyncio.CancelledError
        return self.status

    def stop(self, *, locked=False):
        self.stopped = True
        self.emit(Phase.ENDED)
        self.stop_event.set()

    def post(self, event):
        if (
            event.session_id != self.session.session_id
            or event.generation != self.session.generation
        ):
            return False
        self.posts.append(event)
        return True


def make_app(monkeypatch, *, vault=True):
    instances = []
    monkeypatch.setattr(FakeTransfer, "instances", instances)
    monkeypatch.setattr(ui, "Transfer", FakeTransfer)

    async def candidates():
        return (
            Interface("Synthetic LAN\u2066", "192.0.2.10"),
            Interface("Synthetic second", "198.51.100.10"),
        )

    async def library():
        return object()

    monkeypatch.setattr(ui, "interfaces", candidates)
    monkeypatch.setattr(ui, "load_installed_async", library)

    def no_save(*args, **kwargs):
        pytest.fail("Transfer must never write a vault")

    monkeypatch.setattr(Vault, "save", no_save)
    app = D2FAApp("synthetic-not-opened")
    if vault:
        app.vault = Vault(
            VaultData(
                entries=[
                    TotpEntry(account_name="first", issuer="Synthetic", secret=SECRET),
                    TotpEntry(
                        account_name="second\u2066[bold]",
                        issuer="Synthetic",
                        secret="MZXQ",
                        algorithm="SHA512",
                        digits=8,
                        period=60,
                    ),
                    TotpEntry(
                        account_name="legacy",
                        issuer="Synthetic",
                        secret="MY======",
                        digits=7,
                    ),
                ]
            )
        )
    return app, instances


async def until(predicate):
    async with asyncio.timeout(5):
        while not predicate():
            await asyncio.sleep(0.01)


async def open_screen(app, pilot):
    await app.action_transfer()
    await until(
        lambda: isinstance(app.screen, ui.TransferScreen) and app.screen.is_mounted
    )
    await pilot.pause()
    return app.screen


async def begin(screen, instances):
    screen.source.select(0, True)
    screen.refresh_source()
    screen.query_one("#transfer-interface", Select).value = "192.0.2.10"
    await asyncio.sleep(0.05)  # Drain Select.Changed before explicit preview.
    screen.preview()
    screen.query_one("#transfer-start", Button).press()
    await until(lambda: bool(instances) and hasattr(instances[-1], "status"))
    return instances[-1]


def test_vault_selection_preview_is_literal_and_preserves_original_rows(monkeypatch):
    app, instances = make_app(monkeypatch)
    original_vault = app.vault
    before = [entry.model_dump() for entry in original_vault.entries]

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            assert not isinstance(
                screen.query_one("#transfer-interface", Select).value, str
            )
            assert screen.query_one("#transfer-code", Input).password
            assert screen.query_one("#transfer-code", Input).disabled
            table = screen.query_one("#transfer-rows", DataTable)
            assert table.row_count == 3
            table.move_cursor(row=1)
            table.action_select_cursor()
            # RowSelected bubbles through several message pumps. CPU-idle from
            # pilot.pause() need not mean the screen handled that message yet.
            await until(lambda: screen.source.selected == {1} and table.cursor_row == 1)
            assert screen.source.selected == {1} and table.cursor_row == 1
            table.action_select_cursor()
            await until(lambda: not screen.source.selected and table.cursor_row == 1)
            assert not screen.source.selected and table.cursor_row == 1
            screen.query_one("#transfer-search", Input).value = "second"
            await until(lambda: table.row_count == 1)
            table = screen.query_one("#transfer-rows", DataTable)
            assert table.row_count == 1
            table.action_select_cursor()
            await until(lambda: screen.source.selected == {1})
            assert screen.source.selected == {1}
            screen.query_one("#transfer-interface", Select).value = "198.51.100.10"
            await pilot.pause()
            screen.preview()
            rendered = str(screen.query_one("#transfer-preview", Label).render())
            assert "\\u2066[bold]" in rendered and "\u2066" not in rendered
            assert SECRET not in rendered
            screen.query_one("#transfer-start", Button).press()
            await until(lambda: bool(instances) and hasattr(instances[0], "status"))
            transfer = instances[0]
            assert transfer.address == "198.51.100.10" and transfer.advertise
            assert len(transfer.offer.accounts) == 1
            account = transfer.offer.accounts[0]
            assert account.account == "second\u2066[bold]"
            assert (account.algorithm, account.digits, account.period) == (
                "SHA512",
                8,
                60,
            )
            assert not app.busy
            await app.action_lock()
            await until(lambda: transfer.joined)
            assert transfer.stopped and app.vault is None

    asyncio.run(run())
    assert not instances[0].offer.accounts[0].account == "first"
    assert [entry.model_dump() for entry in original_vault.entries] == before


def test_temporary_uri_no_vault_root_idle_boundary_clears_data(monkeypatch, tmp_path):
    app, instances = make_app(monkeypatch, vault=False)
    app.vault_path = str(tmp_path / "must-not-exist.bin")

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            assert screen.temporary
            uri = f"otpauth://totp/Synthetic:temporary?secret={SECRET}&issuer=Synthetic&algorithm=SHA256&digits=8&period=45"
            screen.query_one("#transfer-uri", Input).value = uri
            assert screen.query_one("#transfer-uri", Input).password
            screen.add_temporary()
            assert screen.query_one("#transfer-uri", Input).value == ""
            source = screen.source
            assert source.count == 1
            account = source.freeze().accounts[0]
            assert (account.algorithm, account.digits, account.period) == (
                "SHA256",
                8,
                45,
            )
            await screen.action_back()
            await pilot.pause()
            assert len(app.screen_stack) == 1 and app.vault is None
            assert not app.main_screen.query_one("#lock", Button).disabled
            app._last_activity = 1000
            await app._check_inactivity(1299.999)
            assert source.count == 1
            await app._check_inactivity(1300)
            assert source.count == 0 and app._temporary_transfer is None
            assert "Temporary transfer data cleared" in str(
                app.main_screen.query_one("#message", Label).render()
            )

    asyncio.run(run())
    assert not (tmp_path / "must-not-exist.bin").exists() and not instances


def test_masked_code_only_after_prompt_ascii_leading_zeros_and_late_prompt(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            transfer = await begin(screen, instances)
            assert screen.query_one("#transfer-code", Input).disabled
            prompt = CodePrompt(
                transfer.session.session_id,
                "2" * 32,
                asyncio.get_running_loop().time() + 180,
            )
            task = asyncio.create_task(transfer.request_code(prompt))
            await until(lambda: screen._prompt is not None)
            field = screen.query_one("#transfer-code", Input)
            assert field.password and not field.disabled
            field.value = "００１２３４５６"
            screen.submit_code()
            assert not task.done() and field.value == ""
            field.value = "0012 3456"
            screen.submit_code()
            code = await task
            assert code == bytearray(b"00123456") and field.value == ""
            code[:] = b"\0" * len(code)  # Synthetic native-consumption model.
            await app.action_lock()
            await until(lambda: transfer.joined)
            with pytest.raises(asyncio.CancelledError):
                await transfer.request_code(prompt)

    asyncio.run(run())


def test_review_unknown_retry_saved_and_network_does_not_renew_idle(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            transfer = await begin(screen, instances)
            original_offer = transfer.offer.payload
            app._last_activity = time.monotonic()
            idle_start = app._last_activity
            transfer.emit(Phase.REVIEW, Outcome.UNKNOWN)
            assert "not yet confirmed saved" in str(
                screen.query_one("#transfer-state", Label).render()
            )
            transfer.emit(Phase.RETRY, Outcome.UNKNOWN)
            assert not screen.query_one("#transfer-retry", Button).disabled
            screen.query_one("#transfer-retry", Button).press()
            await until(lambda: bool(transfer.posts))
            assert (
                transfer.posts[-1].action == Action.RETRY
                and transfer.offer.payload == original_offer
            )
            receipt = Partition((transfer.offer.accounts[0].item_id,), ())
            transfer.emit(Phase.CONFIRMED, Outcome.SAVED, receipt=receipt)
            assert "Confirmed saved: 1 added, 0 skipped" in str(
                screen.query_one("#transfer-state", Label).render()
            )
            screen.query_one("#transfer-status", Button).press()
            await until(lambda: transfer.posts[-1].action == Action.STATUS)
            assert app._last_activity == idle_start and not app.busy
            await app._check_inactivity(idle_start + 300)
            await until(lambda: transfer.joined)
            assert app.vault is None and transfer.stopped

    asyncio.run(run())


def test_missing_native_component_starts_no_controller_and_leaves_normal_ui_usable(
    monkeypatch,
):
    app, instances = make_app(monkeypatch)

    async def absent():
        raise RuntimeError("synthetic provider diagnostic")

    monkeypatch.setattr(ui, "load_installed_async", absent)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            screen.source.select(0, True)
            screen.query_one("#transfer-interface", Select).value = "192.0.2.10"
            await pilot.pause()
            screen.preview()
            screen.query_one("#transfer-start", Button).press()
            await until(
                lambda: "Transfer unavailable"
                in str(screen.query_one("#transfer-error", Label).render())
            )
            assert not instances and not app.busy and app.vault is not None
            assert "diagnostic" not in str(
                screen.query_one("#transfer-error", Label).render()
            )
            await screen.action_back()
            await pilot.pause()
            assert app.vault is not None

    asyncio.run(run())


def test_lock_closes_output_before_slow_cleanup_and_rejects_old_callbacks(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            transfer = await begin(screen, instances)
            transfer.cleanup_release.clear()
            try:
                old_status = transfer.status
                await asyncio.wait_for(app.action_lock(), 2)
                assert transfer.stopped and app.vault is None and not transfer.joined
                screen.changed(old_status, 0)  # No query/update on a removed screen.
                await app.action_transfer()
                assert len(app.screen_stack) == 1
                assert "cleanup is still running" in str(
                    app.main_screen.query_one("#message", Label).render()
                )
            finally:
                transfer.cleanup_release.set()
            await until(lambda: transfer.joined)
            await app.action_transfer()
            await pilot.pause()
            assert app.screen is not screen
            screen.changed(old_status, 0)
            assert app._transfer_screen is app.screen

    asyncio.run(run())


def test_external_app_shutdown_joins_transfer(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            await begin(screen, instances)
        assert instances[0].stopped and instances[0].joined

    asyncio.run(run())


def test_manual_mode_double_start_and_frozen_source(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            screen.query_one("#transfer-manual", Checkbox).value = True
            transfer = await begin(screen, instances)
            screen.query_one("#transfer-start", Button).press()
            await pilot.pause()
            assert len(instances) == 1 and not transfer.advertise
            assert screen.query_one("#transfer-temporary", Button).disabled
            assert screen.query_one("#transfer-search", Input).disabled
            frozen = transfer.offer.payload
            table = screen.query_one("#transfer-rows", DataTable)
            table.action_select_cursor()
            await pilot.pause()
            assert screen.source.selected == {0} and transfer.offer.payload == frozen

    asyncio.run(run())


def test_unknown_terminal_wording_and_cancel_is_only_a_request(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            transfer = await begin(screen, instances)
            transfer.emit(Phase.REVIEW, Outcome.UNKNOWN)
            screen.query_one("#transfer-cancel", Button).press()
            await until(lambda: bool(transfer.posts))
            assert transfer.posts[-1].action == Action.CANCEL
            transfer.emit(Phase.CANCELLING)
            assert "not rollback" in str(
                screen.query_one("#transfer-state", Label).render()
            )
            transfer.emit(Phase.ENDED)
            assert "The accounts may have been added" in str(
                screen.query_one("#transfer-state", Label).render()
            )
            await screen.action_back()
            await pilot.pause()
            assert "The accounts may have been added" in str(
                app.main_screen.query_one("#message", Label).render()
            )

    asyncio.run(run())


def test_submitted_but_unconsumed_code_is_cleared_on_lock(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            transfer = await begin(screen, instances)
            prompt = CodePrompt(
                transfer.session.session_id,
                "2" * 32,
                asyncio.get_running_loop().time() + 180,
            )
            task = asyncio.create_task(transfer.request_code(prompt))
            await until(lambda: screen._prompt is not None)
            screen.query_one("#transfer-code", Input).value = "00123456"
            screen.submit_code()
            pending = screen._prompt.result()
            screen.clear_secrets()
            assert pending == bytearray(8)
            await asyncio.gather(task, return_exceptions=True)

    asyncio.run(run())


def test_native_load_return_after_lock_cannot_create_controller(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        entered, release = asyncio.Event(), asyncio.Event()

        async def delayed():
            entered.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            return object()

        monkeypatch.setattr(ui, "load_installed_async", delayed)
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            screen.source.select(0, True)
            screen.query_one("#transfer-interface", Select).value = "192.0.2.10"
            await pilot.pause()
            screen.preview()
            screen.query_one("#transfer-start", Button).press()
            await entered.wait()
            try:
                await app.action_lock()
                assert not instances and app.vault is None
            finally:
                release.set()
            await screen.join()
            assert not instances and screen.cleanup_finished

    asyncio.run(run())


def test_old_generation_and_previous_session_callbacks_are_ignored(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            first = await begin(screen, instances)
            old = first.status
            first.session.generation = 2
            first.emit(Phase.STATUS, Outcome.UNKNOWN)
            message = str(screen.query_one("#transfer-state", Label).render())
            screen.changed(old, screen._epoch)
            assert screen._status.conversation.generation == 2
            assert str(screen.query_one("#transfer-state", Label).render()) == message
            first.stop()
            await until(lambda: screen.controller is None)
            screen.preview()
            screen.query_one("#transfer-start", Button).press()
            await until(
                lambda: len(instances) == 2 and hasattr(instances[-1], "status")
            )
            current = screen._status
            first.emit(Phase.REVIEW, Outcome.UNKNOWN)
            assert screen._status is current

    asyncio.run(run())


def test_code_deadline_clears_input_and_second_prompt_is_rejected(monkeypatch):
    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 60)) as pilot:
            screen = await open_screen(app, pilot)
            transfer = await begin(screen, instances)
            loop = asyncio.get_running_loop()
            original_time = loop.time
            offset = [0.0]
            monkeypatch.setattr(loop, "time", lambda: original_time() + offset[0])
            prompt = CodePrompt(
                transfer.session.session_id,
                "2" * 32,
                loop.time() + 180,
            )
            task = asyncio.create_task(transfer.request_code(prompt))
            await until(lambda: screen._prompt is not None)
            screen.query_one("#transfer-code", Input).value = "0012"
            with pytest.raises(asyncio.CancelledError):
                await transfer.request_code(prompt)
            offset[0] = 180.1
            with pytest.raises(TimeoutError):
                await task
            assert screen._prompt is None
            assert screen.query_one("#transfer-code", Input).value == ""
            assert screen.query_one("#transfer-code", Input).disabled

    asyncio.run(run())


def test_transfer_errors_are_actionable_in_preview_and_peer_status(monkeypatch):
    from dataclasses import replace

    from desktop_2fa.transfer.protocol.codec import ErrorCode

    app, instances = make_app(monkeypatch)

    async def run():
        async with app.run_test(size=(120, 55)) as pilot:
            screen = await open_screen(app, pilot)
            screen.preview()
            assert "between 1 and 50" in str(
                screen.query_one("#transfer-error", Label).render()
            )
            controller = await begin(screen, instances)
            controller.emit(Phase.ENDED, Outcome.UNKNOWN)
            screen.changed(
                replace(
                    controller.status,
                    conversation=replace(
                        controller.snapshot,
                        rejection_code=ErrorCode.UNSUPPORTED_VERSION,
                    ),
                ),
                screen._epoch,
            )
            assert "incompatible transfer versions" in str(
                screen.query_one("#transfer-error", Label).render()
            )
            assert "may have been added" in str(
                screen.query_one("#transfer-state", Label).render()
            )

    asyncio.run(run())
