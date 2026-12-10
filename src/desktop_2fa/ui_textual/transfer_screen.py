"""Explicit Textual configurator; wire parsing and TLS stay outside the UI."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, DataTable, Input, Label, Select

from desktop_2fa.entry_service import parse_otpauth_url
from desktop_2fa.transfer.availability import load_installed_async
from desktop_2fa.transfer.discovery import interfaces
from desktop_2fa.transfer.lifecycle import Status, Transfer
from desktop_2fa.transfer.pairing import CodePrompt
from desktop_2fa.transfer.protocol.codec import ProtocolError
from desktop_2fa.transfer.session import Action, Event, Outcome, Phase
from desktop_2fa.ui_textual.transfer_source import Source, transfer_error, visible
from desktop_2fa.vault.models import TotpEntry

if TYPE_CHECKING:
    from desktop_2fa.ui_textual.app import D2FAApp


class TransferScreen(ModalScreen[None]):
    BINDINGS = [("escape", "back", "Back")]

    def __init__(self, owner: D2FAApp) -> None:
        super().__init__()
        self.owner = owner
        self.source = Source(owner.vault.entries if owner.vault else ())
        self.temporary = owner.vault is None
        if self.temporary:
            self.source = owner.temporary_transfer_source()
        self.controller: Transfer | None = None
        self._session_task: asyncio.Task[None] | None = None
        self._prompt: asyncio.Future[bytearray] | None = None
        self._status: Status | None = None
        self._transfer_closed = False
        self._epoch = 0
        self._preparing = False

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="transfer-dialog"):
            yield Label(
                "Selected accounts → Watch (experimental)",
                id="transfer-title",
                markup=False,
            )
            yield Label(
                "Adds selected accounts. Source accounts/files stay intact. Keep service recovery codes. Temporary lists are lost on restart.",
                markup=False,
            )
            with Horizontal(classes="dialog-actions"):
                yield Button(
                    "Unlocked vault",
                    id="transfer-vault",
                    disabled=self.owner.vault is None,
                )
                yield Button("Temporary list", id="transfer-temporary")
            yield Label("", id="transfer-source", markup=False)
            yield Input(placeholder="Filter preview names", id="transfer-search")
            yield DataTable(id="transfer-rows", cursor_type="row")
            yield Label("", id="transfer-count", markup=False)
            with VerticalScroll(id="transfer-editor"):
                yield Label(
                    "Temporary accounts stay in memory; no vault or file is created.",
                    markup=False,
                )
                yield Input(placeholder="Account name", id="transfer-name")
                yield Input(placeholder="Issuer", id="transfer-issuer")
                yield Input(
                    placeholder="Base32 secret (hidden)",
                    password=True,
                    id="transfer-secret",
                )
                yield Input(
                    placeholder="OR otpauth URI (hidden); leave manual fields empty",
                    password=True,
                    id="transfer-uri",
                )
                yield Select(
                    [("SHA1", "SHA1"), ("SHA256", "SHA256"), ("SHA512", "SHA512")],
                    value="SHA1",
                    allow_blank=False,
                    id="transfer-algorithm",
                )
                yield Select(
                    [("6 digits", 6), ("8 digits", 8)],
                    value=6,
                    allow_blank=False,
                    id="transfer-digits",
                )
                yield Input(
                    value="30", placeholder="Period (seconds)", id="transfer-period"
                )
                with Horizontal(classes="dialog-actions"):
                    yield Button("Add temporary", id="transfer-add")
                    yield Button("Remove selected", id="transfer-remove")
            yield Label(
                "Choose your LAN adapter explicitly; VPNs are not detected. Watch connects to this Desktop. Discovery is public metadata.",
                markup=False,
            )
            yield Select[str](
                [], prompt="Select LAN IPv4 interface", id="transfer-interface"
            )
            yield Button("Refresh interfaces", id="transfer-interfaces")
            yield Checkbox(
                "Manual address mode (no mDNS); enter Desktop IPv4:port on Watch",
                id="transfer-manual",
            )
            yield Label("", id="transfer-preview", markup=False)
            yield Button("Preview selection", id="transfer-preview-button")
            yield Button(
                "Start selected transfer",
                id="transfer-start",
                variant="primary",
                disabled=True,
            )
            yield Label("", id="transfer-endpoint", markup=False)
            yield Label("", id="transfer-state", markup=False)
            yield Input(
                placeholder="Watch pairing code (8 digits, hidden)",
                password=True,
                id="transfer-code",
                disabled=True,
            )
            yield Button("Submit Watch code", id="transfer-code-submit", disabled=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("Cancel request", id="transfer-cancel", disabled=True)
                yield Button(
                    "Send same accounts again", id="transfer-retry", disabled=True
                )
                yield Button("Check saved status", id="transfer-status", disabled=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("End session", id="transfer-end", disabled=True)
                yield Button("Back", id="transfer-back")
            yield Label("", id="transfer-error", markup=False)

    async def on_mount(self) -> None:
        table = self.query_one("#transfer-rows", DataTable)
        for label, width in (
            ("Pick", 4),
            ("Row", 3),
            ("Account / issuer", 28),
            ("Parameters", 24),
            ("Eligibility", 25),
        ):
            table.add_column(label, width=width)
        self.refresh_source()
        self.run_worker(self.refresh_interfaces(), exit_on_error=False)

    def refresh_source(self) -> None:
        if (
            self._transfer_closed
            or not self.owner.is_running
            or not self.query("#transfer-rows")
        ):
            return
        self.query_one("#transfer-source", Label).update(
            "Temporary memory-only source"
            if self.temporary
            else "Copied unlocked-vault source (read only)"
        )
        self.query_one("#transfer-editor").display = self.temporary
        table = self.query_one("#transfer-rows", DataTable)
        table.clear()
        for row in self.source.rows(self.query_one("#transfer-search", Input).value):
            table.add_row(
                Text("✓" if row.identity in self.source.selected else ""),
                Text(str(row.identity + 1)),
                Text(row.label),
                Text(row.parameters),
                Text(
                    "Ready to send"
                    if row.issue is None
                    else "Cannot send: check account details or TOTP settings"
                ),
                key=str(row.identity),
            )
        self.query_one("#transfer-count", Label).update(
            f"{len(self.source.selected)} selected / {self.source.count} source accounts. Enter on a row toggles selection; maximum 50."
        )
        self.invalidate_preview()

    def invalidate_preview(self) -> None:
        self.query_one("#transfer-start").disabled = True
        self.query_one("#transfer-preview", Label).update("")

    async def refresh_interfaces(self) -> None:
        epoch = self._epoch
        try:
            candidates = await interfaces()
            if (
                self._transfer_closed
                or not self.owner.is_running
                or epoch != self._epoch
                or not self.is_mounted
            ):
                return
            selector = self.query_one("#transfer-interface", Select)
            selector.set_options(
                [
                    (Text(f"{visible(item.name)} — {item.address}"), item.address)
                    for item in candidates
                ]
            )
            selector.clear()
            self.query_one("#transfer-error", Label).update(
                "Select your LAN interface; none is selected automatically."
                if candidates
                else "No eligible LAN IPv4 interfaces found."
            )
        except Exception:
            if (
                not self._transfer_closed
                and self.owner.is_running
                and epoch == self._epoch
                and self.is_mounted
            ):
                self.query_one("#transfer-error", Label).update(
                    "Interface enumeration unavailable. Check the optional transfer installation."
                )

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        event.stop()
        if (
            self.controller is not None
            or self._preparing
            or event.row_key.value is None
        ):
            return
        try:
            identity = int(event.row_key.value)
            self.source.select(identity, identity not in self.source.selected)
            self.refresh_source()
            table = self.query_one("#transfer-rows", DataTable)
            table.move_cursor(row=table.get_row_index(str(identity)))
        except Exception:
            self.query_one("#transfer-error", Label).update(
                "Select only eligible rows, up to 50 accounts."
            )

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "transfer-search" and self.is_mounted:
            self.refresh_source()

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "transfer-interface" and self.is_mounted:
            self.invalidate_preview()

    def add_temporary(self) -> None:
        values = {
            field.id: field.value
            for field in self.query(Input)
            if field.id != "transfer-code"
        }
        self.clear_widgets()
        try:
            if any(len(value) > 8192 for value in values.values()):
                raise ValueError
            uri = values.get("transfer-uri", "")
            if uri:
                if any(
                    values.get(key)
                    for key in ("transfer-name", "transfer-issuer", "transfer-secret")
                ):
                    raise ValueError
                parsed = parse_otpauth_url(uri)
                data: dict[str, object] = {
                    "account_name": parsed["label"],
                    "issuer": parsed["issuer"],
                    "secret": parsed["secret"],
                    "algorithm": parsed["algorithm"],
                    "digits": parsed["digits"],
                    "period": parsed["period"],
                }
            else:
                period = values.get("transfer-period", "")
                if not period.isascii() or not period.isdecimal() or len(period) > 5:
                    raise ValueError
                data = {
                    "account_name": values.get("transfer-name", ""),
                    "issuer": values.get("transfer-issuer", ""),
                    "secret": values.get("transfer-secret", ""),
                    "algorithm": self.query_one("#transfer-algorithm", Select).value,
                    "digits": self.query_one("#transfer-digits", Select).value,
                    "period": int(period),
                }
            self.source.append(TotpEntry.model_validate(data))
            self.query_one("#transfer-name", Input).value = ""
            self.query_one("#transfer-issuer", Input).value = ""
            self.query_one("#transfer-error", Label).update(
                "Added only to temporary memory. Nothing saved to a vault."
            )
            self.refresh_source()
        except ProtocolError as error:
            self.query_one("#transfer-error", Label).update(transfer_error(error.code))
        except Exception:
            self.query_one("#transfer-error", Label).update(
                "Invalid or duplicate temporary account. Use supported TOTP parameters and 1–50 unique accounts."
            )
        finally:
            values.clear()

    def preview(self) -> None:
        try:
            self.source.validate()
            rows = [
                f"{row.label} — {row.parameters}"
                for row in self.source.rows()
                if row.identity in self.source.selected
            ]
            self.query_one("#transfer-preview", Label).update(
                f"{len(rows)} accounts:\n"
                + "\n".join(rows)
                + "\nSource stays intact. Watch must approve addition locally."
            )
            selector = self.query_one("#transfer-interface", Select)
            self.query_one("#transfer-start").disabled = not isinstance(
                selector.value, str
            )
            self.query_one("#transfer-error", Label).update("")
        except ProtocolError as error:
            self.invalidate_preview()
            self.query_one("#transfer-error", Label).update(transfer_error(error.code))
        except Exception:
            self.invalidate_preview()
            self.query_one("#transfer-error", Label).update(
                "Select 1–50 eligible accounts without duplicate names or decoded keys."
            )

    def _editing(self, enabled: bool) -> None:
        for widget in self.query(
            "#transfer-editor Input, #transfer-editor Select, #transfer-editor Button, #transfer-vault, #transfer-temporary, #transfer-search, #transfer-interface, #transfer-interfaces, #transfer-manual, #transfer-preview-button"
        ):
            widget.disabled = not enabled
        self.query_one("#transfer-vault").disabled = (
            not enabled or self.owner.vault is None
        )

    async def start(self) -> None:
        if self.controller is not None or self._transfer_closed:
            return
        self._preparing = True
        self._epoch += 1
        epoch = self._epoch
        self._status = None
        self.query_one("#transfer-state", Label).update("Preparing transfer…")
        self.query_one("#transfer-error", Label).update("")
        self.query_one("#transfer-state").scroll_visible(animate=False)
        self._editing(False)
        self.query_one("#transfer-start").disabled = True
        self.query_one("#transfer-end").disabled = False
        self.clear_widgets()
        try:
            offer = self.source.freeze()
            address = self.query_one("#transfer-interface", Select).value
            if not isinstance(address, str):
                raise ValueError
            library = await load_installed_async()
            if (
                self._transfer_closed
                or not self.owner.is_running
                or epoch != self._epoch
            ):
                return
            self.controller = Transfer(
                address,
                offer,
                library=library,
                request_code=self.request_code,
                changed=lambda status: self.changed(status, epoch),
                advertise=not self.query_one("#transfer-manual", Checkbox).value,
            )
            self.query_one("#transfer-cancel").disabled = False
            await self.controller.run()
        except asyncio.CancelledError:
            raise
        except Exception:
            if (
                not self._transfer_closed
                and self.owner.is_running
                and epoch == self._epoch
            ):
                self.query_one("#transfer-error", Label).update(
                    "Transfer unavailable. Check that this installation includes Watch transfer support. Ordinary vault/TOTP operations remain available."
                )
        finally:
            if (
                not self._transfer_closed
                and self.owner.is_running
                and epoch == self._epoch
            ):
                self.controller = None
                self._preparing = False
                self.clear_widgets()
                self._editing(True)
                for key in (
                    "transfer-end",
                    "transfer-cancel",
                    "transfer-retry",
                    "transfer-status",
                ):
                    self.query_one(f"#{key}").disabled = True
                self.query_one("#transfer-endpoint", Label).update("")
                self.invalidate_preview()

    async def request_code(self, prompt: CodePrompt) -> bytearray:
        if (
            self._transfer_closed
            or not self.owner.is_running
            or self.controller is None
            or self._prompt is not None
            or prompt.session_id != self.controller.session.session_id
        ):
            raise asyncio.CancelledError()
        future: asyncio.Future[bytearray] = asyncio.get_running_loop().create_future()
        self._prompt = future
        self.query_one("#transfer-code", Input).disabled = False
        self.query_one("#transfer-code", Input).focus()
        self.query_one("#transfer-code").scroll_visible(animate=False)
        self.query_one("#transfer-code-submit").disabled = False
        self.query_one("#transfer-state", Label).update(
            "Enter the 8-digit code displayed on Watch. Leading zeros are preserved."
        )
        try:
            async with asyncio.timeout_at(prompt.deadline):
                return await future
        finally:
            self._prompt = None
            if self.is_mounted:
                self.clear_widgets()

    def submit_code(self) -> None:
        field = self.query_one("#transfer-code", Input)
        code = field.value.replace(" ", "")
        field.value = ""
        if self._prompt is None or self._prompt.done():
            return
        if len(code) != 8 or not code.isascii() or not code.isdecimal():
            self.query_one("#transfer-error", Label).update(
                "Enter exactly 8 ASCII digits; only grouping spaces may be removed."
            )
            return
        self._prompt.set_result(bytearray(code, "ascii"))
        self.query_one("#transfer-error", Label).update("")
        field.disabled = True
        self.query_one("#transfer-code-submit").disabled = True
        self.query_one("#transfer-state", Label).update("Authenticating with Watch…")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "transfer-code":
            event.stop()
            self.submit_code()

    def changed(self, status: Status, epoch: int) -> None:
        if (
            self._transfer_closed
            or not self.owner.is_running
            or epoch != self._epoch
            or not self.is_mounted
            or self.controller is None
            or status.conversation.session_id != self.controller.session.session_id
            or (
                self._status is not None
                and status.conversation.generation
                < self._status.conversation.generation
            )
        ):
            return
        previous_phase = self._status.conversation.phase if self._status else None
        self._status = status
        snapshot = status.conversation
        self.query_one("#transfer-endpoint", Label).update(
            f"Desktop {status.endpoint} — enter on Watch" if status.endpoint else ""
        )
        state = {
            Phase.AUTHENTICATING: "Waiting for Watch connection / authentication…",
            Phase.HELLO: "Authenticated. Waiting for Watch…",
            Phase.REPLY: "Offer sent. Waiting for Watch review and local approval…",
            Phase.REVIEW: "Waiting for approval and saving on Watch. Accounts are not yet confirmed saved.",
            Phase.OFFLINE: "Connection lost. Waiting for Watch to resume; result is not yet confirmed.",
            Phase.STATUS: "Reconnected. Checking the saved status before any retry…",
            Phase.RETRY: "Watch reports UNKNOWN. This does not prove the accounts were never saved. Explicit identical retry requires Watch approval again.",
            Phase.CANCELLING: "Cancellation requested. Waiting for confirmation; sending CANCEL is not rollback.",
        }.get(snapshot.phase, "Session ended.")
        if snapshot.outcome == Outcome.SAVED and snapshot.receipt is not None:
            state = f"Confirmed saved: {len(snapshot.receipt.added)} added, {len(snapshot.receipt.skipped)} skipped. Source accounts/files stay intact. Keep service recovery codes."
        elif snapshot.phase == Phase.ENDED:
            state = (
                "Could not confirm the result. The accounts may have been added."
                if snapshot.outcome == Outcome.UNKNOWN
                else "Not saved by this transfer. Source accounts/files stay intact."
            )
        self.query_one("#transfer-state", Label).update(state)
        if previous_phase != snapshot.phase:
            self.query_one("#transfer-state").scroll_visible(animate=False)
        if snapshot.rejection_code is not None:
            self.query_one("#transfer-error", Label).update(
                transfer_error(snapshot.rejection_code)
            )
        elif status.problem is not None or snapshot.problem is not None:
            self.query_one("#transfer-error", Label).update(
                "The session encountered a transfer/cleanup error. The outcome above is authoritative; no rollback is implied."
            )
        self.query_one("#transfer-retry").disabled = snapshot.phase != Phase.RETRY
        self.query_one("#transfer-status").disabled = snapshot.phase != Phase.CONFIRMED

    def clear_widgets(self) -> None:
        if not self.is_mounted:
            return
        for field in self.query(Input):
            if field.password:
                field.value = ""
        for key in ("transfer-code", "transfer-code-submit"):
            for widget in self.query(f"#{key}"):
                widget.disabled = True

    def clear_secrets(self) -> None:
        self._transfer_closed = True
        self._epoch += 1
        self.clear_widgets()
        if self.is_mounted:
            for field in self.query(Input):
                field.value = ""
            for table in self.query(DataTable):
                table.clear()
            for key in ("transfer-preview", "transfer-state", "transfer-endpoint"):
                for label in self.query(f"#{key}"):
                    if isinstance(label, Label):
                        label.update("")
        if self._prompt is not None and not self._prompt.done():
            self._prompt.cancel()
        elif self._prompt is not None and not self._prompt.cancelled():
            code = self._prompt.result()
            code[:] = b"\0" * len(code)
        if self.controller is not None:
            self.controller.stop(locked=True)
        if self._session_task is not None:
            self._session_task.cancel()
        if not self.temporary:
            self.source.clear()

    async def join(self) -> None:
        if self._session_task is not None:
            await asyncio.gather(self._session_task, return_exceptions=True)

    @property
    def cleanup_finished(self) -> bool:
        return self._transfer_closed and (
            self._session_task is None or self._session_task.done()
        )

    @property
    def outcome_notice(self) -> str:
        status = self.controller.status if self.controller is not None else self._status
        if status is None:
            return "Not saved by this transfer."
        snapshot = status.conversation
        if snapshot.outcome == Outcome.SAVED and snapshot.receipt is not None:
            return f"Watch confirmed saved: {len(snapshot.receipt.added)} added, {len(snapshot.receipt.skipped)} skipped. Source accounts/files stay intact."
        if snapshot.outcome == Outcome.UNKNOWN:
            return "Could not confirm the result. The accounts may have been added. Source accounts/files stay intact."
        return "Not saved by this transfer. Source accounts/files stay intact."

    async def action_back(self) -> None:
        notice = self.outcome_notice
        self.clear_secrets()
        self.dismiss()
        if self.owner.screen_stack and self.owner.main_screen.query("#message"):
            self.owner.main_screen.query_one("#message", Label).update(notice)
        # The app retains this screen's cleanup owner until its work finishes.

    def on_unmount(self) -> None:
        self.clear_secrets()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        key = event.button.id
        if key == "transfer-back":
            await self.action_back()
        elif key == "transfer-end":
            if self.controller is not None:
                self.controller.stop()
            elif self._session_task is not None:
                self._session_task.cancel()
        elif self.controller is None and not self._preparing:
            if key in {"transfer-vault", "transfer-temporary"}:
                if not self.temporary:
                    self.source.clear()
                self.temporary = key == "transfer-temporary"
                self.source = (
                    self.owner.temporary_transfer_source()
                    if self.temporary
                    else Source(self.owner.vault.entries if self.owner.vault else ())
                )
                self.clear_widgets()
                self.refresh_source()
            elif key == "transfer-add":
                self.add_temporary()
            elif key == "transfer-remove" and self.temporary:
                for identity in self.source.selected:
                    self.source.remove(identity)
                self.refresh_source()
            elif key == "transfer-preview-button":
                self.preview()
            elif key == "transfer-interfaces":
                self.run_worker(self.refresh_interfaces(), exit_on_error=False)
            elif key == "transfer-start":
                self._preparing = True
                self._session_task = asyncio.create_task(self.start())
        if key == "transfer-code-submit":
            self.submit_code()
        action = {
            "transfer-cancel": Action.CANCEL,
            "transfer-retry": Action.RETRY,
            "transfer-status": Action.STATUS,
        }.get(key or "")
        if (
            action is not None
            and self.controller is not None
            and self._status is not None
        ):
            snapshot = self._status.conversation
            self.controller.post(
                Event(action, snapshot.generation, snapshot.session_id)
            )
