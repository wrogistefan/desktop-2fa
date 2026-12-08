"""Import reviewed notices from checksum-pinned Qt source archives, offline."""

import argparse
import hashlib
import json
import posixpath
import tarfile
from pathlib import Path, PurePosixPath

SOURCES = {
    "qtbase": (
        "qtbase-everywhere-src-6.12.1.tar.xz",
        "cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53",
        "https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/",
    ),
    "pyside": (
        "pyside-setup-everywhere-src-6.12.1.tar.xz",
        "0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300",
        "https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/",
    ),
    "qttranslations": (
        "qttranslations-everywhere-src-6.12.1.tar.xz",
        "5d537a0b849df9a0586fb20435ce232bc3e21e95025134f6ea8f5cc19622158a",
        "https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/",
    ),
}


def import_notices(archives: Path, output: Path) -> None:
    if output.exists():
        raise ValueError(
            "Choose a new output directory; do not overwrite reviewed notices"
        )
    collected = {}
    provenance = {}
    for label, (filename, digest, base_url) in SOURCES.items():
        archive = archives / filename
        if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
            raise ValueError("Source archive checksum mismatch")
        with tarfile.open(archive) as source:
            members = {member.name: member for member in source.getmembers()}
            selected = {
                name
                for name, member in members.items()
                if member.isfile()
                and ("/LICENSES/" in name or name.endswith("/qt_attribution.json"))
            }
            for name in sorted(selected):
                if not name.endswith("/qt_attribution.json"):
                    continue
                stream = source.extractfile(members[name])
                assert stream is not None
                # The pinned upstream has literal newlines inside some strings.
                data = json.loads(stream.read().decode("utf-8"), strict=False)
                entries = data if isinstance(data, list) else [data]
                for entry in entries:
                    for key in ("LicenseFile", "LicenseFiles"):
                        references = entry.get(key, [])
                        if isinstance(references, str):
                            references = [references]
                        for reference in references:
                            selected.add(
                                posixpath.normpath(
                                    posixpath.join(posixpath.dirname(name), reference)
                                )
                            )
            for name in sorted(selected):
                path = PurePosixPath(name)
                if path.is_absolute() or ".." in path.parts or "\\" in name:
                    raise ValueError("Unsafe upstream notice path")
                member = members[name]
                if not member.isfile() or member.size > 4 * 1024 * 1024:
                    raise ValueError("Invalid upstream notice member")
                stream = source.extractfile(member)
                assert stream is not None
                relative = PurePosixPath(label, *path.parts[1:]).as_posix()
                collected[relative] = stream.read()
        provenance[label] = {"url": base_url + filename, "sha256": digest}
    output.mkdir(parents=True)
    for relative, data in collected.items():
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    (output / "SOURCE-INDEX.json").write_text(
        json.dumps(
            {
                "scope": "Upstream reference superset; not an inventory of shipped components",
                "sources": provenance,
                "files_sha256": {
                    name: hashlib.sha256(data).hexdigest()
                    for name, data in sorted(collected.items())
                },
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    import_notices(arguments.archives, arguments.output)
