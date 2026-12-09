"""Windows metadata and fail-closed inspection for the offline GUI artifact."""

import ast
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import struct
import subprocess
import sys
import tomllib
import types
from pathlib import Path

from manifest_xml import parse_manifest
from runtime_legal import materials, source_files, verify_payload

RUNTIME_DISTRIBUTIONS = (
    "PySide6-Essentials",
    "zxing-cpp",
    "argon2-cffi",
    "cryptography",
    "pydantic",
    "pyperclip",
    "zxcvbn-python",
    "zeroconf",
    "ifaddr",
)
FORBIDDEN_MODULES = (
    "desktop_2fa.ui_textual",
    "desktop_2fa.cli",
    "textual",
    "mypy",
    "pydantic.mypy",
    "pydantic.v1.mypy",
    "pytest",
    "black",
    "ruff",
    "PyInstaller",
    "rich",
    "pygments",
    "markdown_it",
    "linkify_it",
    "PySide6.QtNetwork",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtPdf",
    "PySide6.QtWebEngine",
)
QT_PLUGINS = {"qwindows.dll", "qjpeg.dll", "qico.dll", "qmodernwindowsstyle.dll"}
CREATEPROCESS_MANIFEST_RESOURCE_ID = 1


def verify_windows_manifest(data: bytes) -> None:
    """Check the actual embedded EXE policy, not just the input XML file."""
    manifest = parse_manifest(data)
    settings = "{urn:schemas-microsoft-com:asm.v3}"
    windows = manifest.find(f"{settings}application/{settings}windowsSettings")
    expected = {
        "{http://schemas.microsoft.com/SMI/2005/WindowsSettings}dpiAware": "true/pm",
        "{http://schemas.microsoft.com/SMI/2016/WindowsSettings}dpiAwareness": "PerMonitorV2",
        "{http://schemas.microsoft.com/SMI/2016/WindowsSettings}longPathAware": "true",
    }
    if windows is None or any(
        windows.findtext(key) != value for key, value in expected.items()
    ):
        raise ValueError("EXE must declare PerMonitorV2 DPI and long-path awareness")
    execution = manifest.find(
        f"{settings}trustInfo/{settings}security/"
        f"{settings}requestedPrivileges/{settings}requestedExecutionLevel"
    )
    if execution is None or execution.attrib != {
        "level": "asInvoker",
        "uiAccess": "false",
    }:
        raise ValueError("EXE must run asInvoker without UI access")


def transfer_artifact(root: Path) -> dict[str, str]:
    """Explicit trusted build input, validated with the wheel's existing policy."""
    directory = os.environ.get("D2FA_NATIVE_ARTIFACT")
    if directory is None:
        return {}  # Preserve ordinary non-transfer builds; never search for a DLL.
    if not directory:
        raise ValueError(
            "D2FA_NATIVE_ARTIFACT must name a production artifact directory"
        )
    spec = importlib.util.spec_from_file_location(
        "d2fa_native_build_hook", root / "native/wheel_hook.py"
    )
    if spec is None or spec.loader is None:
        raise ValueError("Native artifact verifier unavailable")
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    _, mapping = hook.artifact_files(root, Path(directory), windows_pe=True)
    return mapping


def forbidden_module(name: str) -> bool:
    name = name.casefold()
    if name.startswith("pyside6.qt"):
        return name.split(".", 2)[1] not in {"qtcore", "qtgui", "qtwidgets"}
    return any(
        name == prefix.casefold() or name.startswith(prefix.casefold() + ".")
        for prefix in FORBIDDEN_MODULES
    )


def check_native_file(relative: str) -> None:
    normalized = relative.replace("\\", "/").lower()
    filename = normalized.rsplit("/", 1)[-1]
    if filename.endswith(".pyd"):
        parts = relative.replace("\\", "/").split("/")
        if parts[0].lower() == "_internal":
            parts = parts[1:]
        parts[-1] = parts[-1].split(".", 1)[0]
        if parts[-1] == "__init__":
            parts.pop()
        if forbidden_module(".".join(parts)):
            raise ValueError("Forbidden compiled Python module: " + relative)
    if (
        filename.startswith("qt6")
        and filename.endswith(".dll")
        and filename not in {"qt6core.dll", "qt6gui.dll", "qt6widgets.dll"}
    ):
        raise ValueError("Unexpected Qt native library: " + relative)
    if "/pyside6/plugins/" in normalized and filename not in QT_PLUGINS:
        raise ValueError("Unexpected Qt plugin: " + relative)


def verify_pe_metadata(exe: Path, version: str) -> dict:
    import pefile
    from PyInstaller.utils.win32.versioninfo import (
        StringFileInfo,
        read_version_info_from_executable,
    )

    with pefile.PE(str(exe)) as image:
        if image.FILE_HEADER.Machine != 0x8664 or image.OPTIONAL_HEADER.Subsystem != 2:
            raise ValueError("Expected a Windows x64 graphical executable")
    resource = read_version_info_from_executable(str(exe))
    if resource is None:
        raise ValueError("Missing Windows version resource")
    major, minor, patch = map(int, version.split("."))
    if (
        resource.ffi.fileVersionMS,
        resource.ffi.fileVersionLS,
        resource.ffi.productVersionMS,
        resource.ffi.productVersionLS,
    ) != (major << 16 | minor, patch << 16, major << 16 | minor, patch << 16):
        raise ValueError("Windows numeric version mismatch")
    strings = {}
    for group in resource.kids:
        if not isinstance(group, StringFileInfo):
            continue
        for table in group.kids:
            for item in getattr(table, "kids", ()):
                strings[item.name] = item.val
    expected = {
        "FileVersion": version,
        "ProductVersion": version,
        "OriginalFilename": "Desktop2FA.exe",
        "ProductName": "Desktop-2FA",
        "FileDescription": "Desktop-2FA",
        "CompanyName": "Łukasz Perek",
    }
    if any(strings.get(key) != value for key, value in expected.items()):
        raise ValueError("Windows string metadata mismatch")
    return strings


def code_fingerprint(code: types.CodeType) -> tuple:
    """Compare packaged application code without checkout-specific filenames."""
    return (
        code.co_code,
        tuple(
            code_fingerprint(item) if isinstance(item, types.CodeType) else item
            for item in code.co_consts
        ),
        code.co_names,
        code.co_varnames,
        code.co_freevars,
        code.co_cellvars,
        code.co_argcount,
        code.co_posonlyargcount,
        code.co_kwonlyargcount,
        code.co_flags,
        code.co_exceptiontable,
    )


def source_state(root: Path) -> dict:
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=root)

    paths = ("src", "scripts", "packaging", "pyproject.toml", "LICENSE", "NOTICE")
    digest = hashlib.sha256()
    for raw in sorted(git("ls-files", "-z", "--", *paths).split(b"\0")):
        if raw:
            digest.update(raw + b"\0")
            digest.update(
                hashlib.sha256((root / raw.decode("utf-8")).read_bytes()).digest()
            )
    dirty = bool(git("status", "--porcelain", "--untracked-files=no")) or bool(
        git("ls-files", "--others", "--exclude-standard", "--", *paths)
    )
    return {
        "source_commit": git("rev-parse", "HEAD").decode().strip(),
        "tracked_changes": dirty,
        "inputs_sha256": digest.hexdigest(),
    }


def invalidate_manifest(root: Path) -> None:
    (root / "dist/windows/Desktop2FA-manifest.json").unlink(missing_ok=True)


def write_manifest(path: Path, manifest: dict) -> None:
    import tempfile

    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".manifest-",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(manifest, stream, indent=2)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def project_version(root: Path) -> str:
    version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]["version"]
    tree = ast.parse((root / "src/desktop_2fa/__init__.py").read_text(encoding="utf-8"))
    runtime = next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "__version__"
            for target in node.targets
        )
    )
    if version != runtime or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(
            "Project/runtime versions must agree and contain three numeric components"
        )
    if any(int(part) > 65535 for part in version.split(".")):
        raise ValueError("Windows version components must fit unsigned 16-bit integers")
    return version


def keep_qt_data(name: str) -> bool:
    name = name.replace("\\", "/")
    if name.startswith("PySide6/translations/"):
        return Path(name).name in {
            f"qtbase_{lang}.qm" for lang in ("en", "pl", "de", "it", "ja")
        }
    return True


def prepare(root: Path, work: Path) -> None:
    if (
        sys.platform != "win32"
        or struct.calcsize("P") != 8
        or platform.machine().lower() not in {"amd64", "x86_64"}
    ):
        raise ValueError("Build requires Windows x64 Python")
    version = project_version(root)
    pinned = {}
    for line in (
        (root / "scripts/gui-windows-requirements.txt").read_text().splitlines()
    ):
        if not line or line.startswith("#"):
            continue
        name, expected = line.split("==")
        actual = importlib.metadata.version(name)
        if actual != expected:
            raise ValueError(f"Build dependency mismatch: {name}")
        pinned[name] = actual
    materials(root)
    source_files(root)
    state = source_state(root)
    work.mkdir(parents=True, exist_ok=True)
    hooks = work / "hooks"
    hooks.mkdir(exist_ok=True)
    (hooks / "hook-PySide6.QtGui.py").write_bytes(
        (root / "scripts/gui_windows_qt_hook.py").read_bytes()
    )
    metadata = dict(
        product="Desktop-2FA",
        version=version,
        **state,
        python=platform.python_version(),
        architecture=platform.machine(),
        dependencies=pinned,
        requirements_sha256=hashlib.sha256(
            (root / "scripts/gui-windows-requirements.txt").read_bytes()
        ).hexdigest(),
    )
    (work / "BUILD-INFO.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    numeric = tuple(map(int, version.split("."))) + (0,)
    strings = {
        "CompanyName": "Łukasz Perek",
        "FileDescription": "Desktop-2FA",
        "FileVersion": version,
        "InternalName": "Desktop2FA",
        "OriginalFilename": "Desktop2FA.exe",
        "ProductName": "Desktop-2FA",
        "ProductVersion": version,
    }
    entries = ",".join(
        f"StringStruct({key!r}, {value!r})" for key, value in strings.items()
    )
    resource = (
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={numeric!r}, prodvers={numeric!r}, "
        "mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)), "
        f"kids=[StringFileInfo([StringTable('040904b0',[{entries}])]), "
        "VarFileInfo([VarStruct('Translation',[1033,1200])])])"
    )
    (work / "version-info.txt").write_text(resource, encoding="utf-8")


def verify(root: Path) -> dict:
    from PyInstaller.archive.readers import CArchiveReader

    folder = root / "dist/windows/Desktop2FA"
    invalidate_manifest(root)
    exe = folder / "Desktop2FA.exe"
    archive = CArchiveReader(str(exe)).open_embedded_archive("PYZ.pyz")
    names = set(archive.toc)
    if any(forbidden_module(name) for name in names):
        raise ValueError("Forbidden GUI package dependency")
    for name in (
        "desktop_2fa.app.vault_window",
        "desktop_2fa.app.installation_guard",
        "desktop_2fa.vault.vault",
    ):
        if name not in names:
            raise ValueError("Missing GUI/vault package")
    checked_modules = 0
    for name in names:
        if name == "desktop_2fa" or name.startswith("desktop_2fa."):
            source = root.joinpath("src", *name.split("."))
            source = (
                source / "__init__.py" if source.is_dir() else source.with_suffix(".py")
            )
            expected = compile(
                source.read_bytes(), str(source), "exec", dont_inherit=True, optimize=0
            )
            if code_fingerprint(archive.extract(name)) != code_fingerprint(expected):
                raise ValueError(
                    "Packaged application code differs from source: " + name
                )
            checked_modules += 1
    required = {
        "qwindows.dll",
        "qjpeg.dll",
        "qico.dll",
        "qt6core.dll",
        "qt6gui.dll",
        "qt6widgets.dll",
    }
    found = set()
    inventory = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(folder).as_posix()
        lower = path.name.lower()
        found.add(lower)
        check_native_file(relative)
        inventory[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    if not required <= found:
        raise ValueError("Missing required Qt native dependency")
    internal = folder / "_internal"
    verify_payload(root, internal)
    native = transfer_artifact(root)
    private = internal / "desktop_2fa/transfer/_native"
    actual = (
        {p.relative_to(internal).as_posix() for p in private.rglob("*") if p.is_file()}
        if private.exists()
        else set()
    )
    if private.is_symlink() or actual != set(native.values()):
        raise ValueError("Unexpected private native transfer inventory")
    for source, relative in native.items():
        if (internal / relative).is_symlink() or (
            internal / relative
        ).read_bytes() != Path(source).read_bytes():
            raise ValueError(
                "Packaged native transfer component differs from reviewed input"
            )
    for lang in ("en", "pl", "de", "it", "ja"):
        for suffix in ("ts", "qm"):
            relative = Path(f"desktop_2fa/app/translations/{lang}.{suffix}")
            if (internal / relative).read_bytes() != (
                root / "src" / relative
            ).read_bytes():
                raise ValueError("Mismatched translation resource")
    for name in ("LICENSE", "NOTICE"):
        if (internal / "desktop_2fa/app/legal" / name).read_bytes() != (
            root / name
        ).read_bytes():
            raise ValueError("Mismatched legal resource")
    relative = Path("desktop_2fa/app/resources/desktop2fa.ico")
    if (internal / relative).read_bytes() != (root / "src" / relative).read_bytes():
        raise ValueError("Mismatched approved application icon")
    import pefile

    icon_data = (root / "src" / relative).read_bytes()
    _, kind, count = struct.unpack_from("<HHH", icon_data)
    if kind != 1 or count != 9:
        raise ValueError("Invalid approved icon directory")
    with pefile.PE(str(exe)) as image:
        embedded = []
        manifests = []
        for resource in image.DIRECTORY_ENTRY_RESOURCE.entries:
            if resource.id == pefile.RESOURCE_TYPE["RT_ICON"]:
                for identifier in resource.directory.entries:
                    for language in identifier.directory.entries:
                        info = language.data.struct
                        embedded.append(image.get_data(info.OffsetToData, info.Size))
            if resource.id == pefile.RESOURCE_TYPE["RT_MANIFEST"]:
                for identifier in resource.directory.entries:
                    if identifier.id == CREATEPROCESS_MANIFEST_RESOURCE_ID:
                        for language in identifier.directory.entries:
                            info = language.data.struct
                            manifests.append(
                                image.get_data(info.OffsetToData, info.Size)
                            )
        if not manifests:
            raise ValueError("EXE is missing its embedded application manifest")
        for data in manifests:
            verify_windows_manifest(data)
    for index in range(count):
        *_, length, offset = struct.unpack_from("<BBBBHHII", icon_data, 6 + 16 * index)
        if icon_data[offset : offset + length] not in embedded:
            raise ValueError("EXE does not embed the approved application icon")
    metadata = json.loads((internal / "BUILD-INFO.json").read_text(encoding="utf-8"))
    state = source_state(root)
    if state["tracked_changes"] or any(
        metadata.get(key) != value for key, value in state.items()
    ):
        raise ValueError("Source state changed during build or is not committed")
    if metadata["version"] != project_version(root):
        raise ValueError("Artifact version mismatch")
    pe_metadata = verify_pe_metadata(exe, metadata["version"])
    manifest = {
        "installation_guard_protocol": 1,
        "build": metadata,
        "application_modules_verified": checked_modules,
        "windows_metadata": pe_metadata,
        "files_sha256": inventory,
    }
    write_manifest(folder.parent / "Desktop2FA-manifest.json", manifest)
    return manifest


if __name__ == "__main__":
    if sys.argv[1:] == ["invalidate"]:
        invalidate_manifest(Path(__file__).resolve().parents[1])
        raise SystemExit(0)
    if sys.argv[1:] != ["verify"]:
        raise SystemExit("Usage: gui_windows_build.py verify|invalidate")
    result = verify(Path(__file__).resolve().parents[1])
    print(f"Verified {len(result['files_sha256'])} artifact files")
