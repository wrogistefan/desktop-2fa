"""Build provenance and packaging-policy tests; no user vaults or build execution."""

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
        "desktop_2fa.ui_textual.transfer_screen",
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
        "desktop_2fa.transfer.stream",
        "zeroconf",
        "ifaddr",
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
    build.check_native_file("_internal/approved/plugins/__init__.pyd")
    build.check_native_file("_internal/PySide6/plugins/platforms/qwindows.dll")


@pytest.mark.parametrize(
    "path",
    [
        "_internal/PySide6/QtNetwork.pyd",
        "_internal/pyside6/qtnetwork.abi3.pyd",
        "_internal/mypy/plugins/__init__.cp313-win_amd64.pyd",
    ],
)
def test_compiled_extensions_cannot_bypass_module_policy(path):
    with pytest.raises(ValueError, match="compiled Python"):
        build.check_native_file(path)


def test_code_comparison_includes_exception_handler_coverage():
    code = compile(
        "try:\n    x = 1\nexcept Exception:\n    x = 2\n", "synthetic.py", "exec"
    )
    changed = code.replace(co_exceptiontable=b"")
    assert code.co_code == changed.co_code
    assert build.code_fingerprint(code) != build.code_fingerprint(changed)


def test_failed_manifest_publication_leaves_no_old_or_partial_claim(
    tmp_path, monkeypatch
):
    import json

    path = tmp_path / "dist/windows/Desktop2FA-manifest.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"old":true}')
    build.invalidate_manifest(tmp_path)
    assert not path.exists()

    def fail_dump(*args, **kwargs):
        raise OSError("SYNTHETIC output failure")

    with monkeypatch.context() as patch:
        patch.setattr(build.json, "dump", fail_dump)
        with pytest.raises(OSError):
            build.write_manifest(path, {"current": True})
    assert not path.exists() and not list(path.parent.glob(".manifest-*.tmp"))
    build.write_manifest(path, {"current": True})
    assert json.loads(path.read_text()) == {"current": True}


@pytest.mark.parametrize(
    "name",
    ["..\\escape", "../escape", "C:escape", "desktop_2fa...escape", "/absolute", ""],
)
def test_archive_module_cannot_escape_temporary_payload(tmp_path, name):
    smoke_spec = importlib.util.spec_from_file_location(
        "gui_windows_smoke", ROOT / "scripts/gui_windows_smoke.py"
    )
    smoke = importlib.util.module_from_spec(smoke_spec)
    smoke_spec.loader.exec_module(smoke)
    with pytest.raises(ValueError):
        smoke.module_output(tmp_path, name, False)
    assert not list(tmp_path.iterdir())


def test_source_provenance_detects_live_tracked_changes(tmp_path):
    import subprocess

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "src").mkdir()
    source = tmp_path / "src/synthetic.py"
    source.write_text("value = 1\n")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Synthetic",
            "-c",
            "user.email=synthetic@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-qm",
            "synthetic baseline",
        ],
        cwd=tmp_path,
        check=True,
    )
    before = build.source_state(tmp_path)
    source.write_text("value = 2\n")
    after = build.source_state(tmp_path)
    assert not before["tracked_changes"] and after["tracked_changes"]
    assert before["source_commit"] == after["source_commit"]
    assert before["inputs_sha256"] != after["inputs_sha256"]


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
