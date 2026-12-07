"""Acceptance bundles exclude extra files and preserve candidate provenance."""

import hashlib
import importlib.util
import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location(
    "msix_handoff", ROOT / "scripts/msix_handoff.py"
)
assert spec is not None and spec.loader is not None
handoff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handoff)


@pytest.fixture
def candidates(tmp_path, monkeypatch):
    state = {
        "source_commit": "a" * 40,
        "inputs_sha256": "b" * 64,
        "tracked_changes": False,
    }
    build = {**state, "version": "1.1.0"}
    for label, test_only in (("store", False), ("synthetic", True)):
        folder = tmp_path / label
        folder.mkdir()
        names = ("candidate.msix", "AppxManifest.xml", "payload-manifest.json")
        for name in names:
            (folder / name).write_bytes(b"explicitly synthetic build fixture")
        provenance = {
            "test_identity": test_only,
            "signed": False,
            "build": build,
            "files_sha256": {name: handoff.sha256(folder / name) for name in names},
        }
        (folder / "provenance.json").write_text(json.dumps(provenance))
        (folder / "SHA256SUMS.txt").write_text("synthetic fixture")
        (folder / "excluded-private.pfx").write_bytes(
            b"synthetic fake private file; not a key"
        )
    names = (
        "scripts/bootstrap_msix_tools.ps1",
        "scripts/test_msix_installed.ps1",
        "scripts/msix_wack_report.ps1",
        "pyproject.toml",
        "LICENSE",
        "NOTICE",
        "build/tooling/msix-download/sdk.nupkg",
        "packaging/msix/ACCEPTANCE.md",
    )
    for name in names:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic handoff fixture")
    monkeypatch.setattr(handoff, "source_state", lambda root: state)
    for name in ("synthetic-file.png", "synthetic-file.jpg", "synthetic-clipboard.png"):
        fixture = tmp_path / "tests/fixtures/release/windows-v1" / name
        fixture.parent.mkdir(parents=True, exist_ok=True)
        fixture.write_bytes(b"synthetic fixture bytes; not an actual image")
    monkeypatch.setattr(
        handoff,
        "SDK_HASH",
        handoff.sha256(tmp_path / "build/tooling/msix-download/sdk.nupkg"),
    )
    return tmp_path


def test_python_free_bundle_contains_exact_verified_files(candidates):
    output = handoff.bundle(candidates, candidates / "store", candidates / "synthetic")
    archive_path = next(output.glob("*.zip"))
    assert archive_path.with_suffix(".zip.sha256").read_text().split()[
        0
    ] == handoff.sha256(archive_path)
    with zipfile.ZipFile(archive_path) as archive:
        assert not any(name.endswith(".pfx") for name in archive.namelist())
        assert "README.md" in archive.namelist()
        record = json.loads(archive.read("HANDOFF.json"))
        assert record["acceptance_only"] is True and record["release_ready"] is False
        for name, digest in record["files_sha256"].items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest


@pytest.mark.parametrize(
    "problem", ["identity-mode", "source", "payload", "extra-file"]
)
def test_invalid_candidate_does_not_replace_old_handoff(candidates, problem):
    previous = candidates / "dist/msix-handoff/accepted"
    previous.mkdir(parents=True)
    (previous / "old.zip").write_bytes(b"old accepted fixture")
    folder = candidates / "synthetic"
    provenance = json.loads((folder / "provenance.json").read_text())
    if problem == "identity-mode":
        provenance["test_identity"] = False
    elif problem == "source":
        provenance["build"]["source_commit"] = "c" * 40
    elif problem == "payload":
        (folder / "candidate.msix").write_bytes(b"changed")
    else:
        provenance["files_sha256"]["excluded-private.pfx"] = handoff.sha256(
            folder / "excluded-private.pfx"
        )
    (folder / "provenance.json").write_text(json.dumps(provenance))
    with pytest.raises(ValueError):
        handoff.bundle(candidates, candidates / "store", folder)
    assert list(previous.parent.iterdir()) == [previous]
    assert (previous / "old.zip").read_bytes() == b"old accepted fixture"
