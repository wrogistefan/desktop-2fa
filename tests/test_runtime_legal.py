"""Fail-closed legal-material boundaries; all fixtures are synthetic."""

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import runtime_legal as legal
from import_qt_legal import import_notices


def test_real_reviewed_materials_match_checkout():
    assert legal.REQUIRED <= legal.materials(Path(__file__).resolve().parents[1]).keys()


@pytest.fixture
def fixture_root(tmp_path, monkeypatch):
    folder = tmp_path / "packaging/legal/runtime"
    folder.mkdir(parents=True)
    requirements = tmp_path / "scripts/gui-windows-requirements.txt"
    requirements.parent.mkdir()
    requirements.write_text("synthetic==1.0\n")
    files = {}
    for name in legal.REQUIRED:
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"Synthetic legal fixture\n")
        files[name] = legal.sha256(target)
    (folder / "manifest.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "python": "3.13.11",
                "requirements_sha256": hashlib.sha256(
                    requirements.read_text(encoding="utf-8").encode("utf-8")
                ).hexdigest(),
                "files_sha256": files,
            }
        )
    )
    source = tmp_path / "build/license-sources/synthetic.tar.xz"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"Synthetic source archive fixture")
    monkeypatch.setattr(
        legal,
        "SOURCES",
        {"synthetic": (source.name, legal.sha256(source), "https://example.invalid/")},
    )
    return tmp_path


def test_missing_or_changed_license_is_not_silently_accepted(fixture_root):
    root = fixture_root
    name = "upstream/qtbase/LICENSES/LGPL-3.0-only.txt"
    target = root / "packaging/legal/runtime" / name
    assert name in legal.materials(root)
    target.write_bytes(b"Changed")
    with pytest.raises(ValueError, match="reviewed bytes"):
        legal.materials(root)
    target.unlink()
    with pytest.raises(OSError):
        legal.materials(root)


def test_dependency_changes_require_another_review(fixture_root):
    (fixture_root / "scripts/gui-windows-requirements.txt").write_text("changed==2\n")
    with pytest.raises(ValueError, match="Dependency pins changed"):
        legal.materials(fixture_root)


def test_dependency_fingerprint_accepts_windows_checkout_line_endings(fixture_root):
    (fixture_root / "scripts/gui-windows-requirements.txt").write_bytes(
        b"synthetic==1.0\r\n"
    )
    assert legal.materials(fixture_root)


def test_empty_manifest_cannot_bless_missing_license_set(fixture_root):
    path = fixture_root / "packaging/legal/runtime/manifest.json"
    data = json.loads(path.read_text())
    data["files_sha256"] = {}
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Missing required"):
        legal.materials(fixture_root)


def test_unexpected_and_unsafe_inventory_is_rejected(fixture_root):
    folder = fixture_root / "packaging/legal/runtime"
    (folder / "extra.txt").write_text("extra")
    with pytest.raises(ValueError, match="Unexpected"):
        legal.materials(fixture_root)
    (folder / "extra.txt").unlink()
    path = folder / "manifest.json"
    data = json.loads(path.read_text())
    data["files_sha256"]["../outside"] = "0" * 64
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Unsafe"):
        legal.materials(fixture_root)


@pytest.mark.parametrize("member", ["README.txt", "sources/synthetic.tar.xz"])
def test_packaging_omission_or_corruption_stops_verification(fixture_root, member):
    root = fixture_root
    internal = root / "payload/_internal"
    target = internal / "desktop_2fa/app/legal/third-party"
    shutil.copytree(root / "packaging/legal/runtime", target)
    (target / "sources").mkdir()
    shutil.copyfile(legal.source_files(root)[0], target / "sources/synthetic.tar.xz")
    legal.verify_payload(root, internal)
    (target / member).write_bytes(b"Corrupted")
    with pytest.raises(ValueError, match="Packaged"):
        legal.verify_payload(root, internal)


def test_source_archive_tampering_is_rejected(fixture_root):
    legal.source_files(fixture_root)[0].write_bytes(b"Changed archive")
    with pytest.raises(ValueError, match="source archive checksum"):
        legal.source_files(fixture_root)


def test_bad_cache_is_not_replaced_or_downloaded_silently(fixture_root, monkeypatch):
    source = legal.source_files(fixture_root)[0]
    source.write_bytes(b"Corrupted source cache")
    monkeypatch.setattr(legal.platform, "python_version", lambda: "3.13.11")

    def forbidden_download(*args, **kwargs):
        pytest.fail("Corrupted cached archive must stop before downloading")

    monkeypatch.setattr(legal.urllib.request, "urlopen", forbidden_download)
    with pytest.raises(ValueError, match="Cached corresponding source"):
        legal.bootstrap(fixture_root)
    assert source.read_bytes() == b"Corrupted source cache"


def test_importer_rejects_wrong_upstream_archive_without_output(tmp_path):
    from import_qt_legal import SOURCES

    filename = next(iter(SOURCES.values()))[0]
    (tmp_path / filename).write_bytes(b"Not the reviewed archive")
    output = tmp_path / "notices"
    with pytest.raises(ValueError, match="Source archive checksum"):
        import_notices(tmp_path, output)
    assert not output.exists()
