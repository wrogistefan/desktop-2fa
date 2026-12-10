"""Memory-only copied sources and spoof-resistant, secret-free row previews."""

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from desktop_2fa.transfer.protocol.codec import MAX_ACCOUNTS, ErrorCode, Offer
from desktop_2fa.transfer.protocol.source import (
    SelectionError,
    build_offer,
    entry_issue,
    validate_entries,
)
from desktop_2fa.vault.models import TotpEntry


def transfer_error(code: ErrorCode) -> str:
    """Fixed actionable text; never interpolate peer input or account secrets."""
    return {
        ErrorCode.INVALID_MESSAGE: "Transfer data is incomplete or damaged. End this session and try again.",
        ErrorCode.UNSUPPORTED_VERSION: "Desktop and Watch use incompatible transfer versions. Use compatible applications.",
        ErrorCode.INVALID_ACCOUNT: "An account has missing or invalid details. Check its name and secret.",
        ErrorCode.UNSUPPORTED_TOTP: "An account uses unsupported TOTP settings. Use SHA1/SHA256/SHA512, 6 or 8 digits, and a period of 1–86400 seconds.",
        ErrorCode.LIMIT_EXCEEDED: "Select between 1 and 50 accounts. Split larger vaults into separate transfers.",
        ErrorCode.DUPLICATE_IN_BATCH: "Selected accounts contain duplicate names or secrets. Send each account once.",
        ErrorCode.NAME_CONFLICT: "Watch already has an account with this name and different details. Review it on Watch.",
        ErrorCode.PARAMETER_CONFLICT: "Watch already has this secret with different TOTP settings. Review it on Watch.",
        ErrorCode.TX_CONFLICT: "Watch rejected inconsistent transfer data. End this session and start a new transfer.",
        ErrorCode.BUSY: "Watch is busy. Finish its current operation before trying again.",
        ErrorCode.VAULT_LOCKED: "Unlock the vault on Watch before starting a new transfer.",
        ErrorCode.STORAGE_ERROR: "Watch could not complete its save operation. Check Watch storage and the result shown above.",
        ErrorCode.SESSION_EXPIRED: "The transfer session expired. Start a new session on both devices.",
        ErrorCode.TOO_LATE: "Watch has already started saving. Wait for the confirmed result.",
    }[code]


def visible(value: str) -> str:
    """Escape control/formatting characters for display, never modify wire names."""
    result = []
    for char in value:
        if char == "\\":
            result.append("\\\\")
        elif unicodedata.category(char) in {"Cc", "Cf", "Cs", "Zl", "Zp"}:
            result.append(
                f"\\u{ord(char):04x}" if ord(char) <= 0xFFFF else f"\\U{ord(char):08x}"
            )
        else:
            result.append(char)
    return "".join(result)


@dataclass(frozen=True, repr=False)
class Row:
    """Secret-free escaped preview with a source-local identity and eligibility."""

    identity: int
    label: str
    parameters: str
    issue: ErrorCode | None

    def __repr__(self) -> str:
        return "Row(redacted)"


class Source:
    """Stable local row IDs survive filtering/removal; not wire account IDs.

    A source never reads/writes a file. clear() drops owned references, without
    promising erasure of Python/runtime copies. Unsupported vault rows remain
    visible and unchanged, and cannot be selected for this wire protocol.
    """

    def __init__(self, entries: Sequence[TotpEntry] = ()) -> None:
        self._entries = {
            index: entry.model_copy(deep=True) for index, entry in enumerate(entries)
        }
        self._next = len(self._entries)
        self._selected: set[int] = set()

    def __repr__(self) -> str:
        return "Source(redacted)"

    @property
    def count(self) -> int:
        return len(self._entries)

    @property
    def selected(self) -> frozenset[int]:
        return frozenset(self._selected)

    def rows(self, search: str = "") -> tuple[Row, ...]:
        result = []
        for identity, entry in self._entries.items():

            def name(value: str | None, missing: str) -> str:
                value = value or missing
                return visible(value[:256]) + (
                    "… [preview truncated]" if len(value) > 256 else ""
                )

            label = f"{name(entry.account_name, '(no name)')} ({name(entry.issuer, '(no issuer)')})"
            if search.casefold() in label.casefold():
                result.append(
                    Row(
                        identity,
                        label,
                        f"{entry.algorithm} / {entry.digits} digits / {entry.period}s",
                        entry_issue(entry),
                    )
                )
        return tuple(result)

    def select(self, identity: int, selected: bool) -> None:
        entry = self._entries.get(identity)
        if entry is None or (selected and entry_issue(entry) is not None):
            raise SelectionError(ErrorCode.INVALID_ACCOUNT, ())
        if selected:
            if identity not in self._selected and len(self._selected) >= MAX_ACCOUNTS:
                raise SelectionError(ErrorCode.LIMIT_EXCEEDED, ())
            self._selected.add(identity)
        else:
            self._selected.discard(identity)

    def append(self, entry: TotpEntry) -> None:
        # Validate the whole temporary batch, including duplicate decoded keys.
        validate_entries([*self._entries.values(), entry])
        self._entries[self._next] = entry.model_copy(deep=True)
        self._selected.add(self._next)
        self._next += 1

    def remove(self, identity: int) -> None:
        self._entries.pop(identity, None)
        self._selected.discard(identity)

    def freeze(self) -> Offer:
        return build_offer(
            [
                entry
                for identity, entry in self._entries.items()
                if identity in self._selected
            ]
        )

    def validate(self) -> None:
        validate_entries(
            [
                entry
                for identity, entry in self._entries.items()
                if identity in self._selected
            ]
        )

    def clear(self) -> None:
        self._entries.clear()
        self._selected.clear()
