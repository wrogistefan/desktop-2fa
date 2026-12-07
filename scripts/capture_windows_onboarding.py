"""Capture real Qt widgets with temporary synthetic data, without OS clipboard I/O."""

import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "windows"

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


def capture(
    directory: Path,
    output: Path,
    *,
    store_size: bool = False,
    language: str | None = None,
) -> dict[str, str]:
    app = QApplication.instance() or QApplication([])
    if app.platformName() != "windows":
        raise RuntimeError("Capture requires the native Windows Qt platform")
    localization = Localization(
        app, GuiPreferences(directory / "gui.ini"), lambda: ["en"]
    )
    localization.restore()
    selected_language = language or "en"
    if language is not None:
        state = localization.apply(language, persist=False)
        if state.language != language or state.catalog_fallback:
            localization.close()
            raise RuntimeError("Requested translation catalog is unavailable")
    session = VaultSession()
    window = VaultWindow(localization, session)
    if store_size:
        window.resize(1366, 768)
    window.accounts.clock = lambda: 59
    # Even accidental Copy activation must never reach the system clipboard.
    window.accounts.clipboard = lambda code: True
    images: dict[str, str] = {}

    def save(name: str) -> None:
        app.processEvents()
        QTest.qWait(50)
        destination = output / f"{name}.png"
        if not window.grab().save(str(destination), "PNG"):
            raise RuntimeError("Could not save synthetic GUI capture")
        images[destination.name] = hashlib.sha256(destination.read_bytes()).hexdigest()

    try:
        window.show()
        save(f"01-locked-{selected_language}")
        window.show_form(Path("synthetic-vault.d2fa"), create=True)
        save(f"02-create-{selected_language}")
        window.cancel_form()
        vault = Vault(
            VaultData(
                entries=[
                    TotpEntry(
                        issuer=issuer,
                        account_name=account,
                        secret=base64.b32encode(b"12345678901234567890").decode(),
                    )
                    for issuer, account in (
                        ("Synthetic mail", "mail@example.invalid"),
                        ("Synthetic code hosting", "code@example.invalid"),
                    )
                ]
            )
        )
        # Render an unlocked fixture without starting KDF/I/O workers. These
        # captures illustrate forms, not successful password authentication.
        session.vault = vault
        session.path = directory / "synthetic-vault.d2fa"
        window.session_changed()
        save(f"03-accounts-{selected_language}")
        window.show_add_form()
        save(f"04-add-{selected_language}")
        window.show_qr_form()
        save(f"05-qr-{selected_language}")
        window.navigate(1)
        save(f"06-backups-{selected_language}")
        window.begin_backup(restore=True)
        save(f"07-restore-{selected_language}")
        window.navigate(2)
        save(f"08-settings-{selected_language}")
        window.navigate(3)
        save(f"09-about-{selected_language}")
        if language is None:
            localization.apply("pl", persist=False)
            save("10-about-pl")
            window.navigate(0)
            save("11-accounts-pl")
    finally:
        window.close()
        app.processEvents()
        localization.close()
    return images


def source_hashes() -> dict[str, str]:
    tracked = subprocess.run(
        ["git", "ls-files", "-z", "--", "src/desktop_2fa"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
    paths = [name for name in tracked.split("\0") if name]
    paths.append("scripts/capture_windows_onboarding.py")
    return {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in sorted(paths)
    }


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("Onboarding captures require Windows")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("build/windows-onboarding-captures")
    )
    parser.add_argument(
        "--store-size",
        action="store_true",
        help="Capture at 1366 x 768 for the desktop Store listing",
    )
    parser.add_argument(
        "--language",
        choices=("en", "pl", "de", "it", "ja"),
        help="Capture all nine views in one language; default retains legacy EN/PL views",
    )
    arguments = parser.parse_args()
    output = (ROOT / arguments.output).resolve()
    build = (ROOT / "build").resolve()
    if output == build or not output.is_relative_to(build):
        raise SystemExit("Choose a new output directory under build/")
    if output.exists():
        raise SystemExit("Output already exists; choose a fresh --output directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    sources = source_hashes()
    with tempfile.TemporaryDirectory(
        prefix="onboarding-stage-", dir=output.parent
    ) as temporary:
        directory = Path(temporary)
        staged = directory / "result"
        staged.mkdir()
        with patch.object(Path, "home", return_value=directory):
            images = capture(
                directory,
                staged,
                store_size=arguments.store_size,
                language=arguments.language,
            )
        if source_hashes() != sources:
            raise RuntimeError("Source files changed during capture; retry")
        report = {
            "version": __version__,
            "pyside6": qt_binding_version,
            "method": "Qt widget grab; source execution with in-memory vault fixture",
            "qt_platform": "windows",
            "synthetic_data_only": True,
            "account_clock_unix_seconds": 59,
            "system_clipboard_used": False,
            "native_installed_acceptance": False,
            "languages": [arguments.language] if arguments.language else ["en", "pl"],
            "images_sha256": images,
            "sources_sha256": sources,
        }
        (staged / "capture-report.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        # Windows rename refuses an existing destination, including a competing
        # run's completed output. Images and report become visible together.
        staged.rename(output)
    print(f"Saved {len(images)} synthetic GUI captures and report to {output}.")


if __name__ == "__main__":
    main()
