"""Build an immutable outgoing copy; never read/write a vault or its password."""

import base64
import secrets
from collections.abc import Sequence

from desktop_2fa.utils.base32 import InvalidSecret, decode_base32
from desktop_2fa.vault.models import TotpEntry

from .codec import (
    MAX_ACCOUNTS,
    MAX_FRAME,
    ErrorCode,
    Offer,
    ProtocolError,
    decode_secret,
    json_bytes,
    parse_account,
    parse_offer,
    reject,
)


class SelectionError(ProtocolError):
    """Positions in the supplied selection, not names or persistent account IDs."""

    def __init__(
        self,
        code: ErrorCode,
        positions: tuple[int, ...],
        issues: tuple[tuple[int, ErrorCode], ...] = (),
    ) -> None:
        self.positions = positions
        self.issues = issues
        super().__init__(code)


def _source_secret(secret: str) -> str | None:
    # Bound source formatting work too; an extremely space-padded legacy key
    # remains stored intact but is ineligible for this memory-only operation.
    if len(secret) > MAX_FRAME:
        return None
    try:
        decoded = decode_base32(secret)
        canonical = base64.b32encode(decoded).decode("ascii").rstrip("=")
        # Do not repair noncanonical trailing bits accepted by the legacy loader.
        if secret.replace(" ", "").upper().rstrip("=") != canonical:
            return None
        decode_secret(canonical)
        return canonical
    except (InvalidSecret, ProtocolError):
        return None


class IdentifierError(ValueError):
    def __init__(self) -> None:
        super().__init__("Transfer identifiers unavailable")


def _fresh_id(seen: set[str]) -> str:
    for _ in range(16):
        value = None
        try:
            value = secrets.token_hex(16)
        except OSError:
            pass
        if value is None:
            break
        if value not in seen:
            seen.add(value)
            return value
    raise IdentifierError()


def _record(entry: TotpEntry) -> dict[str, object]:
    return {
        "item_id": "0" * 32,
        "kind": "totp",
        "issuer": entry.issuer,
        "account": entry.account_name,
        "secret": _source_secret(entry.secret),
        "algorithm": entry.algorithm,
        "digits": entry.digits,
        "period": entry.period,
    }


def entry_issue(entry: TotpEntry) -> ErrorCode | None:
    """Report outgoing eligibility without allocating IDs or changing the source."""
    try:
        parse_account(_record(entry))
    except ProtocolError as error:
        return error.code
    return None


def _records(entries: Sequence[TotpEntry]) -> list[dict[str, object]]:
    if not 1 <= len(entries) <= MAX_ACCOUNTS:
        reject(ErrorCode.LIMIT_EXCEEDED)
    records: list[dict[str, object]] = []
    bad: list[tuple[int, ErrorCode]] = []
    for position, entry in enumerate(entries):
        record = _record(entry)
        # Use the wire validator, without modifying any source entry or ID state.
        failure: ErrorCode | None = None
        try:
            parse_account(record)
        except ProtocolError as error:
            failure = error.code
        if failure is not None:
            bad.append((position, failure))
        records.append(record)
    if bad:
        codes = {code for _, code in bad}
        code = next(iter(codes)) if len(codes) == 1 else ErrorCode.INVALID_ACCOUNT
        raise SelectionError(code, tuple(position for position, _ in bad), tuple(bad))
    seen_secrets: dict[str, int] = {}
    seen_names: dict[tuple[object, object], int] = {}
    duplicates: set[int] = set()
    for position, record in enumerate(records):
        key = str(record["secret"])
        name = (record["issuer"], record["account"])
        if key in seen_secrets:
            duplicates.update((seen_secrets[key], position))
        seen_secrets[key] = position
        if name in seen_names:
            duplicates.update((seen_names[name], position))
        seen_names[name] = position
    if duplicates:
        raise SelectionError(ErrorCode.DUPLICATE_IN_BATCH, tuple(sorted(duplicates)))
    return records


def validate_entries(entries: Sequence[TotpEntry]) -> None:
    """Check a proposed batch without generating identifiers or serializing it."""
    _records(entries)


def build_offer(entries: Sequence[TotpEntry]) -> Offer:
    records = _records(entries)
    generated: set[str] = set()
    for record in records:
        record["item_id"] = _fresh_id(generated)
    return parse_offer(
        json_bytes(
            {
                "v": 1,
                "type": "OFFER",
                "transfer_id": _fresh_id(set()),
                "accounts": records,
            }
        )
    )
