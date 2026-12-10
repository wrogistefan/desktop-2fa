"""Exercise copied frozen payloads without checkout imports or installed packages.

This supplements, and does not replace, clean-Windows testing of the actual EXE.
Only temporary synthetic vaults/images/preferences are used.
"""

import argparse
import importlib.util
import json
import marshal
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CHILD = r"""
import json, os, sys, tempfile
from pathlib import Path
internal = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(internal))
assert not any('site-packages' in p.lower() for p in sys.path)
dll_handles = [os.add_dll_directory(str(path)) for path in
              (internal, internal / 'PySide6', internal / 'shiboken6', internal / 'zxing_cpp.libs')
              if path.is_dir()]
os.environ['QT_QPA_PLATFORM'] = 'windows'
os.environ['QT_PLUGIN_PATH'] = str(internal / 'PySide6/plugins')
import zxingcpp
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from desktop_2fa.app.config import GuiPreferences
from desktop_2fa.app.localization import Localization
from desktop_2fa.app.vault_window import VaultWindow
from desktop_2fa.app.about import legal_text, PRODUCT_VERSION
from desktop_2fa.app.branding import application_icon
from desktop_2fa.app.qr_import import decode_image, read_image
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import InvalidPassword
from desktop_2fa.totp.generator import generate
for module in (zxingcpp, sys.modules['PySide6.QtCore'], sys.modules['cryptography']):
    assert Path(module.__file__).resolve().is_relative_to(internal)
app = QApplication([])
with tempfile.TemporaryDirectory(prefix='synthetic-', dir=internal.parent) as temp:
    temp = Path(temp)
    localization = Localization(app, GuiPreferences(temp / 'gui.ini'), lambda: ['en'])
    localization.restore()
    window = VaultWindow(localization)
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.show()
    app.processEvents()
    assert window.session.vault is None
    assert not application_icon().isNull() and not window.windowIcon().isNull()
    for language in ('en', 'pl', 'de', 'it', 'ja'):
        localization.apply(language)
        app.processEvents()
        assert localization.state.language == language
    assert 'Apache License' in legal_text() and 'NOTICE' in legal_text()
    key = 'GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ'
    assert generate(key, timestamp=59, digits=8) == '94287082'
    uri = 'otpauth://totp/Synthetic:package?secret=' + key + '&issuer=Synthetic'
    pixels = memoryview(zxingcpp.create_barcode(uri, zxingcpp.BarcodeFormat.QRCode).to_image(scale=5))
    height, width = pixels.shape
    image = QImage(bytes(pixels), width, height, width, QImage.Format.Format_Grayscale8).copy()
    for suffix in ('png', 'jpg'):
        path = temp / ('synthetic.' + suffix)
        assert image.save(str(path))
        assert decode_image(read_image(path))['secret'] == key
    vault_path = temp / 'synthetic.d2fa'
    password = 'SYNTHETIC build smoke passphrase 593817'
    vault = Vault()
    vault.add_entry('package', 'Synthetic', key)
    vault.save(vault_path, password, overwrite=False)
    before = vault_path.read_bytes()
    try:
        Vault.load(vault_path, 'SYNTHETIC incorrect password')
        raise AssertionError('Incorrect password was accepted')
    except InvalidPassword:
        pass
    assert vault_path.read_bytes() == before
    restored = Vault.load(vault_path, password)
    assert len(restored.entries) == 1
    window.session.vault, window.session.path = restored, vault_path
    window.session.changed.emit()
    assert window.accounts.rows
    window.lock_session()
    assert window.session.vault is None and not window.accounts.rows
    window.close()
    app.processEvents()
    localization.close()
    if len(sys.argv) > 2:
        from desktop_2fa.transfer.availability import load_installed
        import runpy
        # desktop_2fa was imported from the copied payload above. Its package
        # path must remain there even when developer-only peer tools bootstrap.
        tooling = Path(sys.argv[2])
        sys.path.insert(0, str(tooling))
        gate = runpy.run_path(str(tooling / 'check_qt.py'))
        library = load_installed()
        import asyncio
        from desktop_2fa.transfer.discovery import Advertisement
        from desktop_2fa.transfer.transport import Listener
        async def loopback_discovery():
            async with await Listener.listen('127.0.0.1') as listener:
                advertisement = await Advertisement.publish(listener.endpoint, '1' * 32)
                await advertisement.aclose()
        asyncio.run(loopback_discovery())
        for scenario in ('saved', 'declined', 'locked', 'storage-error', 'bad-version', 'corrupt', 'lost-result', 'unknown-retry'):
            gate['check'](app, library, temp, scenario)
        gate['check'](app, library, temp, 'saved', temporary=True, count=50)
        for name, module in tuple(sys.modules.items()):
            if name == 'desktop_2fa' or name.startswith('desktop_2fa.'):
                origin = getattr(module, '__file__', None)
                locations = (origin,) if origin else tuple(getattr(module, '__path__', ()))
                assert locations and all(Path(p).resolve().is_relative_to(internal) for p in locations), 'Application imported outside payload'
        assert not any('site-packages' in p.lower() for p in sys.path)
print(json.dumps({'version': PRODUCT_VERSION, 'languages': 5, 'image_formats': 2,
                  'synthetic_vault_roundtrip': True, 'wrong_password_preserves_file': True,
                  'locked_startup_and_manual_lock': True, 'installed_site_packages': False,
                  'native_watch_transfer_scenarios': 9 if len(sys.argv) > 2 else 0}))
"""


def module_output(internal: Path, name: str, package: bool) -> Path:
    if not name or not all(part.isidentifier() for part in name.split(".")):
        raise ValueError("Non-canonical archive module name")
    module = internal.joinpath(*name.split("."))
    path = module / "__init__.pyc" if package else module.with_suffix(".pyc")
    path = path.resolve()
    if not path.is_relative_to(internal.resolve()):
        raise ValueError("Archive module escapes copied payload")
    return path


def main() -> None:
    from PyInstaller.archive.readers import CArchiveReader

    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--payload", type=Path, default=root / "dist/windows/Desktop2FA"
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=root / "build/windows-executable/smoke-report.json",
    )
    parser.add_argument("--transfer", action="store_true")
    args = parser.parse_args()
    source = args.payload.resolve()
    archive = CArchiveReader(str(source / "Desktop2FA.exe")).open_embedded_archive(
        "PYZ.pyz"
    )
    temporary_parent = (root / "build").resolve()
    with tempfile.TemporaryDirectory(
        prefix="Próba_日本語_", dir=temporary_parent
    ) as temporary:
        destination = Path(temporary).resolve()
        if not destination.is_relative_to(temporary_parent):
            raise ValueError(
                "Smoke directory must stay inside workspace build directory"
            )
        internal = destination / "Desktop2FA/_internal"
        shutil.copytree(source / "_internal", internal)
        for name, (kind, *_rest) in archive.toc.items():
            code = archive.extract(name)
            if code is None:
                continue
            path = module_output(internal, name, kind == 1)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(
                importlib.util.MAGIC_NUMBER + b"\x00" * 12 + marshal.dumps(code)
            )
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-c",
                CHILD,
                str(internal),
                *([str(root / "native/tools")] if args.transfer else []),
            ],
            cwd=destination,
            capture_output=True,
            text=True,
            timeout=240,
        )
        if result.returncode:
            raise RuntimeError(
                "Isolated packaged payload test failed:\n" + result.stderr
            )
        report = json.loads(result.stdout)
        args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report))


if __name__ == "__main__":
    main()
