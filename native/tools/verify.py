"""Developer source/ABI guards. No account, credential or runtime data access."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CORE_EXPORTS = frozenset(
    {
        "d2fa_create",
        "d2fa_message",
        "d2fa_finish",
        "d2fa_tls_start",
        "d2fa_tls_step",
        "d2fa_tls_feed",
        "d2fa_tls_drain",
        "d2fa_tls_write",
        "d2fa_tls_read",
        "d2fa_disconnect",
        "d2fa_close",
    }
)
WATCH_COMMIT = "ff387fb6aaf3fa4316d4f10de3d0b6a24a7521d7"
BORINGSSL_COMMIT = "594a44291086dcc7cef06cabec4c0b47afd674c0"


def verify_sources(root: Path) -> None:
    manifest = json.loads((root / "native/source-manifest.json").read_bytes())
    if (
        manifest["repository"] != "https://github.com/wrogistefan/desktop-2fa-watch"
        or manifest["commit"] != WATCH_COMMIT
        or manifest["boringssl_commit"] != BORINGSSL_COMMIT
    ):
        raise ValueError("Native source manifest pin mismatch")
    recorded = manifest["files"]
    actual = {
        path.relative_to(root).as_posix()
        for path in (root / "native/transfer").rglob("*")
        if path.is_file()
    } | {"native/legal/WATCH-LICENSE"}
    if set(recorded) != actual:
        raise ValueError("Native source manifest file set mismatch")
    for name, entry in recorded.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Native source hash mismatch")


def parse_exports(output: str, platform: str) -> set[str]:
    if platform == "win32":
        return set(
            re.findall(
                r"^\s*\d+\s+[0-9A-Fa-f]+\s+[0-9A-Fa-f]+\s+(\S+)",
                output,
                re.MULTILINE,
            )
        )
    symbols = {line.split()[-1] for line in output.splitlines() if line.strip()}
    return (
        {name.removeprefix("_") for name in symbols}
        if platform == "darwin"
        else symbols
    )


def verify_exports(symbols: set[str]) -> None:
    # Exact C ABI: missing functions and unknown/test/dependency exports fail.
    if symbols != CORE_EXPORTS:
        raise ValueError("Native production ABI/export guard failed")


def inspect_exports(library: Path) -> set[str]:
    if sys.platform == "win32":
        vswhere = (
            Path(os.environ["ProgramFiles(x86)"])
            / "Microsoft Visual Studio/Installer/vswhere.exe"
        )
        found = subprocess.check_output(
            [
                str(vswhere),
                "-latest",
                "-products",
                "*",
                "-requires",
                "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                "-find",
                r"VC\Tools\MSVC\**\bin\Hostx64\x64\dumpbin.exe",
            ],
            text=True,
            shell=False,
        ).splitlines()
        if not found:
            raise ValueError("Developer dumpbin tool unavailable")
        command = [found[0], "/EXPORTS", str(library.resolve())]
    elif sys.platform == "darwin":
        command = ["nm", "-gU", str(library.resolve())]
    elif sys.platform.startswith("linux"):
        command = ["nm", "-D", "--defined-only", str(library.resolve())]
    else:
        raise ValueError("No native export inspector for this platform")
    return parse_exports(
        subprocess.check_output(command, text=True, shell=False), sys.platform
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    verify_sources(root)
    if args.library:
        verify_exports(inspect_exports(args.library))
    print(
        "PASS: pinned native sources" + (" and production ABI" if args.library else "")
    )


if __name__ == "__main__":
    main()
