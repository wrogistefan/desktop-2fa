"""Directional schemas only. Callers still enforce TLS, IDs, order and deadlines."""

import base64
import binascii
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Literal

from .codec import (
    ACCOUNT_ERRORS,
    MAX_ACCOUNTS,
    MAX_FRAME,
    MAX_PREFLIGHT,
    PROFILE,
    ErrorCode,
    Offer,
    decode_object,
    fields,
    identifier,
    json_bytes,
    parse_offer,
    reject,
    string,
)

Sender = Literal["watch", "desktop"]


@dataclass(frozen=True, repr=False)
class Message:
    """Owned parsed data. Returned dictionaries are copies; repr excludes inputs."""

    kind: str
    _values: dict[str, object] = field(repr=False)

    def data(self) -> dict[str, object]:
        return deepcopy(self._values)

    def __repr__(self) -> str:
        return "Message(redacted)"


def _sender(sender: Sender) -> None:
    if sender not in {"watch", "desktop"}:
        reject()


def parse_preflight(payload: bytes, *, sender: Sender) -> Message:
    _sender(sender)
    obj = decode_object(payload, limit=MAX_PREFLIGHT)
    kind = string(obj, "type")
    allowed = (
        {"START", "PAKE_A", "RESUME"}
        if sender == "watch"
        else {"CHALLENGE", "PAKE_B", "RESUME_OK"}
    )
    if kind not in allowed:
        reject()
    if kind == "START":
        fields(obj, "profile", "expected_sid", "wid")
        if obj["expected_sid"] is not None:
            identifier(obj["expected_sid"])
    else:
        fields(
            obj,
            *(
                ("sid", "wid", "message")
                if kind in {"PAKE_A", "PAKE_B"}
                else ("profile", "sid", "wid")
            ),
        )
        identifier(obj["sid"])
    identifier(obj["wid"])
    if kind in {"PAKE_A", "PAKE_B"}:
        encoded = string(obj, "message")
        decoded = None
        try:
            decoded = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            pass
        if (
            decoded is None
            or len(decoded) != 32
            or base64.b64encode(decoded).decode("ascii") != encoded
        ):
            reject()
    elif obj["profile"] != PROFILE:
        reject()
    return Message(kind, obj)


def _ids(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or len(value) > MAX_ACCOUNTS:
        reject()
    ids = tuple(identifier(item) for item in value)
    if len(set(ids)) != len(ids):
        reject()
    return ids


def parse_application(payload: bytes, *, sender: Sender) -> Message:
    """Only after full native TLS/profile authentication; this is not that gate."""
    _sender(sender)
    obj = decode_object(payload)
    kind = string(obj, "type")
    allowed = (
        {"HELLO", "UNKNOWN", "REVIEW", "RESULT", "CANCELLED"}
        if sender == "watch"
        else {"READY", "STATUS", "OFFER", "CANCEL"}
    )
    if kind not in allowed | {"PING", "PONG", "ERROR"}:
        reject()
    if kind in {"PING", "PONG"}:
        fields(obj)
    elif kind in {"HELLO", "READY"}:
        fields(
            obj,
            "session_id",
            *(("max_accounts", "max_frame") if kind == "READY" else ()),
        )
        identifier(obj["session_id"])
        if kind == "READY" and (
            type(obj["max_accounts"]) is not int
            or obj["max_accounts"] != MAX_ACCOUNTS
            or type(obj["max_frame"]) is not int
            or obj["max_frame"] != MAX_FRAME
        ):
            reject()
    elif kind == "OFFER":
        parse_offer(payload)
    elif kind in {"UNKNOWN", "CANCELLED"}:
        fields(obj, "transfer_id")
        identifier(obj["transfer_id"])
    elif kind in {"STATUS", "REVIEW", "RESULT"}:
        fields(
            obj,
            "transfer_id",
            "offer_sha256",
            *(("added_item_ids", "skipped_item_ids") if kind != "STATUS" else ()),
        )
        identifier(obj["transfer_id"])
        identifier(obj["offer_sha256"], digest=True)
        if kind != "STATUS":
            added, skipped = _ids(obj["added_item_ids"]), _ids(obj["skipped_item_ids"])
            if not 1 <= len(added) + len(skipped) <= MAX_ACCOUNTS or set(added) & set(
                skipped
            ):
                reject()
    elif kind == "CANCEL":
        fields(obj, "transfer_id", "reason")
        identifier(obj["transfer_id"])
        if obj["reason"] not in ("user", "locked"):
            reject()
    else:
        if not {"v", "type", "code"} <= obj.keys() or obj.keys() - {
            "v",
            "type",
            "code",
            "transfer_id",
            "item_ids",
        }:
            reject()
        code = string(obj, "code")
        if code not in {item.value for item in ErrorCode}:
            reject()
        if "transfer_id" in obj:
            identifier(obj["transfer_id"])
        if "item_ids" in obj:
            if code not in ACCOUNT_ERRORS:
                reject()
            _ids(obj["item_ids"])
    return Message(kind, obj)


def encode_message(
    value: Mapping[str, object], *, sender: Sender, preflight: bool = False
) -> bytes:
    payload = json_bytes(value, limit=MAX_PREFLIGHT if preflight else MAX_FRAME)
    if preflight:
        parse_preflight(payload, sender=sender)
    else:
        parse_application(payload, sender=sender)
    return payload


def match_receipt(message: Message, offer: Offer) -> None:
    """Validate an exact partition against this offer; REVIEW is still not saved."""
    # Public DTO constructors are not a trust boundary. Derive IDs and account
    # membership from the exact bytes whose digest the receiver acknowledges.
    offer = parse_offer(offer.payload)
    obj = message.data()
    # Revalidate owned data, including callers constructing Message themselves.
    checked = parse_application(json_bytes(obj), sender="watch")
    if checked.kind not in {"REVIEW", "RESULT"}:
        reject()
    if obj["transfer_id"] != offer.transfer_id or obj["offer_sha256"] != offer.sha256:
        reject()
    added, skipped = _ids(obj["added_item_ids"]), _ids(obj["skipped_item_ids"])
    expected = tuple(account.item_id for account in offer.accounts)
    if set(added) | set(skipped) != set(expected):
        reject()
