"""Only disposable repositories and synthetic symbol lists; never build user data."""

import hashlib
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location(
    "native_verify", ROOT / "native/tools/verify.py"
)
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


def test_imported_native_sources_match_manifest():
    VERIFY.verify_sources(ROOT)
    header = (ROOT / "native/transfer/core.h").read_text()
    for symbol in VERIFY.CORE_EXPORTS:
        assert symbol + "(" in header
    assert len(VERIFY.CORE_EXPORTS) == 11


@pytest.mark.parametrize("symbol", sorted(VERIFY.CORE_EXPORTS))
def test_production_abi_requires_every_export(symbol):
    VERIFY.verify_exports(set(VERIFY.CORE_EXPORTS))
    with pytest.raises(ValueError, match="ABI/export"):
        VERIFY.verify_exports(set(VERIFY.CORE_EXPORTS) - {symbol})


@pytest.mark.parametrize(
    "symbol",
    ["SPAKE2_CTX_new", "SSL_connect", "d2fa_test_key", "Java_testKey", "d2fa_unknown"],
)
def test_production_abi_rejects_dependency_test_and_unknown_exports(symbol):
    with pytest.raises(ValueError, match="ABI/export"):
        VERIFY.verify_exports(set(VERIFY.CORE_EXPORTS) | {symbol})


@pytest.mark.parametrize(
    "platform,output",
    [
        ("win32", "  1    0 00011000 d2fa_create\n  2    1 00012000 d2fa_close\n"),
        ("darwin", "00000001 T _d2fa_create\n00000002 T _d2fa_close\n"),
        ("linux", "00000001 T d2fa_create\n00000002 T d2fa_close\n"),
    ],
)
def test_platform_symbol_parsing(platform, output):
    assert VERIFY.parse_exports(output, platform) == {"d2fa_create", "d2fa_close"}


@pytest.mark.parametrize("platform", ["win32", "darwin", "linux"])
def test_export_inspector_preserves_shell_metacharacters_as_one_argument(
    monkeypatch, tmp_path, platform
):
    library = tmp_path / "-synthetic & ; $(not-a-command) space.dll"
    calls = []
    monkeypatch.setattr(VERIFY.sys, "platform", platform)
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "trusted SDK"))

    def output(command, **kwargs):
        calls.append((command, kwargs))
        assert kwargs == {"text": True, "shell": False}
        if "-find" in command:
            return str(tmp_path / "trusted SDK/dumpbin.exe") + "\n"
        assert command[-1] == str(library.resolve())
        if platform == "win32":
            return "  1 0 00011000 d2fa_create\n"
        return "00011000 T " + ("_" if platform == "darwin" else "") + "d2fa_create\n"

    monkeypatch.setattr(VERIFY.subprocess, "check_output", output)
    assert VERIFY.inspect_exports(library) == {"d2fa_create"}
    assert len(calls) == (2 if platform == "win32" else 1)
    if platform == "darwin":
        assert calls[-1][0][:2] == ["nm", "-gU"]


def test_source_guard_rejects_checkout_tampering(tmp_path):
    cmake = shutil.which("cmake")
    git = shutil.which("git")
    if not cmake or not git:
        pytest.skip("Developer CMake/Git not available")
    repo = tmp_path / "synthetic-boringssl"
    repo.mkdir()

    def run(*args):
        return subprocess.run(
            [git, "-C", str(repo), *args], check=True, capture_output=True
        )

    run("init")
    (repo / "synthetic.txt").write_text("synthetic source\n")
    run("add", "synthetic.txt")
    run(
        "-c",
        "commit.gpgsign=false",
        "-c",
        "user.name=Synthetic Test",
        "-c",
        "user.email=synthetic@example.test",
        "commit",
        "-m",
        "Synthetic source",
    )
    revision = run("rev-parse", "HEAD").stdout.decode().strip()
    original_bytes = (ROOT / "native/transfer/verify_source.cmake").read_bytes()
    original = original_bytes.decode("utf-8")
    guard = tmp_path / "guard.cmake"
    guard.write_text(original.replace(VERIFY.BORINGSSL_COMMIT, revision))

    def check(clean):
        result = subprocess.run(
            [cmake, f"-DD2FA_BORINGSSL_SOURCE={repo}", "-P", str(guard)],
            capture_output=True,
        )
        assert (result.returncode == 0) is clean

    check(True)
    (repo / "synthetic.txt").write_text("changed source\n")
    check(False)
    run("add", "synthetic.txt")
    check(False)
    run("restore", "--staged", "synthetic.txt")
    (repo / "synthetic.txt").write_text("synthetic source\n")
    check(True)
    extra = repo / "extra.txt"
    extra.write_text("synthetic untracked source")
    check(False)
    extra.unlink()
    guard.write_text(original)  # Synthetic clean checkout still has the wrong pin.
    check(False)
    assert (ROOT / "native/transfer/verify_source.cmake").read_bytes() == original_bytes


@pytest.mark.parametrize(
    "mode",
    [
        "contents",
        "hash-and-contents",
        "source-path",
        "missing",
        "extra",
        "pin",
        "upstream-dirty",
        "upstream-pin",
    ],
)
def test_vendored_tampering_rejected_against_original_git_blobs(
    tmp_path, monkeypatch, mode
):
    git = shutil.which("git")
    if not git:
        pytest.skip("Developer Git not available")
    local = tmp_path / "local"
    upstream = tmp_path / "upstream"
    shutil.copytree(ROOT / "native/transfer", local / "native/transfer")
    shutil.copytree(ROOT / "native/legal", local / "native/legal")
    manifest = json.loads((ROOT / "native/source-manifest.json").read_bytes())
    shutil.copytree(ROOT / "native/transfer", upstream / "native/transfer")
    shutil.copyfile(ROOT / "native/legal/WATCH-LICENSE", upstream / "LICENSE")

    def run(*args):
        return subprocess.run(
            [git, "-C", str(upstream), *args], check=True, capture_output=True
        )

    run("init")
    run("add", ".")
    run(
        "-c",
        "commit.gpgsign=false",
        "-c",
        "user.name=Synthetic Test",
        "-c",
        "user.email=synthetic@example.test",
        "commit",
        "-m",
        "Synthetic upstream",
    )
    revision = run("rev-parse", "HEAD").stdout.decode().strip()
    manifest["commit"] = revision
    monkeypatch.setattr(VERIFY, "WATCH_COMMIT", revision)
    manifest_path = local / "native/source-manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    VERIFY.verify_sources(local, upstream)
    target = local / "native/transfer/core.cc"
    if mode in {"contents", "hash-and-contents"}:
        target.write_bytes(target.read_bytes() + b"\n// synthetic tamper\n")
        if mode == "hash-and-contents":
            manifest["files"]["native/transfer/core.cc"]["sha256"] = hashlib.sha256(
                target.read_bytes()
            ).hexdigest()
    elif mode == "source-path":
        manifest["files"]["native/transfer/core.cc"][
            "source"
        ] = "native/transfer/core.h"
    elif mode == "missing":
        target.unlink()
    elif mode == "extra":
        (local / "native/transfer/synthetic-extra.cc").write_text("synthetic")
    elif mode == "upstream-dirty":
        (upstream / "native/transfer/core.cc").write_text("synthetic dirty upstream")
    elif mode == "upstream-pin":
        run(
            "-c",
            "commit.gpgsign=false",
            "-c",
            "user.name=Synthetic Test",
            "-c",
            "user.email=synthetic@example.test",
            "commit",
            "--allow-empty",
            "-m",
            "Synthetic wrong pin",
        )
    else:
        manifest["commit"] = "0" * 40
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        VERIFY.verify_sources(local, upstream)


def test_git_blob_reader_uses_one_argv_without_shell(monkeypatch, tmp_path):
    source = tmp_path / "synthetic & ; $(not-a-command) repository"

    def output(command, **kwargs):
        assert command == [
            "git",
            "-C",
            str(source.resolve()),
            "cat-file",
            "blob",
            "1" * 40 + ":native/transfer/core.h",
        ]
        assert kwargs == {"shell": False}
        return b"synthetic original blob\r\n"

    monkeypatch.setattr(VERIFY.subprocess, "check_output", output)
    assert (
        VERIFY._git(source, "cat-file", "blob", "1" * 40 + ":native/transfer/core.h")
        == b"synthetic original blob\r\n"
    )
