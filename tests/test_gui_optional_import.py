"""Preserve historical app-module imports without installing the GUI extra."""

import subprocess
import sys
from pathlib import Path


def test_legacy_app_config_import_does_not_require_qt():
    code = """
import importlib.abc
import sys
sys.path.insert(0, sys.argv[1])
class BlockQt(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'PySide6' or fullname.startswith('PySide6.'):
            raise ModuleNotFoundError('GUI dependency deliberately unavailable')
sys.meta_path.insert(0, BlockQt())
from desktop_2fa.app import config, main, clipboard
from desktop_2fa.app.language import resolve_language
assert config.GuiPreferences().path is None
assert resolve_language('auto', ['ja-JP']) == 'ja'
assert not any(name.startswith('PySide6') for name in sys.modules)
"""
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            code,
            str(Path(__file__).resolve().parents[1] / "src"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
