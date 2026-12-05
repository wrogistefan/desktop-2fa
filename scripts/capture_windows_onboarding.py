"""Capture real Qt widgets with temporary synthetic data, without OS clipboard I/O."""

import base64
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault(
    "QT_QPA_PLATFORM", "windows" if sys.platform == "win32" else "offscreen"
)

from PySide6 import __version__ as qt_binding_version
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from desktop_2fa import __version__
from desktop_2fa.app.config import GuiPreferences
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.vault_session import VaultSession
from desktop_2fa.app.vault_window import VaultWindow
from desktop_2fa.vault import Vault
from desktop_2fa.vault.models import TotpEntry, VaultData

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/screenshots/windows-v1"


def capture(directory: Path) -> dict[str, str]:
    app = QApplication.instance() or QApplication([])
    localization = Localization(
        app, GuiPreferences(directory / "gui.ini"), lambda: ["en"]
    )
    localization.restore()
    session = VaultSession()
    window = VaultWindow(localization, session)
    window.accounts.clock = lambda: 59
    # Even accidental Copy activation must never reach the system clipboard.
    window.accounts.clipboard = lambda code: True
    images: dict[str, str] = {}

    def save(name: str) -> None:
        app.processEvents()
        QTest.qWait(50)
        destination = OUTPUT / f"{name}.png"
        if not window.grab().save(str(destination), "PNG"):
            raise RuntimeError("Could not save synthetic GUI capture")
        images[destination.name] = hashlib.sha256(destination.read_bytes()).hexdigest()

    try:
        window.show()
        save("01-locked-en")
        window.show_form(Path("synthetic-vault.d2fa"), create=True)
        save("02-create-en")
        window.cancel_form()
        path = directory / "synthetic-vault.d2fa"
        password = "SYNTHETIC capture-only passphrase never used for real accounts 7926"
        vault = Vault(
            VaultData(
                entries=[
                    TotpEntry(
                        issuer=issuer,
                        account_name="demo@example.invalid",
                        secret=base64.b32encode(b"12345678901234567890").decode(),
                    )
                    for issuer in ("Synthetic mail", "Synthetic code hosting")
                ]
            )
        )
        vault.save(path, password, overwrite=False)
        session.unlock(path, password)
        deadline = time.monotonic() + 30
        while session.busy and time.monotonic() < deadline:
            QTest.qWait(10)
        if session.busy or session.vault is None:
            raise RuntimeError("Synthetic capture vault did not unlock")
        save("03-accounts-en")
        window.show_add_form()
        save("04-add-en")
        window.show_qr_form()
        save("05-qr-en")
        window.navigate(1)
        save("06-backups-en")
        window.begin_backup(restore=True)
        save("07-restore-en")
        window.navigate(2)
        save("08-settings-en")
        window.navigate(3)
        save("09-about-en")
        localization.apply("pl", persist=False)
        save("10-about-pl")
        window.navigate(0)
        save("11-accounts-pl")
    finally:
        window.close()
        deadline = time.monotonic() + 30
        while session.busy and time.monotonic() < deadline:
            QTest.qWait(10)
        app.processEvents()
        localization.close()
    return images


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="onboarding-captures-", dir=ROOT / "build"
    ) as temporary:
        directory = Path(temporary)
        with patch.object(Path, "home", return_value=directory):
            images = capture(directory)
    source_paths = [
        "src/desktop_2fa/app/window.py",
        "src/desktop_2fa/app/vault_window.py",
        "src/desktop_2fa/app/translations/en.qm",
        "src/desktop_2fa/app/translations/pl.qm",
        "scripts/capture_windows_onboarding.py",
    ]
    report = {
        "version": __version__,
        "pyside6": qt_binding_version,
        "method": "Qt widget grab; source execution",
        "qt_platform": os.environ["QT_QPA_PLATFORM"],
        "synthetic_data_only": True,
        "account_clock_unix_seconds": 59,
        "system_clipboard_used": False,
        "native_installed_acceptance": False,
        "images_sha256": images,
        "sources_sha256": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in source_paths
        },
    }
    (OUTPUT / "capture-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Saved {len(images)} synthetic GUI captures and a non-secret report.")


if __name__ == "__main__":
    main()
