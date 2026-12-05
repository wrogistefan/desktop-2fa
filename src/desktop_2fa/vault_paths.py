"""Vault location/filename policy; encrypted formats are independent of paths."""

from pathlib import Path

VAULT_EXTENSION = ".d2fa"
DEFAULT_VAULT_NAME = "vault" + VAULT_EXTENSION
LEGACY_VAULT_NAME = "vault"


class AmbiguousVaultPath(ValueError):
    """Both default names exist and require an explicit user choice."""


class HomeDirectoryUnavailable(OSError):
    """The default location cannot be selected without a known home directory."""


def _present(path: Path) -> bool:
    # lstat retains broken symlinks and propagates access errors. A failed stat
    # must not silently authorize creation of a different default vault.
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def default_vault_directory() -> Path:
    """Return the shared directory without inspecting or creating any files."""
    try:
        return Path.home() / ".desktop-2fa"
    except RuntimeError:
        raise HomeDirectoryUnavailable() from None


def default_vault_path() -> Path:
    directory = default_vault_directory()
    current = directory / DEFAULT_VAULT_NAME
    legacy = directory / LEGACY_VAULT_NAME
    current_present, legacy_present = _present(current), _present(legacy)
    if current_present and legacy_present:
        raise AmbiguousVaultPath()
    return legacy if legacy_present else current


def new_gui_vault_path(path: Path) -> Path:
    """Append only to suffixless names; preserve explicit suffixes like .bin/.vault."""
    return path if path.suffix else path.with_name(path.name + VAULT_EXTENSION)
