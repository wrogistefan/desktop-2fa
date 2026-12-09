"""Opt-in host wheel assembly from an explicitly trusted production artifact.

No compiler, download, automatic search or runtime loading is performed here.
The ordinary source/pure wheel remains independent of native build tools.
"""

import hashlib
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

BORINGSSL_LICENSE_SHA256 = (
    "827c8d8fc207c2392794eef9e00fe246f9f61fdcc132556c275be3dd8c3cd97f"
)


def host_target() -> tuple[str, str]:
    targets = {
        ("win32", "amd64"): ("d2fa_transfer.dll", "win_amd64"),
        ("linux", "x86_64"): ("libd2fa_transfer.so", "linux_x86_64"),
        ("darwin", "arm64"): ("libd2fa_transfer.dylib", "macosx_15_0_arm64"),
    }
    try:
        return targets[sys.platform, platform.machine().lower()]
    except KeyError:
        raise ValueError("Unverified native wheel host") from None


def artifact_files(
    root: Path, directory: Path, *, windows_pe: bool = False
) -> tuple[str, dict[str, str]]:
    if not directory.is_absolute() or directory.is_symlink() or not directory.is_dir():
        raise ValueError("Native artifact must be an explicit absolute directory")
    filename, tag = host_target()
    expected = {
        filename,
        "core.h",
        "source-manifest.json",
        "DESKTOP-LICENSE",
        "WATCH-LICENSE",
        "BORINGSSL-LICENSE",
    }
    if {path.name for path in directory.iterdir()} != expected:
        raise ValueError("Unexpected native artifact file set")
    if any(not path.is_file() or path.is_symlink() for path in directory.iterdir()):
        raise ValueError("Native artifact must contain regular files")
    for name, source in {
        "core.h": "native/transfer/core.h",
        "source-manifest.json": "native/source-manifest.json",
        "DESKTOP-LICENSE": "LICENSE",
        "WATCH-LICENSE": "native/legal/WATCH-LICENSE",
    }.items():
        if (directory / name).read_bytes() != (root / source).read_bytes():
            raise ValueError("Native artifact provenance mismatch")
    if (
        hashlib.sha256(
            (directory / "BORINGSSL-LICENSE").read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        != BORINGSSL_LICENSE_SHA256
    ):
        raise ValueError("Pinned BoringSSL license mismatch")
    # The artifact is trusted developer/CI input. Inspect it, do not execute it.
    # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-audit, python.lang.security.audit.dangerous-subprocess-use-tainted-env-args
    subprocess.run(
        [
            sys.executable,
            str(root / "native/tools/verify.py"),
            "--library",
            str(directory / filename),
            *(["--windows-pe"] if windows_pe else []),
        ],
        check=True,
        shell=False,
    )
    if sys.platform == "darwin":
        # The tag must not promise support below the actual deployment target.
        # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-audit, python.lang.security.audit.dangerous-subprocess-use-tainted-env-args
        output = subprocess.check_output(
            ["otool", "-l", str(directory / filename)], text=True, shell=False
        )
        minimums = re.findall(r"^\s*minos\s+(\d+\.\d+(?:\.\d+)?)\s*$", output, re.M)
        if len(minimums) != 1 or tuple(map(int, minimums[0].split("."))) not in {
            (15, 0),
            (15, 0, 0),
        }:
            raise ValueError("Unverified macOS deployment target")
    return tag, {
        str(directory / name): f"desktop_2fa/transfer/_native/{name}"
        for name in sorted(expected)
    }


class NativeWheelHook(BuildHookInterface):
    def initialize(self, version, build_data):
        # Never put a developer binary in an sdist, including sdist->wheel builds.
        if self.target_name != "wheel":
            return
        root = Path(self.root)
        private = root / "src/desktop_2fa/transfer/_native"
        if private.exists():
            raise ValueError("Build from sources without an installed native directory")
        directory = os.environ.get("D2FA_NATIVE_ARTIFACT")
        if directory is None:
            return
        if version != "standard":
            raise ValueError("Native artifact requires a standard non-editable wheel")
        tag, files = artifact_files(root, Path(directory))
        build_data["pure_python"] = False
        build_data["tag"] = f"py3-none-{tag}"
        build_data["force_include"].update(files)
