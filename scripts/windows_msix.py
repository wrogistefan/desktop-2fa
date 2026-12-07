"""Validated MSIX candidate construction; never installs or reads user vaults."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path, PurePosixPath

from gui_windows_build import project_version, source_state, verify

FOUNDATION = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
RESCAP = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
SDK_VERSION = "10.0.26100.9457"
SDK_HASH = "4c2e0d85f3490e7f7c065c35b4c47fe913b1bc9627e9711ae349b2cdc7edc791"
# An approved source-logo change requires updating this SHA256 after review.
LOGO_HASH = "1d0ae987862d2439c1c375ee23338b34e991b906b206d3641c08b5714b29b04c"
TEST_IDENTITY = {
    "name": "Desktop2FA.Synthetic.MsixAcceptance",
    "publisher": "CN=Desktop2FA Synthetic MSIX Acceptance",
    "publisher_display_name": "Desktop2FA Synthetic Tests",
    "display_name": "Desktop-2FA TEST ONLY",
    "store_id": "",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_tools(root: Path) -> Path:
    archive = root / "build/tooling/msix-download/sdk.nupkg"
    if sha256(archive) != SDK_HASH:
        raise ValueError("SDK archive checksum mismatch")
    tools = root / f"build/tooling/windows-sdk-{SDK_VERSION}"
    prefix = "bin/10.0.26100.0/x64/"
    with zipfile.ZipFile(archive) as package:
        entries = [
            item
            for item in package.infolist()
            if item.filename.startswith(prefix) and not item.is_dir()
        ]
        if not any(item.filename == prefix + "makeappx.exe" for item in entries):
            raise ValueError("SDK does not contain MakeAppx")
        for item in entries:
            if (
                sha256(tools / item.filename)
                != hashlib.sha256(package.read(item)).hexdigest()
            ):
                raise ValueError("Extracted SDK tools differ from pinned archive")
    # Never let Windows search PATH/current directory for the verified tool.
    return (tools / prefix / "makeappx.exe").resolve(strict=True)


def validate_identity(value: object, *, test_only: bool = False) -> dict[str, str]:
    required = {"name", "publisher", "publisher_display_name", "display_name"}
    if not test_only:
        required.add("package_family_name")
    if not isinstance(value, dict) or not required <= value.keys():
        raise ValueError("Missing Partner Center identity fields")
    if set(value) - required - {"store_id", "package_family_name"}:
        raise ValueError("Unknown identity field; do not put credentials in this file")
    if any(not isinstance(item, str) for item in value.values()):
        raise ValueError("Identity fields must be strings")
    result = {**value, "store_id": value.get("store_id", "")}
    if test_only and result != TEST_IDENTITY:
        raise ValueError("Test builds require the fixed synthetic identity")
    for key in required:
        text = result[key]
        if not text or text != text.strip() or any(ord(char) < 32 for char in text):
            raise ValueError("Empty or malformed identity field")
        if "REPLACE" in text.upper() or "PLACEHOLDER" in text.upper():
            raise ValueError("Replace example values with Partner Center identity")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{2,49}", result["name"]):
        raise ValueError(
            "Identity Name must contain 3-50 ASCII letters/digits/dots/hyphens"
        )
    if not result["publisher"].startswith("CN=") or len(result["publisher"]) > 8192:
        raise ValueError(
            "Publisher must be the exact Partner Center distinguished name"
        )
    if len(result["publisher_display_name"]) > 256 or len(result["display_name"]) > 256:
        raise ValueError("Display name exceeds manifest limit")
    if result["store_id"] and not re.fullmatch(r"[A-Z0-9]{12}", result["store_id"]):
        raise ValueError("Invalid Store listing ID")
    if "package_family_name" in result and not re.fullmatch(
        re.escape(result["name"]) + r"_[a-z0-9]{13}", result["package_family_name"]
    ):
        raise ValueError("Package family name does not match Identity Name")
    if not test_only and any(
        marker in text.casefold()
        for text in result.values()
        for marker in ("synthetic", "test only", "example")
    ):
        raise ValueError("Synthetic identity is forbidden in a Store candidate")
    return result


def family_name(identity: dict[str, str]) -> str:
    """Ask Windows to derive PFN; PFN/SID/Store ID are not manifest attributes."""

    class PackageID(ctypes.Structure):
        _fields_ = [
            ("reserved", ctypes.c_uint32),
            ("processorArchitecture", ctypes.c_uint32),
            ("version", ctypes.c_uint64),
            ("name", ctypes.c_wchar_p),
            ("publisher", ctypes.c_wchar_p),
            ("resourceId", ctypes.c_wchar_p),
            ("publisherId", ctypes.c_wchar_p),
        ]

    # Version and architecture are not part of PFN; zero version is intentional.
    package = PackageID(0, 9, 0, identity["name"], identity["publisher"], "", None)
    query = ctypes.WinDLL("kernel32", use_last_error=True).PackageFamilyNameFromId
    query.argtypes = [
        ctypes.POINTER(PackageID),
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_wchar_p,
    ]
    query.restype = ctypes.c_long
    length = ctypes.c_uint32()
    if query(ctypes.byref(package), ctypes.byref(length), None) != 122:
        raise ValueError("Windows rejected package family identity")
    buffer = ctypes.create_unicode_buffer(length.value)
    if query(ctypes.byref(package), ctypes.byref(length), buffer) != 0:
        raise ValueError("Could not derive package family identity")
    return buffer.value


def package_version(version: str) -> str:
    if not re.fullmatch(r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version):
        raise ValueError("MSIX requires a stable major.minor.patch with major > 0")
    if any(int(part) > 65535 for part in version.split(".")):
        raise ValueError("MSIX version component exceeds 65535")
    return version + ".0"


def write_manifest(
    root: Path, stage: Path, identity: dict[str, str], version: str
) -> None:
    ET.register_namespace("", FOUNDATION)
    ET.register_namespace("uap", UAP)
    ET.register_namespace("rescap", RESCAP)
    # Only the versioned local template is parsed, never a user-supplied XML.
    template = (root / "packaging/msix/AppxManifest.xml.template").read_bytes()
    if b"<!DOCTYPE" in template.upper() or b"<!ENTITY" in template.upper():
        raise ValueError("Manifest templates must not declare DTDs or entities")
    tree = ET.ElementTree(ET.fromstring(template))
    package = tree.getroot()
    identity_node = package.find(f"{{{FOUNDATION}}}Identity")
    assert identity_node is not None
    identity_node.set("Name", identity["name"])
    identity_node.set("Publisher", identity["publisher"])
    identity_node.set("Version", package_version(version))
    properties = package.find(f"{{{FOUNDATION}}}Properties")
    assert properties is not None
    properties.find(f"{{{FOUNDATION}}}DisplayName").text = identity["display_name"]
    properties.find(f"{{{FOUNDATION}}}PublisherDisplayName").text = identity[
        "publisher_display_name"
    ]
    visual = package.find(f".//{{{UAP}}}VisualElements")
    assert visual is not None
    visual.set("DisplayName", identity["display_name"])
    tree.write(stage / "AppxManifest.xml", encoding="utf-8", xml_declaration=True)


def stage_payload(source: Path, stage: Path, inventory: dict[str, str]) -> None:
    if not inventory or "Desktop2FA.exe" not in inventory:
        raise ValueError("Missing executable inventory")
    seen = set()
    for relative, expected in sorted(inventory.items()):
        path = PurePosixPath(relative)
        if (
            not relative
            or path.is_absolute()
            or path.as_posix() != relative
            or any(part in {".", ".."} for part in path.parts)
            or any(char in relative for char in "\\:\r\n")
            or path.parts[0].casefold() in {"assets", "appxmanifest.xml"}
            or relative.casefold() in seen
        ):
            raise ValueError("Unsafe or conflicting inventory path")
        seen.add(relative.casefold())
    for relative, expected in sorted(inventory.items()):
        candidate = source / relative
        if not candidate.resolve().is_relative_to(source.resolve()):
            raise ValueError("Inventory escapes payload")
        if sha256(candidate) != expected:
            raise ValueError("Payload changed after verification")
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(candidate, target)
        if sha256(target) != expected:
            raise ValueError("Staged payload hash mismatch")


def prepare_assets(root: Path, stage: Path) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter

    source = root / "src/desktop_2fa/app/resources/desktop2fa.png"
    if sha256(source) != LOGO_HASH:
        raise ValueError("MSIX artwork must use approved source")
    logo = QImage(str(source))
    if logo.isNull():
        raise ValueError("Invalid approved artwork")
    output = stage / "Assets"
    output.mkdir()
    for name, size in (
        ("StoreLogo.png", 50),
        ("Square150x150Logo.png", 150),
        ("Square44x44Logo.png", 44),
    ):
        image = QImage(size, size, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        scaled = logo.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        painter = QPainter(image)
        painter.drawImage(
            (size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled
        )
        painter.end()
        if not image.save(str(output / name), "PNG"):
            raise ValueError("MSIX artwork encoding failed")


def build(root: Path, identity: dict[str, str], *, test_only: bool = False) -> Path:
    identity = validate_identity(identity, test_only=test_only)
    if not test_only:
        registered = validate_identity(
            json.loads(
                (root / "packaging/msix/store-identity.json").read_text(
                    encoding="utf-8"
                )
            )
        )
        if identity != registered:
            raise ValueError(
                "Store identity must match reviewed Partner Center configuration"
            )
    if (
        "package_family_name" in identity
        and family_name(identity) != identity["package_family_name"]
    ):
        raise ValueError("Windows-derived PFN differs from Partner Center")
    executable = verify_tools(root)
    # Keep the successful build's inventory as the trust baseline. A fresh
    # inspection must never silently bless changed native files or extra files.
    baseline = json.loads(
        (root / "dist/windows/Desktop2FA-manifest.json").read_text(encoding="utf-8")
    )
    payload = root / "dist/windows/Desktop2FA"
    current = {
        path.relative_to(payload).as_posix(): sha256(path)
        for path in payload.rglob("*")
        if path.is_file()
    }
    if current != baseline["files_sha256"]:
        raise ValueError("Payload differs from successful build inventory")
    manifest = verify(root)
    if manifest != baseline:
        raise ValueError("Payload inspection differs from successful build record")
    version = project_version(root)
    folder = root / "dist/msix"
    folder.mkdir(parents=True, exist_ok=True)
    # Each attempt has private staging and is published only on complete success.
    with tempfile.TemporaryDirectory(prefix=".candidate-", dir=folder) as temporary:
        work = Path(temporary)
        stage = work / "payload"
        stage.mkdir()
        stage_payload(root / "dist/windows/Desktop2FA", stage, manifest["files_sha256"])
        prepare_assets(root, stage)
        write_manifest(root, stage, identity, version)
        output = work / "artifacts"
        output.mkdir()
        label = "TEST-ONLY-" if test_only else ""
        package = output / f"Desktop2FA-{label}{package_version(version)}-x64.msix"
        # Audited: absolute, hash-verified SDK EXE; fixed switches and separate
        # path arguments; no shell or identity text enters the command line.
        # shlex quoting is for POSIX shells, not Windows CreateProcess argv.
        subprocess.run(  # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-audit
            [
                str(executable),
                "pack",
                "/d",
                str(stage),
                "/p",
                str(package),
                "/h",
                "SHA256",
            ],
            check=True,
            shell=False,
        )
        state = source_state(root)
        if state["tracked_changes"] or any(
            state[key] != manifest["build"][key]
            for key in ("source_commit", "inputs_sha256")
        ):
            raise ValueError("Sources changed during MSIX build")
        shutil.copyfile(stage / "AppxManifest.xml", output / "AppxManifest.xml")
        # Capture the exact inventory used for staging, not a shared file that
        # another supported verifier/build may have replaced in the meantime.
        (output / "payload-manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        provenance = {
            "candidate_only": True,
            "test_identity": test_only,
            "signed": False,
            "identity": identity,
            "build": manifest["build"],
            "sdk": {
                "version": SDK_VERSION,
                "archive_sha256": SDK_HASH,
                "makeappx_sha256": sha256(executable),
            },
            "files_sha256": {path.name: sha256(path) for path in output.iterdir()},
        }
        (output / "provenance.json").write_text(
            json.dumps(provenance, indent=2), encoding="utf-8"
        )
        (output / "SHA256SUMS.txt").write_text(
            "".join(
                f"{sha256(path)}  {path.name}\n" for path in sorted(output.iterdir())
            ),
            encoding="utf-8",
        )
        destination = folder / work.name.removeprefix(".")
        output.rename(destination)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--identity", type=Path, help="Public Partner Center identity JSON"
    )
    mode.add_argument(
        "--test-identity", action="store_true", help="Synthetic, never submit to Store"
    )
    args = parser.parse_args()
    try:
        identity = (
            TEST_IDENTITY
            if args.test_identity
            else json.loads(args.identity.read_text(encoding="utf-8"))
        )
        output = build(
            Path(__file__).resolve().parents[1], identity, test_only=args.test_identity
        )
    except ValueError as error:
        print(f"MSIX validation failed: {error}", file=sys.stderr)
        return 1
    except (OSError, subprocess.CalledProcessError):
        print(
            "MSIX tool or file operation failed; no complete candidate published.",
            file=sys.stderr,
        )
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
