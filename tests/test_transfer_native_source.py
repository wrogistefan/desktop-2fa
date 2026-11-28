"""Only disposable repositories and synthetic symbol lists; never build user data."""

import hashlib
import importlib.util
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
    original = (ROOT / "native/transfer/verify_source.cmake").read_text()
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
    assert (
        hashlib.sha256(
            (ROOT / "native/transfer/verify_source.cmake").read_bytes()
        ).hexdigest()
        == hashlib.sha256(original.encode()).hexdigest()
    )
