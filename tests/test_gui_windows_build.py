"""Build provenance and packaging-policy tests; no user vaults or build execution."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "gui_windows_build", ROOT / "scripts/gui_windows_build.py"
)
assert spec is not None and spec.loader is not None
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_source_and_project_versions_agree():
    assert build.project_version(ROOT)


@pytest.mark.parametrize(
    "runtime,project",
    [("1.0.0", "0.11.0"), ("0.11.0rc1", "0.11.0rc1"), ("65536.0.0", "65536.0.0")],
)
def test_invalid_or_mismatched_versions_stop_build(tmp_path, runtime, project):
    (tmp_path / "src/desktop_2fa").mkdir(parents=True)
    (tmp_path / "src/desktop_2fa/__init__.py").write_text(
        f'__version__ = "{runtime}"\n'
    )
    (tmp_path / "pyproject.toml").write_text(f'[project]\nversion = "{project}"\n')
    with pytest.raises(ValueError):
        build.project_version(tmp_path)


def test_frozen_code_comparison_ignores_path_but_detects_nested_code_changes():
    source = "def outer():\n    return lambda: 1\n"
    original = compile(source, "source-checkout.py", "exec")
    frozen = compile(source, "bundled-path.py", "exec")
    changed = compile(
        source.replace("lambda: 1", "lambda: 2"), "source-checkout.py", "exec"
    )
    assert build.code_fingerprint(original) == build.code_fingerprint(frozen)
    assert build.code_fingerprint(original) != build.code_fingerprint(changed)


def test_qt_catalog_filter_preserves_app_catalogs_and_supported_native_dialogs():
    assert build.keep_qt_data("desktop_2fa/app/translations/ja.qm")
    assert build.keep_qt_data("PySide6/translations/qtbase_ja.qm")
    assert not build.keep_qt_data("PySide6/translations/qt_help_ja.qm")
    assert not build.keep_qt_data("PySide6/translations/qtbase_fr.qm")


@pytest.mark.parametrize(
    "name",
    [
        "desktop_2fa.transfer.stream",
        "mypy.plugins",
        "PySide6.QtNetwork",
        "PySide6.QtWebEngineCore",
        "PySide6.QtQmlModels",
    ],
)
def test_unwanted_runtime_modules_are_rejected(name):
    assert build.forbidden_module(name)


@pytest.mark.parametrize(
    "name",
    [
        "desktop_2fa.app.vault_window",
        "cffi",
        "cryptography",
        "socket",
        "PySide6.QtCore",
        "PySide6.support",
    ],
)
def test_existing_core_and_standard_library_are_not_mistaken_for_product_networking(
    name,
):
    assert not build.forbidden_module(name)


@pytest.mark.parametrize(
    "path",
    [
        "_internal/PySide6/Qt6Network.dll",
        "_internal/PySide6/plugins/generic/qtvirtualkeyboardplugin.dll",
        "_internal\\PySide6\\plugins\\platforms\\qoffscreen.dll",
    ],
)
def test_unwanted_native_dependencies_are_rejected(path):
    with pytest.raises(ValueError):
        build.check_native_file(path)


def test_native_plugin_check_does_not_match_unrelated_plugin_directories():
    build.check_native_file("_internal/mypy/plugins/__init__.pyd")
    build.check_native_file("_internal/PySide6/plugins/platforms/qwindows.dll")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows build preflight")
def test_dependency_mismatch_stops_before_writing_build_metadata(tmp_path, monkeypatch):
    pinned = dict(
        line.split("==")
        for line in (ROOT / "scripts/gui-windows-requirements.txt")
        .read_text()
        .splitlines()
        if line and not line.startswith("#")
    )

    def wrong_version(name):
        return "0.0.0" if name == "pyinstaller" else pinned[name]

    monkeypatch.setattr(build.importlib.metadata, "version", wrong_version)
    work = tmp_path / "new-build"
    with pytest.raises(ValueError, match="dependency mismatch"):
        build.prepare(ROOT, work)
    assert not work.exists()
