"""Stage exactly the locally verified GUI payload for the Inno Setup compiler."""

import hashlib
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


def prepare_wizard_artwork(root: Path) -> None:
    """Lay out the approved logo without cropping, recoloring or distortion."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter

    source = root / "src/desktop_2fa/app/resources/desktop2fa.png"
    if hashlib.sha256(source.read_bytes()).hexdigest() != (
        "1d0ae987862d2439c1c375ee23338b34e991b906b206d3641c08b5714b29b04c"
    ):
        raise ValueError("Wizard artwork must use the approved logo")
    logo = QImage(str(source))
    if logo.isNull():
        raise ValueError("Invalid approved logo")
    work = root / "build/windows-installer"
    work.mkdir(parents=True, exist_ok=True)
    # Inno's welcome/completed image area has a fixed 164:314 aspect ratio.
    for name, width, height, edge in (
        ("wizard-logo.png", 656, 1256, 576),
        ("wizard-small-logo.png", 256, 256, 256),
    ):
        canvas = QImage(width, height, QImage.Format.Format_RGB32)
        canvas.fill(Qt.GlobalColor.black)
        scaled = logo.scaled(
            edge,
            edge,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        painter = QPainter(canvas)
        painter.drawImage(
            (width - scaled.width()) // 2, (height - scaled.height()) // 2, scaled
        )
        painter.end()
        if not canvas.save(str(work / name), "PNG"):
            raise ValueError("Could not save wizard artwork")


def stage_payload(root: Path) -> dict:
    work = root / "build/windows-installer"
    work.mkdir(parents=True, exist_ok=True)
    # Invalidate before reading even the manifest: malformed metadata must fail closed.
    inputs = work / "inputs.iss"
    inputs.unlink(missing_ok=True)
    source = root / "dist/windows/Desktop2FA"
    manifest_path = source.parent / "Desktop2FA-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    build = manifest["build"]
    version = build["version"]
    if (
        build["product"] != "Desktop-2FA"
        or manifest.get("installation_guard_protocol") != 1
        or build["tracked_changes"] is not False
        or not re.fullmatch(r"\d+\.\d+\.\d+", version)
    ):
        raise ValueError("Expected a verified committed Desktop-2FA build")
    inventory = manifest["files_sha256"]
    if not inventory or "Desktop2FA.exe" not in inventory:
        raise ValueError("Missing executable inventory")
    lines = []
    payload = work / "payload"
    for relative, expected in sorted(inventory.items()):
        path = PurePosixPath(relative)
        if (
            path.is_absolute()
            or any(part in {".", ".."} for part in path.parts)
            or path.as_posix() != relative
            or any(char in relative for char in '\\:";{}\r\n')
        ):
            raise ValueError("Invalid payload path")
        original = source.joinpath(*path.parts)
        if not original.resolve().is_relative_to(source.resolve()):
            raise ValueError("Payload path escapes artifact")
        data = original.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Payload hash mismatch: " + relative)
        target = payload.joinpath(*path.parts)
        if not target.resolve().is_relative_to(payload.resolve()):
            raise ValueError("Staging path escapes payload")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        destination = "{app}\\versions\\{#InstallVersion}"
        if path.parent != PurePosixPath("."):
            destination += "\\" + str(path.parent).replace("/", "\\")
        lines.append(
            f'Source: "{target}"; DestDir: "{destination}"; Flags: ignoreversion'
        )
    (work / "files.iss").write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    (work / "lifecycle-old-only.txt").write_text(
        "SYNTHETIC installer lifecycle marker; not application data.\n",
        encoding="utf-8",
    )
    shutil.copyfile(manifest_path, work / "payload-manifest.json")
    inputs.write_text(f'#define ProductVersion "{version}"\n', encoding="utf-8-sig")
    return manifest


def bundle_lifecycle_tests(root: Path, upgrade_root: Path | None = None) -> Path:
    """Deliver hash-checked fixtures and a Python-free runner, never run them here."""
    folder = root / "dist/windows"
    manifest_path = folder / "Desktop2FA-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    version = manifest["build"]["version"]
    if version != "0.11.0":
        raise ValueError(
            "Update the lifecycle runner before using a new product version"
        )
    script_hash = hashlib.sha256(
        (root / "scripts/windows_installer.iss").read_bytes()
    ).hexdigest()
    entries = []
    contents = {}
    for revision in (1, 2):
        package_folder = folder
        package_manifest_path = manifest_path
        package_manifest = manifest
        if revision == 2 and upgrade_root is not None:
            package_folder = upgrade_root / "dist/windows"
            package_manifest_path = package_folder / "Desktop2FA-manifest.json"
            package_manifest = json.loads(
                package_manifest_path.read_text(encoding="utf-8")
            )
            if package_manifest["build"]["version"] != "0.11.1":
                raise ValueError("Expected the isolated 0.11.1 TEST ONLY payload")
        package_version = package_manifest["build"]["version"]
        name = f"Desktop2FA-LIFECYCLE-TEST-{package_version}.{revision}.exe"
        data = (package_folder / name).read_bytes()
        evidence = json.loads(
            (package_folder / (name + ".json")).read_text(encoding="utf-8-sig")
        )
        digest = hashlib.sha256(data).hexdigest()
        if (
            evidence["lifecycle_test_only"] is not True
            or evidence["installer_version"] != f"{package_version}.{revision}"
            or evidence["product_version"] != package_version
            or evidence["installer_sha256"].lower() != digest
            or evidence["payload_manifest_sha256"].lower()
            != hashlib.sha256(package_manifest_path.read_bytes()).hexdigest()
            or evidence["installer_script_sha256"].lower() != script_hash
        ):
            raise ValueError("Lifecycle test evidence does not match current inputs")
        entries.append(
            {
                "name": name,
                "sha256": digest,
                "installer_version": evidence["installer_version"],
                "product_version": package_version,
                "files_sha256": package_manifest["files_sha256"],
            }
        )
        contents[name] = data
        contents[name + ".json"] = (package_folder / (name + ".json")).read_bytes()
    contents["lifecycle-bundle.json"] = json.dumps(
        {
            "test_only": True,
            "product_version": version,
            "packages": entries,
            "exe_sha256": manifest["files_sha256"]["Desktop2FA.exe"],
            "files_sha256": manifest["files_sha256"],
        },
        indent=2,
    ).encode("utf-8")
    contents["test_windows_installer_lifecycle.ps1"] = (
        root / "scripts/test_windows_installer_lifecycle.ps1"
    ).read_bytes()
    contents["Start-Tests.cmd"] = (
        "@echo off\r\n"
        'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0test_windows_installer_lifecycle.ps1" -PackageDirectory "%~dp0."\r\n'
        'set "testExitCode=%ERRORLEVEL%"\r\n'
        "echo Test exit code: %testExitCode%\r\n"
        "pause\r\n"
        "exit /b %testExitCode%\r\n"
    ).encode("ascii")
    contents["Start-Upgrade-Check.cmd"] = contents["Start-Tests.cmd"].replace(
        b" -PackageDirectory", b" -Interactive -PackageDirectory"
    )
    archive = folder / "Desktop2FA-installer-lifecycle-tests.zip"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=folder, suffix=".zip.tmp", delete=False
        ) as stream:
            temporary = Path(stream.name)
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_STORED) as output:
            for name, data in contents.items():
                output.writestr(name, data)
        temporary.replace(archive)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return archive


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    if len(sys.argv) in (2, 3) and sys.argv[1] == "bundle-tests":
        print(
            bundle_lifecycle_tests(
                root, Path(sys.argv[2]) if len(sys.argv) == 3 else None
            )
        )
        raise SystemExit(0)
    if sys.argv[1:]:
        raise SystemExit(
            "Usage: windows_installer.py [bundle-tests [upgrade-checkout]]"
        )
    prepare_wizard_artwork(root)
    result = stage_payload(root)
    print(f"Staged {len(result['files_sha256'])} verified payload files")
