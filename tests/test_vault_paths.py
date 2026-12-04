"""Synthetic filename-policy integration; no real user directories are inspected."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from desktop_2fa.cli import helpers
from desktop_2fa.cli.main import app
from desktop_2fa.vault_paths import AmbiguousVaultPath, default_vault_path


@pytest.fixture
def home(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.delenv("DESKTOP_2FA_VAULT", raising=False)
    directory = tmp_path / ".desktop-2fa"
    directory.mkdir()
    return directory


@pytest.mark.parametrize(
    "legacy,current", [(False, False), (True, False), (False, True)]
)
def test_default_selection_does_not_change_files(home, legacy, current):
    if legacy:
        (home / "vault").write_bytes(b"synthetic legacy")
    if current:
        (home / "vault.d2fa").write_bytes(b"synthetic current")
    before = {p.name: p.read_bytes() for p in home.iterdir()}
    assert default_vault_path() == home / ("vault" if legacy else "vault.d2fa")
    assert {p.name: p.read_bytes() for p in home.iterdir()} == before


def test_both_defaults_require_explicit_selection(home, monkeypatch):
    for name in ("vault", "vault.d2fa"):
        (home / name).write_bytes(b"synthetic unchanged")
    with pytest.raises(AmbiguousVaultPath):
        helpers.resolve_vault_path()
    result = CliRunner().invoke(app, ["vault", "path"])
    assert result.exit_code == 6
    assert "Both default vault files exist" in result.output
    for name in ("vault", "vault.d2fa"):
        path = home / name
        result = CliRunner().invoke(app, ["--vault", str(path), "vault", "path"])
        assert result.exit_code == 0 and repr(str(path)) in result.output
        assert path.read_bytes() == b"synthetic unchanged"
    monkeypatch.setenv("DESKTOP_2FA_VAULT", str(home / "vault"))
    assert helpers.resolve_vault_path() == str(home / "vault")
    assert helpers.resolve_vault_path(home / "vault.d2fa") == str(home / "vault.d2fa")


def test_version_is_available_even_with_ambiguous_defaults(home):
    (home / "vault").touch()
    (home / "vault.d2fa").touch()
    for args in ([], ["--version"]):
        assert CliRunner().invoke(app, args).exit_code == 0


@pytest.mark.parametrize("failure", [PermissionError, OSError])
def test_stat_errors_do_not_select_a_new_vault(home, monkeypatch, failure):
    original = Path.lstat

    def stat(path, *args, **kwargs):
        if path == home / "vault":
            raise failure("synthetic inaccessible legacy")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", stat)
    with pytest.raises(failure):
        default_vault_path()
    assert not list(home.iterdir())


def test_legacy_directory_is_not_treated_as_missing(home):
    (home / "vault").mkdir()
    assert default_vault_path() == home / "vault"
    assert not (home / "vault.d2fa").exists()


def test_renaming_supported_vault_preserves_bytes_and_authentication(tmp_path):
    from desktop_2fa.vault import Vault
    from desktop_2fa.vault.vault import InvalidPassword

    old, new = tmp_path / "legacy.bin", tmp_path / "renamed.d2fa"
    password = "SYNTHETIC strong passphrase for filename tests 7614"
    vault = Vault()
    vault.save(old, password)
    before = old.read_bytes()
    old.rename(new)
    assert new.read_bytes() == before
    assert Vault.load(new, password).data == vault.data
    with pytest.raises(InvalidPassword):
        Vault.load(new, "SYNTHETIC wrong password")
    assert new.read_bytes() == before


def test_cli_creates_new_default_and_reopens_it(home):
    from desktop_2fa.vault import Vault

    password = "SYNTHETIC strong passphrase for filename tests 7614"
    result = CliRunner().invoke(app, ["--password", password, "vault", "init"])
    assert result.exit_code == 0, result.output
    path = home / "vault.d2fa"
    assert path.is_file() and not (home / "vault").exists()
    assert not Vault.load(path, password).entries


@pytest.mark.parametrize("directory", [False, True])
def test_invalid_legacy_default_is_not_replaced(home, directory):
    legacy = home / "vault"
    if directory:
        legacy.mkdir()
    else:
        legacy.write_bytes(b"synthetic malformed vault")
    result = CliRunner().invoke(app, ["--password", "SYNTHETIC password", "list"])
    assert result.exit_code != 0
    assert not (home / "vault.d2fa").exists()
    if not directory:
        assert legacy.read_bytes() == b"synthetic malformed vault"


def test_textual_launch_receives_shared_default_path(home, monkeypatch):
    import desktop_2fa.ui_textual.app as textual_app

    calls = []
    monkeypatch.setattr(
        textual_app, "run_textual", lambda path, password, **kwargs: calls.append(path)
    )
    result = CliRunner().invoke(app, ["ui"])
    assert result.exit_code == 0, result.output
    assert calls == [str(home / "vault.d2fa")]
    assert not list(home.iterdir())


def test_textual_refuses_ambiguous_defaults_before_launch(home, monkeypatch):
    import desktop_2fa.ui_textual.app as textual_app

    for name in ("vault", "vault.d2fa"):
        (home / name).write_bytes(b"synthetic unchanged")
    calls = []
    monkeypatch.setattr(textual_app, "run_textual", lambda *a, **k: calls.append(a))
    result = CliRunner().invoke(app, ["ui"])
    assert result.exit_code == 6
    assert "Both default vault files exist" in result.output
    assert not calls
    assert {p.name for p in home.iterdir()} == {"vault", "vault.d2fa"}
    assert all(p.read_bytes() == b"synthetic unchanged" for p in home.iterdir())


def test_unknown_home_has_actionable_error_and_explicit_path_bypass(
    monkeypatch, tmp_path
):
    from desktop_2fa.vault_paths import HomeDirectoryUnavailable

    def unknown_home():
        raise RuntimeError("synthetic private diagnostic")

    monkeypatch.setattr(Path, "home", unknown_home)
    monkeypatch.delenv("DESKTOP_2FA_VAULT", raising=False)
    with pytest.raises(HomeDirectoryUnavailable):
        default_vault_path()
    result = CliRunner().invoke(app, ["vault", "path"])
    assert result.exit_code == 1
    assert "Cannot determine the home directory" in result.output
    assert "--vault" in result.output
    assert "synthetic private diagnostic" not in result.output
    explicit = tmp_path / "explicit.d2fa"
    result = CliRunner().invoke(app, ["--vault", str(explicit), "vault", "path"])
    assert result.exit_code == 0 and repr(str(explicit)) in result.output
    monkeypatch.setenv("DESKTOP_2FA_VAULT", str(explicit))
    assert helpers.resolve_vault_path() == str(explicit)
    assert not list(tmp_path.iterdir())
    monkeypatch.delenv("DESKTOP_2FA_VAULT")
    for args in ([], ["--version"]):
        assert CliRunner().invoke(app, args).exit_code == 0
