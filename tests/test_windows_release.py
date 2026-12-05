"""Candidate provenance and rejection gates use public synthetic files only."""

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from scripts.windows_release import candidate, sha256


def prepare(root):
    folder = root / "dist/windows"
    (folder / "Desktop2FA").mkdir(parents=True)
    (folder / "Desktop2FA/Desktop2FA.exe").write_bytes(b"SYNTHETIC executable")
    script = root / "scripts/windows_installer.iss"
    script.parent.mkdir()
    script.write_bytes(b"SYNTHETIC installer specification")
    manifest = {
        "build": {
            "version": "0.11.0",
            "source_commit": "a" * 40,
            "tracked_changes": False,
        },
        "files_sha256": {
            "Desktop2FA.exe": sha256(folder / "Desktop2FA/Desktop2FA.exe")
        },
    }
    (folder / "Desktop2FA-manifest.json").write_text(json.dumps(manifest))
    setup = folder / "Desktop2FA-0.11.0-win11-x64-setup.exe"
    setup.write_bytes(b"SYNTHETIC installer")
    compiler = root / "build/tooling/InnoSetup/ISCC.exe"
    compiler.parent.mkdir(parents=True)
    compiler.write_bytes(b"SYNTHETIC compiler")
    (folder / (setup.name + ".json")).write_text(
        json.dumps(
            {
                "compiler": "7.1.1",
                "compiler_sha256": sha256(compiler),
                "installer_sha256": sha256(setup),
                "payload_manifest_sha256": sha256(folder / "Desktop2FA-manifest.json"),
                "payload_source_commit": "a" * 40,
                "installer_version": "0.11.0",
                "product_version": "0.11.0",
                "lifecycle_test_only": False,
                "installer_script_sha256": sha256(script),
                "signed": False,
            }
        )
    )
    smoke = root / "build/windows-executable/smoke-report.json"
    smoke.parent.mkdir(parents=True)
    smoke.write_text(
        json.dumps(
            {
                "version": "0.11.0",
                "languages": 5,
                "image_formats": 2,
                "installed_site_packages": False,
                "synthetic_vault_roundtrip": True,
                "wrong_password_preserves_file": True,
                "locked_startup_and_manual_lock": True,
            }
        )
    )
    installed = root / "build/windows-installer/installed-smoke.json"
    installed.parent.mkdir(parents=True)
    installed.write_text(
        json.dumps(
            {
                "version": "0.11.0",
                "installed_inventory": True,
                "exe_window": True,
                "running_app_guards": True,
                "same_version_repair": True,
                "uninstall_preserves_unknown_file": True,
            }
        )
    )
    return manifest, {"checkout_sha": "a" * 40, "run_id": "123", "run_attempt": "1"}


def test_candidate_carries_only_verified_inputs_and_matching_checksums(tmp_path):
    manifest, run = prepare(tmp_path)
    evidence_path = tmp_path / "dist/windows/Desktop2FA-0.11.0-win11-x64-setup.exe.json"
    evidence = json.loads(evidence_path.read_text())
    for key in evidence:
        if key.endswith("_sha256"):
            evidence[key] = evidence[key].upper()
    evidence_path.write_text(json.dumps(evidence), encoding="utf-8-sig")
    (tmp_path / "dist/windows/UNRELATED-synthetic.txt").write_text(
        "SYNTHETIC ignored file"
    )
    archive_path = candidate(tmp_path, manifest, run)
    assert archive_path.name == "Desktop2FA-0.11.0-win11-x64-candidate.zip"
    assert archive_path.with_suffix(".zip.sha256").read_text() == (
        f"{sha256(archive_path)}  {archive_path.name}\n"
    )
    with zipfile.ZipFile(archive_path) as archive:
        provenance = json.loads(archive.read("provenance.json"))
        assert provenance["candidate_only"] is True and provenance["signed"] is False
        assert provenance["ci"] == run
        assert provenance["build"] == manifest["build"]
        assert set(archive.namelist()) == set(provenance["files_sha256"]) | {
            "provenance.json"
        }
        assert set(archive.namelist()) == {
            "Desktop2FA-0.11.0-win11-x64-setup.exe",
            "Desktop2FA-0.11.0-win11-x64-setup.exe.json",
            "Desktop2FA-manifest.json",
            "smoke-report.json",
            "installed-smoke.json",
            "provenance.json",
        } | {"Desktop2FA/" + name for name in manifest["files_sha256"]}
        assert not any("UNRELATED" in name for name in archive.namelist())
        for name, digest in provenance["files_sha256"].items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest


@pytest.mark.parametrize(
    "changed",
    [
        "setup",
        "payload",
        "specification",
        "revision",
        "packaged-smoke",
        "installed-smoke",
    ],
)
def test_failed_validation_preserves_previous_candidate(tmp_path, changed):
    manifest, run = prepare(tmp_path)
    archive = candidate(tmp_path, manifest, run)
    before = archive.read_bytes()
    paths = {
        "setup": "dist/windows/Desktop2FA-0.11.0-win11-x64-setup.exe",
        "payload": "dist/windows/Desktop2FA/Desktop2FA.exe",
        "specification": "scripts/windows_installer.iss",
    }
    if changed in paths:
        (tmp_path / paths[changed]).write_bytes(b"SYNTHETIC changed bytes")
    elif changed == "revision":
        run["checkout_sha"] = "b" * 40
    else:
        path = tmp_path / (
            "build/windows-executable/smoke-report.json"
            if changed == "packaged-smoke"
            else "build/windows-installer/installed-smoke.json"
        )
        path.write_text('{"version": "0.11.0"}')
    with pytest.raises(ValueError):
        candidate(tmp_path, manifest, run)
    assert archive.read_bytes() == before


def test_interrupted_candidate_write_preserves_previous_archive(tmp_path, monkeypatch):
    manifest, run = prepare(tmp_path)
    archive = candidate(tmp_path, manifest, run)
    before = archive.read_bytes()
    before_checksum = archive.with_suffix(".zip.sha256").read_bytes()
    run["run_attempt"] = "2"

    def fail(*args, **kwargs):
        raise OSError("SYNTHETIC ZIP I/O failure")

    monkeypatch.setattr(zipfile.ZipFile, "writestr", fail)
    with pytest.raises(OSError, match="SYNTHETIC"):
        candidate(tmp_path, manifest, run)
    assert archive.read_bytes() == before
    assert archive.with_suffix(".zip.sha256").read_bytes() == before_checksum
    assert not (archive.parent.parent / "123-2").exists()
    assert not list(archive.parent.parent.glob(".candidate-*"))


def test_checksum_write_failure_preserves_previous_pair(tmp_path, monkeypatch):
    from pathlib import Path

    manifest, run = prepare(tmp_path)
    archive = candidate(tmp_path, manifest, run)
    before = archive.read_bytes(), archive.with_suffix(".zip.sha256").read_bytes()
    run["run_attempt"] = "2"
    original = Path.write_text

    def fail_checksum(path, *args, **kwargs):
        if path.name.endswith(".zip.sha256"):
            raise OSError("SYNTHETIC checksum I/O failure")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", fail_checksum)
    with pytest.raises(OSError, match="SYNTHETIC"):
        candidate(tmp_path, manifest, run)
    assert (
        archive.read_bytes(),
        archive.with_suffix(".zip.sha256").read_bytes(),
    ) == before
    assert not (archive.parent.parent / "123-2").exists()
    assert not list(archive.parent.parent.glob(".candidate-*"))


def test_rerun_retains_distinct_pairs_and_never_overwrites_an_attempt(tmp_path):
    manifest, run = prepare(tmp_path)
    first = candidate(tmp_path, manifest, run)
    before = first.read_bytes(), first.with_suffix(".zip.sha256").read_bytes()
    run["run_attempt"] = "2"
    second = candidate(tmp_path, manifest, run)
    assert first.parent != second.parent
    assert (first.read_bytes(), first.with_suffix(".zip.sha256").read_bytes()) == before
    assert second.exists() and second.with_suffix(".zip.sha256").exists()
    with pytest.raises(FileExistsError, match="already committed"):
        candidate(tmp_path, manifest, run)


def test_cli_reports_corrupt_evidence_without_a_traceback(tmp_path, monkeypatch):
    event = tmp_path / "synthetic-event.json"
    event.write_text("SYNTHETIC invalid JSON")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    script = Path(__file__).resolve().parents[1] / "scripts/windows_release.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode != 0
    assert "Windows candidate validation failed:" in result.stderr
    assert "Traceback" not in result.stderr
