"""Synthetic headless Textual + production-CABI loopback, not a Watch save test."""

from __future__ import annotations

import argparse
import asyncio
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import Alice, require  # noqa: E402
from check_pairing import peer_work, watch_pairing  # noqa: E402
from textual.widgets import Button, DataTable, Input, Select  # noqa: E402

from desktop_2fa.transfer.discovery import Interface  # noqa: E402
from desktop_2fa.transfer.native import CHUNK, NativeLibrary  # noqa: E402
from desktop_2fa.transfer.protocol.codec import MAX_FRAME, parse_offer  # noqa: E402
from desktop_2fa.transfer.protocol.framing import frame  # noqa: E402
from desktop_2fa.transfer.protocol.messages import (  # noqa: E402
    encode_message,
    parse_application,
)
from desktop_2fa.transfer.session import Outcome  # noqa: E402
from desktop_2fa.ui_textual.app import D2FAApp  # noqa: E402
from desktop_2fa.ui_textual.transfer_screen import TransferScreen  # noqa: E402
from desktop_2fa.vault import Vault  # noqa: E402
from desktop_2fa.vault.models import TotpEntry, VaultData  # noqa: E402


async def until(predicate) -> None:
    async with asyncio.timeout(15):
        while not predicate():
            await asyncio.sleep(0.01)


async def check(
    library: NativeLibrary, *, temporary: bool, installed: bool = False
) -> None:
    app = D2FAApp("synthetic-not-opened")
    source_vault = Vault(
        VaultData(
            entries=[
                TotpEntry(
                    account_name="synthetic-native-ui",
                    issuer="Synthetic",
                    secret="JBSWY3DPEHPK3PXP",
                    algorithm="SHA512",
                    digits=8,
                    period=45,
                )
            ]
        )
    )
    before = source_vault.data.model_dump()
    if not temporary:
        app.vault = source_vault
    alice = Alice(library)
    writer = None
    tasks = []

    async def supplied():
        return library  # Explicit trusted test artifact, never a product fallback.

    async def candidates():
        return (Interface("Synthetic loopback test", "127.0.0.1"),)

    def forbidden(*args, **kwargs):
        raise RuntimeError("Synthetic gate forbids vault I/O")

    try:
        with (
            (
                nullcontext()
                if installed
                else patch(
                    "desktop_2fa.ui_textual.transfer_screen.load_installed_async",
                    supplied,
                )
            ),
            patch("desktop_2fa.ui_textual.transfer_screen.interfaces", candidates),
            patch.object(Vault, "load", forbidden),
            patch.object(Vault, "save", forbidden),
        ):
            async with app.run_test(size=(120, 60)) as pilot:
                await app.action_transfer()
                await pilot.pause()
                screen = app.screen
                require(isinstance(screen, TransferScreen))
                if temporary:
                    for key, value in {
                        "transfer-name": "synthetic-native-ui",
                        "transfer-issuer": "Synthetic",
                        "transfer-secret": "JBSWY3DPEHPK3PXP",
                        "transfer-period": "45",
                    }.items():
                        screen.query_one(f"#{key}", Input).value = value
                    screen.query_one("#transfer-algorithm", Select).value = "SHA512"
                    screen.query_one("#transfer-digits", Select).value = 8
                    screen.add_temporary()
                else:
                    table = screen.query_one("#transfer-rows", DataTable)
                    require(table.row_count == 1)
                    table.action_select_cursor()
                    await until(lambda: screen.source.selected == {0})
                    require(screen.source.selected == {0})
                screen.query_one("#transfer-interface", Select).value = "127.0.0.1"
                await pilot.pause()
                screen.preview()
                # Manual mode keeps the controlled gate free of mDNS traffic.
                from textual.widgets import Checkbox

                screen.query_one("#transfer-manual", Checkbox).value = True
                screen.query_one("#transfer-start", Button).press()
                await until(
                    lambda: screen._status is not None
                    and screen._status.endpoint is not None
                )
                endpoint = screen._status.endpoint
                reader, writer = await asyncio.open_connection(
                    endpoint.address, endpoint.port
                )

                async def submit_code():
                    await until(lambda: screen._prompt is not None)
                    require(screen.query_one("#transfer-code", Input).password)
                    screen.query_one("#transfer-code", Input).value = "0012 3456"
                    screen.submit_code()

                async def application(alice, reader, writer):
                    async def drain():
                        while True:
                            data = await peer_work(alice.array, 7, "tls_drain", CHUNK)
                            require(data is not None)
                            if not data:
                                return
                            writer.write(data)
                            await writer.drain()

                    async def send(payload):
                        packet = frame(payload)
                        require(
                            await peer_work(alice.integer, 18, "tls_write", packet)
                            == len(packet)
                        )
                        await drain()

                    plain = bytearray()

                    async def receive():
                        while True:
                            if len(plain) >= 4:
                                length = int.from_bytes(plain[:4], "big")
                                require(1 <= length <= MAX_FRAME)
                                if len(plain) >= length + 4:
                                    value = bytes(plain[4 : length + 4])
                                    plain[: length + 4] = b"\0" * (length + 4)
                                    del plain[: length + 4]
                                    return value
                            data = await peer_work(alice.array, 9, "tls_read", CHUNK)
                            require(data is not None)
                            if data:
                                plain.extend(data)
                                require(len(plain) <= MAX_FRAME + 4 + CHUNK)
                            else:
                                await drain()
                                encrypted = await reader.read(CHUNK)
                                require(encrypted)
                                require(
                                    await peer_work(
                                        alice.integer, 16, "tls_feed", encrypted
                                    )
                                    == len(encrypted)
                                )

                    await send(
                        encode_message(
                            {
                                "v": 1,
                                "type": "HELLO",
                                "session_id": screen.controller.session.session_id,
                            },
                            sender="watch",
                        )
                    )
                    require(
                        parse_application(await receive(), sender="desktop").kind
                        == "READY"
                    )
                    offer = parse_offer(await receive())
                    require(len(offer.accounts) == 1)
                    account = offer.accounts[0]
                    require(
                        (
                            account.account,
                            account.algorithm,
                            account.digits,
                            account.period,
                        )
                        == ("synthetic-native-ui", "SHA512", 8, 45)
                    )
                    await send(
                        encode_message(
                            {
                                "v": 1,
                                "type": "RESULT",
                                "transfer_id": offer.transfer_id,
                                "offer_sha256": offer.sha256,
                                "added_item_ids": [account.item_id],
                                "skipped_item_ids": [],
                            },
                            sender="watch",
                        )
                    )

                tasks = [
                    asyncio.create_task(submit_code()),
                    asyncio.create_task(
                        watch_pairing(
                            alice,
                            reader,
                            writer,
                            sid=screen.controller.session.session_id,
                            wid="2" * 32,
                            callback=application,
                        )
                    ),
                ]
                async with asyncio.timeout(20):
                    await asyncio.gather(*tasks)
                    await until(
                        lambda: screen._status.conversation.outcome == Outcome.SAVED
                    )
                require(
                    not app.busy
                    and screen.query_one("#transfer-code", Input).value == ""
                )
                screen.query_one("#transfer-end", Button).press()
                await until(lambda: screen.controller is None)
                require(screen._status.conversation.receipt is not None)
                require(source_vault.data.model_dump() == before)
                await app.action_lock()
                require(app.vault is None and app._temporary_transfer is None)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await peer_work(alice.close)
        if writer is not None:
            writer.close()
            await writer.wait_closed()


def main() -> None:
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--library", type=Path)
    source.add_argument("--installed", action="store_true")
    parser.add_argument("--count", type=int, default=5)
    args = parser.parse_args()
    require(1 <= args.count <= 100)
    if args.installed:
        from desktop_2fa.transfer.availability import load_installed

        # Reject source-tree, editable or mixed imports even if the test helper
        # is accidentally launched from the checkout. All helpers are copied to
        # a fresh external directory in CI; no product source is copied there.
        prefix = Path(sys.prefix).resolve()
        require(sys.prefix != sys.base_prefix)
        for name, module in tuple(sys.modules.items()):
            if name == "desktop_2fa" or name.startswith("desktop_2fa."):
                path = getattr(module, "__file__", None)
                require(
                    path is not None and Path(path).resolve().is_relative_to(prefix)
                )
        library = load_installed()
    else:
        library = NativeLibrary(args.library.resolve())

    async def run():
        for _ in range(args.count):
            for temporary in (False, True):
                await check(library, temporary=temporary, installed=args.installed)

    asyncio.run(run())
    print(f"Synthetic real-CABI Textual both-source gate passed: {args.count} each")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic real-CABI Textual gate failed", file=sys.stderr)
        sys.exit(1)
