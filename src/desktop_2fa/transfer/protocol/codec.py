"""Bounded v0.3/v1 JSON and OFFER validation. This module authenticates nothing."""

import base64
import binascii
import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import NoReturn, cast

MAX_FRAME = 262144
MAX_PREFLIGHT = 2048
MAX_ACCOUNTS = 50
PROFILE = "D2FA-SPAKE2-BSSL1"
ID = re.compile(r"[0-9a-f]{32}")
DIGEST = re.compile(r"[0-9a-f]{64}")


class ErrorCode(str, Enum):
    INVALID_MESSAGE = "INVALID_MESSAGE"
    UNSUPPORTED_VERSION = "UNSUPPORTED_VERSION"
    INVALID_ACCOUNT = "INVALID_ACCOUNT"
    UNSUPPORTED_TOTP = "UNSUPPORTED_TOTP"
    LIMIT_EXCEEDED = "LIMIT_EXCEEDED"
    DUPLICATE_IN_BATCH = "DUPLICATE_IN_BATCH"
    NAME_CONFLICT = "NAME_CONFLICT"
    PARAMETER_CONFLICT = "PARAMETER_CONFLICT"
    TX_CONFLICT = "TX_CONFLICT"
    BUSY = "BUSY"
    VAULT_LOCKED = "VAULT_LOCKED"
    STORAGE_ERROR = "STORAGE_ERROR"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    TOO_LATE = "TOO_LATE"


ACCOUNT_ERRORS = frozenset(
    {
        ErrorCode.INVALID_ACCOUNT,
        ErrorCode.UNSUPPORTED_TOTP,
        ErrorCode.DUPLICATE_IN_BATCH,
        ErrorCode.NAME_CONFLICT,
        ErrorCode.PARAMETER_CONFLICT,
    }
)


class ProtocolError(ValueError):
    """Only a fixed code and validated item IDs; never retain parser exceptions."""

    def __init__(
        self,
        code: ErrorCode = ErrorCode.INVALID_MESSAGE,
        item_ids: tuple[str, ...] = (),
    ) -> None:
        self.code = code
        self.item_ids = item_ids
        super().__init__(code.value)


def reject(
    code: ErrorCode = ErrorCode.INVALID_MESSAGE, item_ids: tuple[str, ...] = ()
) -> NoReturn:
    raise ProtocolError(code, item_ids)


def _forbidden_number(value: str) -> NoReturn:
    raise ValueError("Invalid JSON number")


def _integer_token(value: str) -> int:
    # All v1 numeric fields fit Int32. Bound work independently of Python settings.
    if len(value.lstrip("-")) > 10:
        raise ValueError("Invalid JSON number")
    return int(value)


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _bounded_depth(text: str) -> bool:
    """Bound nesting before invoking the recursive JSON decoder; ignore strings."""
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            if depth > 8:
                return False
        elif char in "]}":
            depth -= 1
    return True


def _decode_json(payload: bytes) -> object:
    # Raise the public exception outside except: JSONDecodeError retains its doc.
    try:
        text = payload.decode("utf-8", errors="strict")
        if not _bounded_depth(text):
            return None
        return json.loads(
            text,
            object_pairs_hook=_unique_pairs,
            parse_int=_integer_token,
            parse_float=_forbidden_number,
            parse_constant=_forbidden_number,
        )
    except (ValueError, RecursionError):
        return None


def decode_object(payload: bytes, *, limit: int = MAX_FRAME) -> dict[str, object]:
    if not 1 <= limit <= MAX_FRAME:
        reject()
    if not 1 <= len(payload) <= limit:
        reject(ErrorCode.LIMIT_EXCEEDED)
    value = _decode_json(payload)
    if not isinstance(value, dict):
        reject()
    result = cast(dict[str, object], value)
    if type(result.get("v")) is not int:
        reject()
    if result["v"] != 1:
        reject(ErrorCode.UNSUPPORTED_VERSION)
    if not isinstance(result.get("type"), str):
        reject()
    return result


def string(
    value: Mapping[str, object], key: str, code: ErrorCode = ErrorCode.INVALID_MESSAGE
) -> str:
    result = value.get(key)
    if not isinstance(result, str):
        reject(code)
    return result


def identifier(value: object, *, digest: bool = False) -> str:
    if not isinstance(value, str) or not (DIGEST if digest else ID).fullmatch(value):
        reject()
    return value


def fields(value: Mapping[str, object], *names: str) -> None:
    if value.keys() != {"v", "type", *names}:
        reject()


def validate_name(value: str, *, account: bool) -> None:
    if len(value) > 256:
        reject(ErrorCode.INVALID_ACCOUNT)
    try:
        length = len(value.encode("utf-8", errors="strict"))
    except UnicodeError:
        length = -1
    if (
        not (1 if account else 0) <= length <= 256
        or (account and value.isspace())
        or any(
            ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u202d\u202e" for c in value
        )
    ):
        reject(ErrorCode.INVALID_ACCOUNT)


def decode_secret(secret: str) -> bytes:
    if not 2 <= len(secret) <= 205 or re.fullmatch(r"[A-Z2-7]+", secret) is None:
        reject(ErrorCode.INVALID_ACCOUNT)
    decoded = None
    try:
        decoded = base64.b32decode(secret + "=" * (-len(secret) % 8))
    except (ValueError, binascii.Error):
        pass
    if (
        decoded is None
        or not 1 <= len(decoded) <= 128
        or base64.b32encode(decoded).decode("ascii").rstrip("=") != secret
    ):
        reject(ErrorCode.INVALID_ACCOUNT)
    return decoded


@dataclass(frozen=True, slots=True, repr=False)
class Account:
    """One wire TOTP record; local constructors do not imply validation.

    item_id is a batch-local random identifier, never a persistent vault ID.
    to_wire preserves parameters and names; parse_account validates the result.
    """

    item_id: str
    issuer: str
    account: str
    secret: str
    algorithm: str
    digits: int
    period: int

    def __repr__(self) -> str:
        return "Account(redacted)"

    def to_wire(self) -> dict[str, object]:
        return {
            "item_id": self.item_id,
            "kind": "totp",
            "issuer": self.issuer,
            "account": self.account,
            "secret": self.secret,
            "algorithm": self.algorithm,
            "digits": self.digits,
            "period": self.period,
        }


def parse_account(value: object) -> Account:
    if not isinstance(value, dict):
        reject(ErrorCode.INVALID_ACCOUNT)
    obj = cast(dict[str, object], value)
    item = obj.get("item_id")
    if not isinstance(item, str) or not ID.fullmatch(item):
        reject(ErrorCode.INVALID_ACCOUNT)
    if obj.keys() != {
        "item_id",
        "kind",
        "issuer",
        "account",
        "secret",
        "algorithm",
        "digits",
        "period",
    }:
        reject(ErrorCode.INVALID_ACCOUNT, (item,))
    failure: ErrorCode | None = None
    result: Account | None = None
    try:
        kind = string(obj, "kind", ErrorCode.INVALID_ACCOUNT)
        if kind != "totp":
            reject(ErrorCode.UNSUPPORTED_TOTP)
        issuer = string(obj, "issuer", ErrorCode.INVALID_ACCOUNT)
        name = string(obj, "account", ErrorCode.INVALID_ACCOUNT)
        validate_name(issuer, account=False)
        validate_name(name, account=True)
        secret = string(obj, "secret", ErrorCode.INVALID_ACCOUNT)
        decode_secret(secret)
        algorithm = string(obj, "algorithm", ErrorCode.INVALID_ACCOUNT)
        digits, period = obj["digits"], obj["period"]
        if type(digits) is not int or type(period) is not int:
            reject(ErrorCode.INVALID_ACCOUNT)
        if (
            algorithm not in {"SHA1", "SHA256", "SHA512"}
            or digits not in {6, 8}
            or not 1 <= period <= 86400
        ):
            reject(ErrorCode.UNSUPPORTED_TOTP)
        result = Account(item, issuer, name, secret, algorithm, digits, period)
    except ProtocolError as error:
        failure = error.code
    if failure is not None:
        reject(failure, (item,))
    assert result is not None
    return result


@dataclass(frozen=True, slots=True, repr=False)
class Offer:
    """Immutable owned bytes. Construct via parse_offer or the source builder."""

    transfer_id: str
    accounts: tuple[Account, ...]
    payload: bytes = field(repr=False)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.payload).hexdigest()

    def __repr__(self) -> str:
        return "Offer(redacted)"


def parse_offer(payload: bytes) -> Offer:
    if not 1 <= len(payload) <= MAX_FRAME:
        reject(ErrorCode.LIMIT_EXCEEDED)
    # Snapshot before parsing as well as hashing, including mutable byte buffers.
    payload = bytes(payload)
    obj = decode_object(payload)
    fields(obj, "transfer_id", "accounts")
    if obj["type"] != "OFFER":
        reject()
    transfer = identifier(obj["transfer_id"])
    values = obj["accounts"]
    if not isinstance(values, list):
        reject()
    if not 1 <= len(values) <= MAX_ACCOUNTS:
        reject(ErrorCode.LIMIT_EXCEEDED)
    accounts = tuple(parse_account(value) for value in values)
    seen: set[str] = set()
    repeated: list[str] = []
    for entry in accounts:
        if entry.item_id in seen and entry.item_id not in repeated:
            repeated.append(entry.item_id)
        seen.add(entry.item_id)
    if repeated:
        reject(ErrorCode.DUPLICATE_IN_BATCH, tuple(repeated))
    return Offer(transfer, accounts, bytes(payload))


def _encoded_size(value: object, budget: int, depth: int = 0) -> int:
    """Check exact outgoing UTF-8 JSON size before allocating escaped strings."""
    if budget < 0:
        reject(ErrorCode.LIMIT_EXCEEDED)
    size = 0
    if isinstance(value, str):
        if len(value) > budget:
            reject(ErrorCode.LIMIT_EXCEEDED)
        size = 2
        for char in value:
            point = ord(char)
            if char in '"\\\b\f\n\r\t':
                size += 2
            elif point < 32:
                size += 6
            elif point < 128:
                size += 1
            elif point < 2048:
                size += 2
            elif 0xD800 <= point <= 0xDFFF:
                reject()
            else:
                size += 3 if point <= 0xFFFF else 4
            if size > budget:
                reject(ErrorCode.LIMIT_EXCEEDED)
    elif value is None:
        size = 4
    elif type(value) is bool:
        size = 4 if value else 5
    elif type(value) is int:
        if value.bit_length() > 32:
            reject()
        size = len(str(value))
    elif isinstance(value, (Mapping, list, tuple)):
        if depth >= 8:
            reject()
        size = 2
        if isinstance(value, Mapping):
            for index, (key, child) in enumerate(value.items()):
                if not isinstance(key, str):
                    reject()
                size += (1 if index else 0) + _encoded_size(
                    key, budget - size, depth + 1
                )
                size += 1 + _encoded_size(child, budget - size - 1, depth + 1)
        else:
            for index, child in enumerate(value):
                size += (1 if index else 0) + _encoded_size(
                    child, budget - size - (1 if index else 0), depth + 1
                )
    else:
        reject()
    if size > budget:
        reject(ErrorCode.LIMIT_EXCEEDED)
    return size


def json_bytes(value: Mapping[str, object], *, limit: int = MAX_FRAME) -> bytes:
    if type(limit) is not int or not 1 <= limit <= MAX_FRAME:
        reject()
    # Root caller mappings are application-owned. Bound traversal and scalar
    # expansion before json.dumps/UTF-8 allocation, including escaped controls.
    _encoded_size(value, limit)
    result: bytes | None = None
    try:
        result = json.dumps(
            dict(value), ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode("utf-8", errors="strict")
    except (ValueError, TypeError, RecursionError):
        pass
    if result is None:
        reject()
    return result
