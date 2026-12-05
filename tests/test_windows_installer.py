"""Synthetic installer inputs; never access user vaults or install an app."""

import hashlib
import importlib.util
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "windows_installer",
    Path(__file__).resolve().parents[1] / "scripts/windows_installer.py",
)
assert spec is not None and spec.loader is not None
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


def prepare(root):
    folder = root / "dist/windows/Desktop2FA"
    folder.mkdir(parents=True)
    data = b"SYNTHETIC executable, not runnable"
    (folder / "Desktop2FA.exe").write_bytes(data)
    manifest = {
        "installation_guard_protocol": 1,
        "build": {
            "product": "Desktop-2FA",
            "version": "0.11.0",
            "tracked_changes": False,
        },
        "files_sha256": {"Desktop2FA.exe": hashlib.sha256(data).hexdigest()},
    }
    return folder, manifest


def write_manifest(folder, manifest):
    (folder.parent / "Desktop2FA-manifest.json").write_text(json.dumps(manifest))


def test_only_manifest_files_are_packaged(tmp_path):
    folder, manifest = prepare(tmp_path)
    (folder / "unexpected.d2fa").write_bytes(b"SYNTHETIC untracked data")
    write_manifest(folder, manifest)
    installer.stage_payload(tmp_path)
    work = tmp_path / "build/windows-installer"
    assert (work / "payload/Desktop2FA.exe").read_bytes() == (
        folder / "Desktop2FA.exe"
    ).read_bytes()
    assert "unexpected" not in (work / "files.iss").read_text(encoding="utf-8-sig")
    assert not (work / "payload/unexpected.d2fa").exists()


@pytest.mark.parametrize(
    "name",
    ["../escape", "/absolute", "C:/drive", "a\\b", 'a"b', "a;Flags", "{app}/file"],
)
def test_unsafe_inventory_path_invalidates_compiler_inputs(tmp_path, name):
    folder, manifest = prepare(tmp_path)
    write_manifest(folder, manifest)
    installer.stage_payload(tmp_path)
    manifest["files_sha256"][name] = "0" * 64
    write_manifest(folder, manifest)
    with pytest.raises(ValueError):
        installer.stage_payload(tmp_path)
    assert not (tmp_path / "build/windows-installer/inputs.iss").exists()


def test_changed_payload_cannot_reuse_previous_compiler_inputs(tmp_path):
    folder, manifest = prepare(tmp_path)
    write_manifest(folder, manifest)
    installer.stage_payload(tmp_path)
    (folder / "Desktop2FA.exe").write_bytes(b"SYNTHETIC tampered executable")
    with pytest.raises(ValueError, match="hash mismatch"):
        installer.stage_payload(tmp_path)
    assert not (tmp_path / "build/windows-installer/inputs.iss").exists()


def test_old_payload_without_guard_protocol_is_rejected(tmp_path):
    folder, manifest = prepare(tmp_path)
    write_manifest(folder, manifest)
    installer.stage_payload(tmp_path)
    manifest.pop("installation_guard_protocol")
    write_manifest(folder, manifest)
    with pytest.raises(ValueError, match="verified committed"):
        installer.stage_payload(tmp_path)
    assert not (tmp_path / "build/windows-installer/inputs.iss").exists()


@pytest.mark.parametrize(
    "field,value",
    [("tracked_changes", True), ("version", "1.0rc1"), ("product", "Other")],
)
def test_unverified_build_is_rejected(tmp_path, field, value):
    folder, manifest = prepare(tmp_path)
    manifest["build"][field] = value
    write_manifest(folder, manifest)
    with pytest.raises(ValueError, match="verified committed"):
        installer.stage_payload(tmp_path)


def prepare_bundle(root):
    folder, manifest = prepare(root)
    write_manifest(folder, manifest)
    scripts = root / "scripts"
    scripts.mkdir()
    script = b"SYNTHETIC installer specification"
    (scripts / "windows_installer.iss").write_bytes(script)
    (scripts / "test_windows_installer_lifecycle.ps1").write_bytes(
        b"# SYNTHETIC runner"
    )
    manifest_hash = hashlib.sha256(
        (folder.parent / "Desktop2FA-manifest.json").read_bytes()
    ).hexdigest()
    for revision in (1, 2):
        name = f"Desktop2FA-LIFECYCLE-TEST-0.11.0.{revision}.exe"
        data = f"SYNTHETIC installer revision {revision}".encode()
        (folder.parent / name).write_bytes(data)
        evidence = {
            "lifecycle_test_only": True,
            "installer_version": f"0.11.0.{revision}",
            "product_version": "0.11.0",
            "installer_sha256": hashlib.sha256(data).hexdigest(),
            "payload_manifest_sha256": manifest_hash,
            "installer_script_sha256": hashlib.sha256(script).hexdigest(),
        }
        (folder.parent / (name + ".json")).write_text(json.dumps(evidence))
    return folder.parent


def test_bundle_delivers_verified_fixtures_and_python_free_runner(tmp_path):
    prepare_bundle(tmp_path)
    archive = installer.bundle_lifecycle_tests(tmp_path)
    with zipfile.ZipFile(archive) as bundle:
        names = set(bundle.namelist())
        assert "Start-Tests.cmd" in names
        assert "test_windows_installer_lifecycle.ps1" in names
        launcher = bundle.read("Start-Tests.cmd").decode("ascii")
        assert (
            'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0test_windows_installer_lifecycle.ps1"'
            in launcher
        )
        assert 'set "testExitCode=%ERRORLEVEL%"' in launcher
        assert "exit /b %testExitCode%" in launcher
        metadata = json.loads(bundle.read("lifecycle-bundle.json"))
        assert metadata["test_only"] is True
        assert len(metadata["packages"]) == 2
        for entry in metadata["packages"]:
            assert (
                hashlib.sha256(bundle.read(entry["name"])).hexdigest()
                == entry["sha256"]
            )


@pytest.mark.parametrize("changed", ["installer", "specification"])
def test_bundle_rejects_changed_inputs_without_replacing_previous_bundle(
    tmp_path, changed
):
    folder = prepare_bundle(tmp_path)
    archive = installer.bundle_lifecycle_tests(tmp_path)
    before = archive.read_bytes()
    path = (
        folder / "Desktop2FA-LIFECYCLE-TEST-0.11.0.2.exe"
        if changed == "installer"
        else tmp_path / "scripts/windows_installer.iss"
    )
    path.write_bytes(b"SYNTHETIC changed input")
    with pytest.raises(ValueError, match="evidence"):
        installer.bundle_lifecycle_tests(tmp_path)
    assert archive.read_bytes() == before


def test_bundle_carries_distinct_application_versions_and_inventories(tmp_path):
    prepare_bundle(tmp_path)
    upgrade = tmp_path / "isolated-upgrade"
    folder = prepare_bundle(upgrade)
    manifest_path = folder / "Desktop2FA-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["build"]["version"] = "0.11.1"
    changed_hash = hashlib.sha256(b"SYNTHETIC changed application").hexdigest()
    manifest["files_sha256"]["Desktop2FA.exe"] = changed_hash
    manifest_path.write_text(json.dumps(manifest))
    old_name = "Desktop2FA-LIFECYCLE-TEST-0.11.0.2.exe"
    new_name = "Desktop2FA-LIFECYCLE-TEST-0.11.1.2.exe"
    (folder / old_name).rename(folder / new_name)
    evidence = json.loads((folder / (old_name + ".json")).read_text())
    evidence.update(
        installer_version="0.11.1.2",
        product_version="0.11.1",
        payload_manifest_sha256=hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
    )
    (folder / (new_name + ".json")).write_text(json.dumps(evidence))
    with zipfile.ZipFile(installer.bundle_lifecycle_tests(tmp_path, upgrade)) as bundle:
        metadata = json.loads(bundle.read("lifecycle-bundle.json"))
        first, second = metadata["packages"]
        assert first["product_version"] == "0.11.0"
        assert second["product_version"] == "0.11.1"
        assert second["files_sha256"]["Desktop2FA.exe"] == changed_hash
        assert first["files_sha256"] != second["files_sha256"]
        assert b" -Interactive " in bundle.read("Start-Upgrade-Check.cmd")


def test_interrupted_bundle_write_preserves_previous_archive(tmp_path, monkeypatch):
    prepare_bundle(tmp_path)
    archive = installer.bundle_lifecycle_tests(tmp_path)
    before = archive.read_bytes()

    def fail_write(*args, **kwargs):
        raise OSError("SYNTHETIC ZIP write failure")

    monkeypatch.setattr(zipfile.ZipFile, "writestr", fail_write)
    with pytest.raises(OSError, match="SYNTHETIC"):
        installer.bundle_lifecycle_tests(tmp_path)
    assert archive.read_bytes() == before
    assert not list(archive.parent.glob("*.zip.tmp"))


@pytest.mark.skipif(sys.platform != "win32", reason="Windows build wrapper")
def test_failed_build_invalidates_outputs_and_preserves_approved_preview(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts/build_windows_installer.ps1"
    (tmp_path / "pyproject.toml").write_text("# SYNTHETIC build root")
    output = tmp_path / "dist/windows"
    output.mkdir(parents=True)
    stale = output / "Desktop2FA-0.11.0-win11-x64-setup.exe"
    evidence = output / (stale.name + ".json")
    approved = output / "Desktop2FA-0.11.0-win11-x64-approved-preview.exe"
    for path in (stale, evidence, approved):
        path.write_bytes(b"SYNTHETIC artifact")
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            "-Compiler",
            "missing-compiler.exe",
        ],
        cwd=tmp_path,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=60,
    )
    assert result.returncode != 0
    assert not stale.exists() and not evidence.exists()
    assert approved.read_bytes() == b"SYNTHETIC artifact"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows build lock")
def test_overlapping_build_fails_before_invalidating_active_build(tmp_path):
    import base64

    script = Path(__file__).resolve().parents[1] / "scripts/build_windows_installer.ps1"
    (tmp_path / "pyproject.toml").write_text("# SYNTHETIC build root")
    (tmp_path / "build").mkdir()
    output = tmp_path / "dist/windows"
    output.mkdir(parents=True)
    active = output / "Desktop2FA-0.11.0-win11-x64-setup.exe"
    active.write_bytes(b"SYNTHETIC active build")
    code = (
        "$lock = [IO.File]::Open((Join-Path (Get-Location) 'build/windows-installer.lock'), 'OpenOrCreate', 'ReadWrite', 'None'); "
        "try { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File '"
        + str(script).replace("'", "''")
        + "' -Compiler missing.exe; if ($LASTEXITCODE -eq 0) { exit 3 } } finally { $lock.Dispose() }; exit 0"
    )
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-EncodedCommand",
            base64.b64encode(code.encode("utf-16-le")).decode("ascii"),
        ],
        cwd=tmp_path,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=60,
    )
    assert result.returncode == 0
    assert active.read_bytes() == b"SYNTHETIC active build"
