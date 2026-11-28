"""Build an immutable outgoing copy; never read/write a vault or its password."""

import base64
import secrets
from collections.abc import Sequence

from desktop_2fa.utils.base32 import InvalidSecret, decode_base32
from desktop_2fa.vault.models import TotpEntry

from .codec import (
    MAX_ACCOUNTS,
    ErrorCode,
    Offer,
    ProtocolError,
    decode_secret,
    json_bytes,
    parse_offer,
    reject,
)


class SelectionError(ProtocolError):
    """Positions in the supplied selection, not names or persistent account IDs."""

    def __init__(self, code: ErrorCode, positions: tuple[int, ...]) -> None:
        self.positions = positions
        super().__init__(code)


def _source_secret(secret: str) -> str | None:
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


def build_offer(entries: Sequence[TotpEntry]) -> Offer:
    if not 1 <= len(entries) <= MAX_ACCOUNTS:
        reject(ErrorCode.LIMIT_EXCEEDED)
    records: list[dict[str, object]] = []
    bad: list[int] = []
    for position, entry in enumerate(entries):
        secret = _source_secret(entry.secret)
        record: dict[str, object] = {
            "item_id": "0" * 32,
            "kind": "totp",
            "issuer": entry.issuer,
            "account": entry.account_name,
            "secret": secret,
            "algorithm": entry.algorithm,
            "digits": entry.digits,
            "period": entry.period,
        }
        # Use the wire validator, without modifying any source entry or ID state.
        valid = True
        try:
            parse_offer(
                json_bytes(
                    {
                        "v": 1,
                        "type": "OFFER",
                        "transfer_id": "0" * 32,
                        "accounts": [record],
                    }
                )
            )
        except ProtocolError:
            valid = False
        if not valid:
            bad.append(position)
        records.append(record)
    if bad:
        raise SelectionError(ErrorCode.INVALID_ACCOUNT, tuple(bad))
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
    for record in records:
        record["item_id"] = secrets.token_hex(16)
    return parse_offer(
        json_bytes(
            {
                "v": 1,
                "type": "OFFER",
                "transfer_id": secrets.token_hex(16),
                "accounts": records,
            }
        )
    )
