"""Read-only presentation helpers; the existing TOTP engine stays unchanged."""

import unicodedata

from desktop_2fa.totp.generator import generate
from desktop_2fa.vault.models import TotpEntry


def display_name(value: str) -> str:
    """Bound untrusted labels and make control/format characters visible."""
    pieces = []
    for char in value[:160]:
        if char == "\\":
            pieces.append("\\\\")
        elif unicodedata.category(char) in {"Cc", "Cf", "Cs", "Zl", "Zp"}:
            pieces.append(f"\\u{ord(char):04x}")
        else:
            pieces.append(char)
    return "".join(pieces) + ("…" if len(value) > 160 else "")


def code_at(entry: TotpEntry, timestamp: int) -> tuple[str, int]:
    code = generate(
        entry.secret,
        timestamp=timestamp,
        digits=entry.digits,
        period=entry.period,
        algorithm=entry.algorithm,
    )
    return code, entry.period - timestamp % entry.period
