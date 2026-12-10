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
WATCH_COMMIT = "4b0d1326f1c84dc9a505e3da1a0a3ebe4ba08389"
BORINGSSL_COMMIT = "594a44291086dcc7cef06cabec4c0b47afd674c0"


def _git(source: Path, *arguments: str) -> bytes:
    # Developer-owned checkout, fixed argv operations, never a shell.
    # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-audit, python.lang.security.audit.dangerous-subprocess-use-tainted-env-args
    return subprocess.check_output(
        ["git", "-C", str(source.resolve()), *arguments], shell=False
    )


def verify_sources(root: Path, watch_source: Path | None = None) -> None:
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
    if watch_source is not None:
        if _git(watch_source, "rev-parse", "HEAD").decode().strip() != WATCH_COMMIT:
            raise ValueError("Watch source checkout pin mismatch")
        if _git(
            watch_source,
            "status",
            "--porcelain",
            "--untracked-files=all",
            "--ignore-submodules=none",
        ).strip():
            raise ValueError("Watch source checkout must be clean")
    for name, entry in recorded.items():
        expected_source = "LICENSE" if name == "native/legal/WATCH-LICENSE" else name
        if entry["source"] != expected_source:
            raise ValueError("Native source manifest path mismatch")
        content = (root / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError("Native source hash mismatch")
        if watch_source is not None and content != _git(
            watch_source, "cat-file", "blob", f"{WATCH_COMMIT}:{expected_source}"
        ):
            raise ValueError("Native source differs from pinned Watch blob")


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
        # Trusted developer VS tools, argv list, no shell expansion.
        # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-audit, python.lang.security.audit.dangerous-subprocess-use-tainted-env-args
        found = subprocess.check_output(
            # Match the env-argument rule's narrower argv-list location too.
            # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-tainted-env-args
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
    # Absolute library paths cannot become options; SDK/tool executables are
    # trusted build inputs. Quoting argv for a nonexistent shell would corrupt it.
    # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-audit, python.lang.security.audit.dangerous-subprocess-use-tainted-env-args
    output = subprocess.check_output(command, text=True, shell=False)
    return parse_exports(output, sys.platform)


def inspect_windows_pe(library: Path) -> set[str]:
    """Inspect a developer-supplied PE without loading it or requiring VS tools."""
    import pefile

    with pefile.PE(str(library), fast_load=True) as image:
        if (
            image.FILE_HEADER.Machine != 0x8664
            or not image.FILE_HEADER.Characteristics & 0x2000
        ):
            raise ValueError("Expected an x64 native transfer DLL")
        image.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]]
        )
        exports = getattr(image, "DIRECTORY_ENTRY_EXPORT", None)
        if exports is None:
            raise ValueError("Missing native export directory")
        symbols = exports.symbols
        if any(
            symbol.name is None or symbol.forwarder is not None for symbol in symbols
        ):
            raise ValueError("Unexpected ordinal or forwarded native export")
        try:
            return {symbol.name.decode("ascii") for symbol in symbols}
        except UnicodeDecodeError as error:
            raise ValueError("Non-ASCII native export name") from error


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path)
    parser.add_argument(
        "--windows-pe",
        action="store_true",
        help="Use the build environment's pefile inspector",
    )
    parser.add_argument("--watch-source", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    verify_sources(root, args.watch_source)
    if args.library:
        verify_exports(
            inspect_windows_pe(args.library)
            if args.windows_pe
            else inspect_exports(args.library)
        )
    print(
        "PASS: pinned native sources" + (" and production ABI" if args.library else "")
    )


if __name__ == "__main__":
    main()
