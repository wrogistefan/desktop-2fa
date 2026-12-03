"""The existing interactive score/confirmation policy, without CLI imports."""

import tomllib
from pathlib import Path

from desktop_2fa.vault.password_strength import evaluate_password_strength

from .vault_session import VaultFailure


def check_creation_password(
    password: str, allow_weak: bool, *, config_path: Path | None = None
) -> VaultFailure | None:
    """Call in a worker. Ignore evaluator feedback; it can contain input values."""
    if not password.strip():
        return VaultFailure.INVALID_INPUT
    path = (
        config_path
        if config_path is not None
        else Path.home() / ".config/d2fa/config.toml"
    )
    try:
        with path.open("rb") as source:
            config = tomllib.load(source)
    except FileNotFoundError:
        config = {}
    except (OSError, ValueError):
        return VaultFailure.CONFIGURATION
    security = config.get("security", {})
    if not isinstance(security, dict):
        return VaultFailure.CONFIGURATION
    reject = security.get("reject_weak_passwords", False)
    if not isinstance(reject, bool):
        return VaultFailure.CONFIGURATION
    if evaluate_password_strength(password)["score"] < 3:
        if reject:
            return VaultFailure.WEAK_REJECTED
        if not allow_weak:
            return VaultFailure.WEAK_PASSWORD
    return None
