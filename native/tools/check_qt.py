"""Synthetic Qt window → real production PAKE/TLS → Watch simulator gate."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import require  # noqa: E402
from check_watch_simulator import synthetic_entries  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from watch_simulator import WatchSimulator  # noqa: E402

from desktop_2fa.app import transfer_worker, watch_transfer  # noqa: E402
from desktop_2fa.app.config import GuiPreferences  # noqa: E402
from desktop_2fa.app.localization import Localization  # noqa: E402
from desktop_2fa.app.vault_window import VaultWindow  # noqa: E402
from desktop_2fa.transfer.discovery import Interface  # noqa: E402
from desktop_2fa.transfer.native import NativeLibrary  # noqa: E402
from desktop_2fa.transfer.session import Action, Outcome, Phase  # noqa: E402
from desktop_2fa.vault import Vault  # noqa: E402
from desktop_2fa.vault.models import VaultData  # noqa: E402


def until(predicate, timeout=50):
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        QApplication.processEvents()
        time.sleep(0.01)
    require(predicate())


def check(app, library, directory, scenario, *, temporary=False, count=1):
    localization = Localization(
        app, GuiPreferences(directory / "synthetic-gui.ini"), lambda: ["en"]
    )
    localization.restore()
    window = VaultWindow(localization)
    entries = synthetic_entries(count)
    if not temporary:
        window.session.vault = Vault(VaultData(entries=entries))
        window.session_changed()
    before = [e.model_dump() for e in entries]
    failures = []
    peer_thread = None
    simulator = WatchSimulator(library, scenario)

    async def candidates():
        return (Interface("Synthetic loopback", "127.0.0.1"),)

    def factory(address, offer, *, advertise):
        return transfer_worker.TransferWorker(
            address, offer, advertise=advertise, loader=lambda: library
        )

    try:
        with (
            patch.object(transfer_worker, "interfaces", candidates),
            patch.object(watch_transfer, "TransferWorker", factory),
        ):
            window.show()
            if temporary:
                window.show_temporary_transfer()
                for entry in entries:
                    window.watch_transfer.source.append(entry)
                window.watch_transfer._render_rows()
            else:
                window.show_transfer()
                window.watch_transfer._select_all()
            panel = window.watch_transfer
            until(lambda: panel.enumerator is None)
            panel.interface.setCurrentIndex(1)
            panel.manual.setChecked(True)
            panel.preview()
            require(panel.start_button.isEnabled())
            panel.start_transfer()
            until(
                lambda: panel.status is not None and panel.status.endpoint is not None
            )
            port = panel.status.endpoint.port

            def peer():
                try:
                    asyncio.run(simulator.run(port))
                except Exception:
                    failures.append(True)

            peer_thread = threading.Thread(target=peer, name="synthetic-watch-peer")
            peer_thread.start()
            until(lambda: panel.code.isEnabled())
            panel.code.setText("00123456")
            panel.submit_code()
            require(panel.code.text() == "")
            if scenario == "cancel":
                until(
                    lambda: panel.status is not None
                    and panel.status.conversation.phase == Phase.REPLY
                )
                require(panel.cancel.isEnabled())
                panel.cancel.click()
            if scenario == "unknown-retry":
                until(
                    lambda: panel.status is not None
                    and panel.status.conversation.phase == Phase.RETRY
                )
                require(panel.retry.isEnabled())
                panel.control(Action.RETRY)
            until(
                lambda: panel.status is not None
                and panel.status.conversation.phase in {Phase.CONFIRMED, Phase.ENDED}
            )
            expected = (
                Outcome.SAVED
                if scenario in {"saved", "lost-result", "unknown-retry"}
                else (
                    Outcome.NOT_SAVED
                    if scenario in {"declined", "cancel"}
                    else Outcome.UNKNOWN
                )
            )
            require(panel.status.conversation.outcome == expected)
            require([e.model_dump() for e in entries] == before)
            panel.control(Action.END)
            until(lambda: panel.worker is None)
            require(panel.code.text() == "" and panel.endpoint.text() == "")
            require(simulator.commits == (1 if expected == Outcome.SAVED else 0))
    finally:
        window.close()
        until(
            lambda: window.watch_transfer.worker is None
            and window.watch_transfer.enumerator is None
        )
        if peer_thread is not None:
            # Keep processing Qt events while peer joins its native worker.
            until(lambda: not peer_thread.is_alive())
            peer_thread.join()
        localization.close()
        app.processEvents()
    require(not failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    args = parser.parse_args()
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = NativeLibrary(args.library.resolve())
    with tempfile.TemporaryDirectory(prefix="d2fa-synthetic-qt-") as temporary:
        for scenario in (
            "saved",
            "declined",
            "locked",
            "storage-error",
            "bad-version",
            "corrupt",
            "lost-result",
            "unknown-retry",
            "cancel",
        ):
            check(app, library, Path(temporary), scenario)
            print(f"Synthetic Qt native scenario passed: {scenario}", flush=True)
        for scenario in ("saved", "lost-result", "unknown-retry", "cancel"):
            check(app, library, Path(temporary), scenario, temporary=True, count=50)
            print(f"Synthetic Qt temporary batch passed: {scenario}, 50", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic Qt native gate failed", file=sys.stderr)
        sys.exit(1)
