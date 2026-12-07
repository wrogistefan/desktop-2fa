"""Verify reviewed runtime legal materials and corresponding Qt source archives."""

import argparse
import hashlib
import json
import platform
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath

from import_qt_legal import SOURCES

REQUIRED = {
    "README.txt",
    "upstream/qtbase/LICENSES/LGPL-3.0-only.txt",
    "upstream/qtbase/LICENSES/GPL-3.0-only.txt",
    "upstream/pyside/LICENSES/LGPL-3.0-only.txt",
    "other/Python-3.13.11-LICENSE.txt",
    "other/zxcvbn-python-4.4.24-LICENSE.txt",
    "other/OpenSSL-3.0.18-LICENSE.txt",
    "other/OpenSSL-4.1.1-LICENSE.txt",
    "other/Mesa-llvmpipe.txt",
    "other/Argon2-LICENSE.txt",
    "other/PyInstaller-6.22.3-COPYING.txt",
    "other/nanobind-reference-LICENSE.txt",
    "other/nanobind-robin-map-LICENSE.txt",
    "other/Zint-header-notices.txt",
    "rust-reference/SOURCE-INDEX.json",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def materials(root: Path) -> dict[str, str]:
    folder = root / "packaging/legal/runtime"
    index = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if index.get("schema") != 1 or index.get("python") != "3.13.11":
        raise ValueError("Unsupported runtime legal manifest")
    expected = index.get("files_sha256")
    if not isinstance(expected, dict) or not REQUIRED <= expected.keys():
        raise ValueError("Missing required runtime legal material")
    requirements = (root / "scripts/gui-windows-requirements.txt").read_text(
        encoding="utf-8"
    )
    if (
        index.get("requirements_sha256")
        != hashlib.sha256(requirements.encode("utf-8")).hexdigest()
    ):
        raise ValueError("Dependency pins changed; review runtime legal materials")
    for name, digest in expected.items():
        path = PurePosixPath(name)
        if (
            not isinstance(digest, str)
            or path.is_absolute()
            or ".." in path.parts
            or "\\" in name
            or ":" in name
            or not name
            or name == "manifest.json"
        ):
            raise ValueError("Unsafe runtime legal inventory")
        candidate = folder / name
        if candidate.is_symlink() or sha256(candidate) != digest:
            raise ValueError("Runtime legal material differs from reviewed bytes")
    actual = {
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if p.is_file() and p != folder / "manifest.json"
    }
    if actual != expected.keys():
        raise ValueError("Unexpected runtime legal file inventory")
    return expected


def source_files(root: Path) -> list[Path]:
    paths = []
    for filename, digest, _ in SOURCES.values():
        candidate = root / "build/license-sources" / filename
        if candidate.is_symlink() or sha256(candidate) != digest:
            raise ValueError("Corresponding Qt source archive checksum mismatch")
        paths.append(candidate)
    return paths


def verify_payload(root: Path, internal: Path) -> None:
    expected = materials(root)
    source = root / "packaging/legal/runtime"
    target = internal / "desktop_2fa/app/legal/third-party"
    for name in (*expected, "manifest.json"):
        if (target / name).read_bytes() != (source / name).read_bytes():
            raise ValueError("Packaged runtime legal material is missing or changed")
    archives = source_files(root)
    for archive in archives:
        if sha256(target / "sources" / archive.name) != sha256(archive):
            raise ValueError("Packaged corresponding source archive differs")
    actual = {
        path.relative_to(target).as_posix()
        for path in target.rglob("*")
        if path.is_file()
    }
    if actual != {*expected, "manifest.json", *(f"sources/{p.name}" for p in archives)}:
        raise ValueError("Unexpected packaged runtime legal inventory")


def bootstrap(root: Path) -> None:
    materials(root)
    if platform.python_version() != "3.13.11":
        raise ValueError("Reviewed Windows build requires Python 3.13.11")
    folder = root / "build/license-sources"
    folder.mkdir(parents=True, exist_ok=True)
    for filename, digest, base_url in SOURCES.values():
        destination = folder / filename
        if destination.exists():
            if destination.is_symlink() or sha256(destination) != digest:
                raise ValueError("Cached corresponding source checksum mismatch")
            continue
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as stream:
                temporary = Path(stream.name)
                # Fixed official HTTPS URLs; downloads are data, never executed.
                with urllib.request.urlopen(
                    base_url + filename, timeout=60
                ) as response:
                    total = 0
                    while block := response.read(1024 * 1024):
                        total += len(block)
                        if total > 100 * 1024 * 1024:
                            raise ValueError("Corresponding source archive too large")
                        stream.write(block)
            if sha256(temporary) != digest:
                raise ValueError("Downloaded corresponding source checksum mismatch")
            temporary.replace(destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    source_files(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    arguments = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if arguments.fetch:
        bootstrap(root)
    else:
        materials(root)
        source_files(root)
    print("Reviewed runtime notices and corresponding source checksums verified.")
