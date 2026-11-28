"""Capture selection-only Textual screens with synthetic data and no networking."""

import argparse
import asyncio
import json
import os
from pathlib import Path
from unittest.mock import patch

from textual.widgets import Input, Select

from desktop_2fa.transfer.discovery import Interface
from desktop_2fa.ui_textual.app import D2FAApp
from desktop_2fa.ui_textual.transfer_screen import TransferScreen
from desktop_2fa.vault import Vault
from desktop_2fa.vault.models import TotpEntry, VaultData
from scripts.release_cli import save_svg


async def campaign(output: Path) -> None:
    app = D2FAApp("synthetic-not-opened.bin")
    app.vault = Vault(
        VaultData(
            entries=[
                TotpEntry(
                    account_name="synthetic@example.invalid",
                    issuer="Synthetic Service",
                    secret="JBSWY3DPEHPK3PXP",
                ),
                TotpEntry(
                    account_name="synthetic\u2066account",
                    issuer="Synthetic Cloud",
                    secret="MZXQ",
                    algorithm="SHA512",
                    digits=8,
                    period=45,
                ),
                TotpEntry(
                    account_name="Legacy seven-digit row",
                    issuer="Synthetic",
                    secret="MY======",
                    digits=7,
                ),
            ]
        )
    )
    async with app.run_test(size=(120, 60)) as pilot:
        await app.action_transfer()
        await pilot.pause()
        screen = app.screen
        assert isinstance(screen, TransferScreen)
        screen.source.select(0, True)
        screen.source.select(1, True)
        screen.refresh_source()
        screen.query_one("#transfer-interface", Select).value = "192.0.2.10"
        await pilot.pause()
        screen.preview()
        await pilot.pause()
        save_svg(
            output / "10-transfer-selection.svg",
            app.export_screenshot(
                title="Desktop-2FA | SYNTHETIC TRANSFER PREVIEW / No peer connection"
            ),
        )
        screen.query_one("#transfer-temporary").press()
        await pilot.pause()
        screen.query_one("#transfer-name", Input).value = "temporary@example.invalid"
        screen.query_one("#transfer-issuer", Input).value = "Synthetic Service"
        screen.query_one("#transfer-secret", Input).value = "JBSWY3DPEHPK3PXP"
        screen.query_one("#transfer-secret").scroll_visible(animate=False)
        await pilot.pause()
        save_svg(
            output / "11-transfer-temporary.svg",
            app.export_screenshot(
                title="Desktop-2FA | SYNTHETIC MEMORY-ONLY INPUT / No peer connection"
            ),
        )
        assert not app.busy
        await app.action_lock()
        assert app.vault is None and app._temporary_transfer is None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    async def candidates() -> tuple[Interface, ...]:
        return (Interface("Synthetic LAN", "192.0.2.10"),)

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("Capture must not load a vault, save data or start a peer")

    with (
        patch.dict(os.environ),
        patch("desktop_2fa.ui_textual.transfer_screen.interfaces", candidates),
        patch("desktop_2fa.ui_textual.transfer_screen.load_installed_async", forbidden),
        patch.object(Vault, "load", forbidden),
        patch.object(Vault, "save", forbidden),
        patch("desktop_2fa.ui_textual.app.D2FAApp._copy_to_clipboard", forbidden),
    ):
        os.environ.pop("NO_COLOR", None)
        asyncio.run(campaign(output))
    (output / "transfer-report.json").write_text(
        json.dumps(
            {
                "captures": ["10-transfer-selection.svg", "11-transfer-temporary.svg"],
                "synthetic_only": True,
                "networking": "NOT RUN: interface enumeration stubbed; native load forbidden",
                "vault_io": "NOT RUN: vault load/save forbidden",
                "limitations": [
                    "Headless Textual preview/input only",
                    "No Watch consent/storage, native or physical peer evidence",
                    "No compiler-free distribution or real-secret readiness claim",
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Two synthetic selection/input captures saved; no native/network/vault I/O.")


if __name__ == "__main__":
    main()
