"""Filename policy only; encrypted vault formats are independent of suffixes."""

from pathlib import Path

VAULT_EXTENSION = ".d2fa"
DEFAULT_VAULT_NAME = "vault" + VAULT_EXTENSION
LEGACY_VAULT_NAME = "vault"


class AmbiguousVaultPath(ValueError):
    """Both default names exist and require an explicit user choice."""


def _present(path: Path) -> bool:
    # lstat retains broken symlinks and propagates access errors. A failed stat
    # must not silently authorize creation of a different default vault.
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def default_vault_path() -> Path:
    directory = Path.home() / ".desktop-2fa"
    current = directory / DEFAULT_VAULT_NAME
    legacy = directory / LEGACY_VAULT_NAME
    current_present, legacy_present = _present(current), _present(legacy)
    if current_present and legacy_present:
        raise AmbiguousVaultPath()
    return legacy if legacy_present else current


def new_gui_vault_path(path: Path) -> Path:
    """Append the default suffix only to a suffixless GUI creation choice."""
    return path if path.suffix else path.with_name(path.name + VAULT_EXTENSION)
