"""MSIX identity, integrity and failure boundaries with synthetic build inputs."""

import copy
import hashlib
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location(
    "windows_msix", ROOT / "scripts/windows_msix.py"
)
assert spec is not None and spec.loader is not None
msix = importlib.util.module_from_spec(spec)
spec.loader.exec_module(msix)


def test_synthetic_identity_requires_explicit_test_mode():
    with pytest.raises(ValueError):
        msix.validate_identity(msix.TEST_IDENTITY)
    assert (
        msix.validate_identity(msix.TEST_IDENTITY, test_only=True) == msix.TEST_IDENTITY
    )


def test_test_mode_rejects_real_store_identity():
    identity = json.loads(
        (ROOT / "packaging/msix/store-identity.json").read_text(encoding="utf-8")
    )
    with pytest.raises(ValueError, match="fixed synthetic"):
        msix.build(ROOT, identity, test_only=True)


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "../escape"),
        ("name", "x"),
        ("publisher", "Publisher"),
        ("publisher_display_name", "REPLACE_FROM_PARTNER_CENTER"),
        ("display_name", ""),
        ("display_name", "line\nbreak"),
        ("display_name", " spaced "),
        ("display_name", "x" * 257),
        ("name", None),
        ("token", "must-never-be-accepted"),
    ],
)
def test_invalid_identity_is_rejected(field, value):
    identity = {**msix.TEST_IDENTITY, field: value}
    with pytest.raises(ValueError):
        msix.validate_identity(identity, test_only=True)


def test_example_identity_is_not_buildable():
    identity = json.loads(
        (ROOT / "packaging/msix/store-identity.example.json").read_text()
    )
    with pytest.raises(ValueError, match="Replace"):
        msix.validate_identity(identity)


def test_store_identity_requires_pfn():
    identity = {
        "name": "Acme.Authenticator",
        "publisher": "CN=Acme",
        "publisher_display_name": "Acme",
        "display_name": "Authenticator",
    }
    with pytest.raises(ValueError, match="Missing"):
        msix.validate_identity(identity)


def test_store_identity_must_equal_reviewed_configuration(tmp_path):
    registered = {
        "name": "Acme.Authenticator",
        "publisher": "CN=Acme",
        "publisher_display_name": "Acme",
        "display_name": "Authenticator",
        "package_family_name": "Acme.Authenticator_0000000000000",
    }
    config = tmp_path / "packaging/msix/store-identity.json"
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps(registered))
    with pytest.raises(ValueError, match="reviewed Partner Center"):
        msix.build(
            tmp_path, {**registered, "publisher_display_name": "Dummy Publisher"}
        )


def test_manifest_rejects_entity_declarations(tmp_path):
    template = tmp_path / "packaging/msix/AppxManifest.xml.template"
    template.parent.mkdir(parents=True)
    template.write_text('<!DOCTYPE Package [<!ENTITY x "synthetic">]><Package/>')
    with pytest.raises(ValueError, match="DTDs"):
        msix.write_manifest(tmp_path, tmp_path, msix.TEST_IDENTITY, "1.1.0")


@pytest.mark.parametrize("modified", ["makeappx.exe", "dependency.dll"])
def test_extracted_tool_tampering_is_rejected(tmp_path, monkeypatch, modified):
    archive = tmp_path / "build/tooling/msix-download/sdk.nupkg"
    archive.parent.mkdir(parents=True)
    prefix = "bin/10.0.26100.0/x64/"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr(prefix + "makeappx.exe", b"synthetic tool")
        package.writestr(prefix + "dependency.dll", b"original synthetic dependency")
    monkeypatch.setattr(msix, "SDK_HASH", msix.sha256(archive))
    tools = tmp_path / f"build/tooling/windows-sdk-{msix.SDK_VERSION}"
    with zipfile.ZipFile(archive) as package:
        package.extractall(tools)
    verified = msix.verify_tools(tmp_path)
    assert verified == (tools / prefix / "makeappx.exe").resolve(strict=True)
    assert verified.is_absolute()
    (tools / prefix / modified).write_bytes(b"tampered")
    with pytest.raises(ValueError, match="differ"):
        msix.verify_tools(tmp_path)


def test_copy_corruption_is_detected_before_publication(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    executable = source / "Desktop2FA.exe"
    executable.write_bytes(b"synthetic original")
    monkeypatch.setattr(
        msix.shutil, "copyfile", lambda src, dst: dst.write_bytes(b"corrupt")
    )
    with pytest.raises(ValueError, match="Staged payload"):
        msix.stage_payload(
            source, tmp_path / "stage", {"Desktop2FA.exe": msix.sha256(executable)}
        )


@pytest.mark.parametrize(
    "version", ["0.1.0", "1.0.0rc1", "1.0.0.1", "1.01.0", "65536.0.0", "1.-1.0"]
)
def test_non_store_version_is_rejected(version):
    with pytest.raises(ValueError):
        msix.package_version(version)


def test_store_version_reserves_revision_zero():
    assert msix.package_version("1.1.0") == "1.1.0.0"


def test_manifest_preserves_exact_identity_and_escapes_xml(tmp_path):
    identity = {**msix.TEST_IDENTITY, "publisher_display_name": "Synthetic A & B"}
    msix.write_manifest(ROOT, tmp_path, identity, "1.1.0")
    package = ET.parse(tmp_path / "AppxManifest.xml").getroot()
    namespace = {"f": msix.FOUNDATION, "r": msix.RESCAP}
    node = package.find("f:Identity", namespace)
    assert node.attrib == {
        "Name": identity["name"],
        "Publisher": identity["publisher"],
        "Version": "1.1.0.0",
        "ProcessorArchitecture": "x64",
    }
    assert (
        package.find("f:Properties/f:PublisherDisplayName", namespace).text
        == "Synthetic A & B"
    )
    assert [
        item.attrib
        for item in package.findall("f:Capabilities/r:Capability", namespace)
    ] == [{"Name": "runFullTrust"}]
    assert (
        package.find("f:Applications/f:Application", namespace).get("EntryPoint")
        == "windows.fullTrustApplication"
    )


def test_only_verified_inventory_is_staged(tmp_path):
    source, stage = tmp_path / "source", tmp_path / "stage"
    source.mkdir()
    stage.mkdir()
    (source / "Desktop2FA.exe").write_bytes(b"synthetic executable")
    (source / "unlisted.txt").write_text("must not enter package")
    inventory = {"Desktop2FA.exe": msix.sha256(source / "Desktop2FA.exe")}
    msix.stage_payload(source, stage, inventory)
    assert [path.name for path in stage.iterdir()] == ["Desktop2FA.exe"]
    assert msix.sha256(stage / "Desktop2FA.exe") == inventory["Desktop2FA.exe"]


@pytest.mark.parametrize(
    "path",
    [
        "../escape",
        "/absolute",
        "C:/escape",
        "foo\\bar",
        "a/../b",
        "Assets/a.png",
        "AppxManifest.xml",
        "a//b",
    ],
)
def test_unsafe_inventory_stops_staging(tmp_path, path):
    with pytest.raises(ValueError, match="inventory"):
        msix.stage_payload(
            tmp_path, tmp_path / "stage", {"Desktop2FA.exe": "0" * 64, path: "0" * 64}
        )


def test_modified_payload_does_not_get_copied(tmp_path):
    (tmp_path / "Desktop2FA.exe").write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        msix.stage_payload(
            tmp_path,
            tmp_path / "stage",
            {"Desktop2FA.exe": hashlib.sha256(b"original").hexdigest()},
        )
    assert not (tmp_path / "stage").exists()


def test_generated_artwork_has_required_dimensions(tmp_path):
    pytest.importorskip("PySide6.QtGui")
    from PySide6.QtGui import QImage

    msix.prepare_assets(ROOT, tmp_path)
    for name, size in [
        ("StoreLogo.png", 50),
        ("Square150x150Logo.png", 150),
        ("Square44x44Logo.png", 44),
    ]:
        image = QImage(str(tmp_path / "Assets" / name))
        assert not image.isNull()
        assert (image.width(), image.height()) == (size, size)


@pytest.mark.parametrize(
    "failure",
    [
        "compiler",
        "source-change",
        "hash-write",
        "shared-manifest",
        "none",
        "payload-change",
        "extra-file",
    ],
)
def test_failure_never_publishes_partial_candidate(tmp_path, monkeypatch, failure):
    # Shell syntax is legal path text on Windows and must remain one argument.
    tmp_path = tmp_path / "build & echo INJECTION_SENTINEL"
    source = tmp_path / "dist/windows/Desktop2FA"
    source.mkdir(parents=True)
    (source / "Desktop2FA.exe").write_bytes(b"synthetic payload")
    (source.parent / "Desktop2FA-manifest.json").write_text("{}")
    manifest = {
        "files_sha256": {"Desktop2FA.exe": msix.sha256(source / "Desktop2FA.exe")},
        "build": {
            "source_commit": "a" * 40,
            "inputs_sha256": "b" * 64,
            "tracked_changes": False,
        },
    }
    (source.parent / "Desktop2FA-manifest.json").write_text(json.dumps(manifest))
    if failure == "payload-change":
        (source / "Desktop2FA.exe").write_bytes(b"tampered after successful build")
    elif failure == "extra-file":
        (source / "unexpected.dll").write_bytes(b"unapproved native bytes")
    previous = tmp_path / "dist/msix/accepted"
    previous.mkdir(parents=True)
    (previous / "old.msix").write_bytes(b"accepted old package")
    original_hash = msix.sha256
    monkeypatch.setattr(msix, "verify_tools", lambda root: root / "makeappx.exe")
    monkeypatch.setattr(
        msix,
        "sha256",
        lambda path: (
            msix.SDK_HASH
            if path.name in {"sdk.nupkg", "makeappx.exe"}
            else original_hash(path)
        ),
    )
    monkeypatch.setattr(msix, "verify", lambda root: manifest)
    monkeypatch.setattr(msix, "project_version", lambda root: "1.1.0")
    monkeypatch.setattr(msix, "prepare_assets", lambda *args: None)
    monkeypatch.setattr(
        msix,
        "write_manifest",
        lambda root, stage, *args: (stage / "AppxManifest.xml").write_text("synthetic"),
    )
    state = copy.deepcopy(manifest["build"])
    if failure == "source-change":
        state["tracked_changes"] = True
    monkeypatch.setattr(msix, "source_state", lambda root: state)

    def compiler(arguments, **kwargs):
        assert kwargs == {"check": True, "shell": False}
        assert arguments == [
            str(tmp_path / "makeappx.exe"),
            "pack",
            "/d",
            str(Path(arguments[3])),
            "/p",
            str(Path(arguments[5])),
            "/h",
            "SHA256",
        ]
        assert Path(arguments[3]).parent.parent == tmp_path / "dist/msix"
        assert Path(arguments[5]).parent.parent == Path(arguments[3]).parent
        if failure == "compiler":
            raise OSError("synthetic tool failure")
        Path(arguments[arguments.index("/p") + 1]).write_bytes(b"synthetic msix")
        if failure == "shared-manifest":
            (source.parent / "Desktop2FA-manifest.json").write_text(
                '{"different": "concurrent build"}'
            )

    monkeypatch.setattr(msix.subprocess, "run", compiler)
    if failure == "hash-write":
        original_write = Path.write_text

        def write(path, *args, **kwargs):
            if path.name == "SHA256SUMS.txt":
                raise OSError("synthetic disk full")
            return original_write(path, *args, **kwargs)

        monkeypatch.setattr(Path, "write_text", write)
        monkeypatch.setattr(
            msix,
            "sha256",
            lambda path: (
                msix.SDK_HASH
                if path.name == "sdk.nupkg" or path.name == "makeappx.exe"
                else original_hash(path)
            ),
        )
    if failure in {"shared-manifest", "none"}:
        output = msix.build(tmp_path, msix.TEST_IDENTITY, test_only=True)
        assert json.loads((output / "payload-manifest.json").read_text()) == manifest
        if failure == "shared-manifest":
            assert (
                json.loads((source.parent / "Desktop2FA-manifest.json").read_text())
                != manifest
            )
        assert (previous / "old.msix").read_bytes() == b"accepted old package"
        return
    with pytest.raises((OSError, ValueError)):
        msix.build(tmp_path, msix.TEST_IDENTITY, test_only=True)
    assert list((tmp_path / "dist/msix").iterdir()) == [previous]
    assert (previous / "old.msix").read_bytes() == b"accepted old package"
