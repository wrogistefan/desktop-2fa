"""The packaged EXE must declare DPI policy without gaining privileges."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location(
    "gui_windows_build", ROOT / "scripts/gui_windows_build.py"
)
assert spec is not None and spec.loader is not None
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_pyinstaller_preserves_reviewed_dpi_and_privilege_policy():
    winmanifest = pytest.importorskip("PyInstaller.utils.win32.winmanifest")
    original = (ROOT / "scripts/gui_windows.manifest").read_bytes()
    build.verify_windows_manifest(winmanifest.create_application_manifest(original))


@pytest.mark.parametrize(
    "old,new",
    [
        (b"PerMonitorV2", b"System"),
        (b"dpiAwareness", b"missingDpiAwareness"),
        (b"true/pm", b"false"),
        (b">true<", b">false<"),
        (b"asInvoker", b"requireAdministrator"),
        (b'uiAccess="false"', b'uiAccess="true"'),
    ],
)
def test_embedded_policy_regressions_fail_closed(old, new):
    original = (ROOT / "scripts/gui_windows.manifest").read_bytes()
    with pytest.raises(ValueError):
        build.verify_windows_manifest(original.replace(old, new))


def test_default_pyinstaller_manifest_is_insufficient():
    winmanifest = pytest.importorskip("PyInstaller.utils.win32.winmanifest")
    with pytest.raises(ValueError, match="DPI"):
        build.verify_windows_manifest(winmanifest.create_application_manifest())
