"""Reject unsafe native build inputs; inspect real pure-wheel metadata."""

import importlib.util
import shutil
import zipfile
from pathlib import Path

import pytest
from hatchling.builders.wheel import WheelBuilder

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "native_wheel_hook", ROOT / "native/wheel_hook.py"
)
assert spec is not None and spec.loader is not None
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


def test_default_wheel_stays_pure_without_native_tools(monkeypatch, tmp_path):
    monkeypatch.delenv("D2FA_NATIVE_ARTIFACT", raising=False)
    paths = list(WheelBuilder(str(ROOT)).build(directory=str(tmp_path)))
    assert len(paths) == 1 and paths[0].endswith("-py3-none-any.whl")
    with zipfile.ZipFile(paths[0]) as wheel:
        names = wheel.namelist()
        assert not any("/_native/" in name for name in names)
        assert "desktop_2fa/ui_textual/transfer_screen.py" in names
        metadata = wheel.read(
            next(name for name in names if name.endswith(".dist-info/WHEEL"))
        )
        assert b"Root-Is-Purelib: true" in metadata


@pytest.fixture
def artifact(monkeypatch, tmp_path):
    monkeypatch.setattr(hook, "host_target", lambda: ("d2fa_transfer.dll", "win_amd64"))
    directory = tmp_path / "artifact"
    directory.mkdir()
    for name, source in {
        "core.h": "native/transfer/core.h",
        "source-manifest.json": "native/source-manifest.json",
        "DESKTOP-LICENSE": "LICENSE",
        "WATCH-LICENSE": "native/legal/WATCH-LICENSE",
    }.items():
        shutil.copyfile(ROOT / source, directory / name)
    (directory / "d2fa_transfer.dll").write_bytes(b"synthetic-not-executable")
    # Negative tests never pass license verification, run inspectors or load code.
    (directory / "BORINGSSL-LICENSE").write_text("synthetic-invalid-license")

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid artifact must fail before native inspection")

    monkeypatch.setattr(hook.subprocess, "run", forbidden)
    return directory


@pytest.mark.parametrize(
    "name", ["core.h", "source-manifest.json", "DESKTOP-LICENSE", "WATCH-LICENSE"]
)
def test_changed_provenance_rejected(artifact, name):
    (artifact / name).write_bytes(b"synthetic-tampered")
    with pytest.raises(ValueError, match="provenance"):
        hook.artifact_files(ROOT, artifact)


@pytest.mark.parametrize("change", ["missing", "extra", "test-library", "directory"])
def test_artifact_file_set_rejected(artifact, change):
    if change == "missing":
        (artifact / "core.h").unlink()
    elif change == "extra":
        (artifact / "unexpected.txt").write_text("synthetic")
    elif change == "test-library":
        (artifact / "test-key.dll").write_bytes(b"synthetic")
    else:
        (artifact / "core.h").unlink()
        (artifact / "core.h").mkdir()
    with pytest.raises(ValueError):
        hook.artifact_files(ROOT, artifact)


def test_wrong_pinned_license_rejected(artifact):
    with pytest.raises(ValueError, match="BoringSSL license"):
        hook.artifact_files(ROOT, artifact)


def test_relative_artifact_rejected():
    with pytest.raises(ValueError, match="absolute"):
        hook.artifact_files(ROOT, Path("relative-artifact"))


@pytest.mark.parametrize("value", ["", "relative-artifact"])
def test_explicit_invalid_build_input_cannot_silently_make_pure_wheel(
    monkeypatch, tmp_path, value
):
    monkeypatch.setenv("D2FA_NATIVE_ARTIFACT", value)
    with pytest.raises(ValueError, match="absolute"):
        list(WheelBuilder(str(ROOT)).build(directory=str(tmp_path)))
