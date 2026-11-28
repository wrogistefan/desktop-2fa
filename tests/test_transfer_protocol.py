"""Synthetic v0.3/v1 shared vectors and hostile-input/ownership regressions."""

import ast
import base64
import hashlib
import json
from copy import deepcopy
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from desktop_2fa.transfer.protocol.codec import (
    MAX_FRAME,
    PROFILE,
    ErrorCode,
    ProtocolError,
    decode_object,
    json_bytes,
    parse_offer,
)
from desktop_2fa.transfer.protocol.framing import FrameError, frame, read_frame
from desktop_2fa.transfer.protocol.messages import (
    Message,
    encode_message,
    match_receipt,
    parse_application,
    parse_preflight,
)
from desktop_2fa.transfer.protocol.source import (
    IdentifierError,
    SelectionError,
    build_offer,
)
from desktop_2fa.vault.models import TotpEntry

FIXTURE = Path(__file__).parent / "fixtures/transfer/offer-vectors.json"
VECTORS = json.loads(FIXTURE.read_bytes())["vectors"]
SID, WID, TX, ITEM = "1" * 32, "2" * 32, "3" * 32, "4" * 32


def record(**changes):
    return {
        "item_id": ITEM,
        "kind": "totp",
        "issuer": "Synthetic issuer",
        "account": "synthetic@example.test",
        "secret": "AA",
        "algorithm": "SHA1",
        "digits": 6,
        "period": 30,
    } | changes


def offer_bytes(accounts=None, **changes):
    return json_bytes(
        {
            "v": 1,
            "type": "OFFER",
            "transfer_id": TX,
            "accounts": accounts if accounts is not None else [record()],
        }
        | changes
    )


def source(**changes):
    return TotpEntry(
        **(
            {
                "issuer": "Synthetic",
                "account_name": "synthetic@example.test",
                "secret": "AA",
            }
            | changes
        )
    )


def test_pinned_contract_and_fixture_hashes():
    assert (
        hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
        == "277557e4b17ebcadadd5ffd4bc5615120feaa1db4bebf8c9c5fc12c3e66b7286"
    )
    contract = Path(__file__).parents[1] / "docs/transfer/desktop-2fa-transfer-v0.3.md"
    assert (
        hashlib.sha256(contract.read_bytes()).hexdigest()
        == "7283fdffeb6471dcb55bfbc892a2a1cecf69415b9f434f5bcd384ea3c14ebced"
    )


@pytest.mark.parametrize("vector", VECTORS, ids=lambda v: v["name"])
def test_watch_shared_vectors(vector):
    payload = vector["frame_utf8"].encode("utf-8")
    assert hashlib.sha256(payload).hexdigest() == vector["sha256"]
    if "error" in vector:
        with pytest.raises(ProtocolError) as failure:
            parse_offer(payload)
        assert failure.value.code == vector["error"]
        assert failure.value.__context__ is None
    else:
        offer = parse_offer(payload)
        assert offer.payload == payload
        assert offer.sha256 == vector["sha256"]
        assert [account.to_wire() for account in offer.accounts] == vector["accounts"]


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"\xef\xbb\xbf{}",
        b"\xff",
        b"[]",
        b"{}{}",
        b'{"v":true,"type":"PING"}',
        b'{"v":"1","type":"PING"}',
        b'{"v":1e0,"type":"PING"}',
        b'{"v":NaN,"type":"PING"}',
        b'{"v":Infinity,"type":"PING"}',
        b'{"v":1,"type":"PING","x":{"a":1,"\\u0061":2}}',
        b'{"v":' + b"9" * 10000 + b',"type":"PING"}',
        b'{"v":1,"type":"PING","x":' + b"[" * 10000 + b"]" * 10000 + b"}",
    ],
)
def test_bad_json_has_no_input_or_parser_context(payload):
    with pytest.raises(ProtocolError) as failure:
        decode_object(payload)
    assert failure.value.__context__ is None
    assert str(failure.value) in {"INVALID_MESSAGE", "LIMIT_EXCEEDED"}


def test_depth_is_bounded_before_decode_and_strings_do_not_count():
    for arrays, valid in [(7, True), (8, False)]:
        payload = (
            b'{"v":1,"type":"PING","x":' + b"[" * arrays + b"0" + b"]" * arrays + b"}"
        )
        if valid:
            decode_object(payload)
        else:
            with pytest.raises(ProtocolError):
                decode_object(payload)
    decode_object(json_bytes({"v": 1, "type": "PING", "x": '[{"\\"' * 50}))


@pytest.mark.parametrize(
    "changes,code",
    [
        ({"digits": True}, "INVALID_ACCOUNT"),
        ({"digits": 7}, "UNSUPPORTED_TOTP"),
        ({"period": 86401}, "UNSUPPORTED_TOTP"),
        ({"period": 0}, "UNSUPPORTED_TOTP"),
        ({"period": "30"}, "INVALID_ACCOUNT"),
        ({"algorithm": "SHA0"}, "UNSUPPORTED_TOTP"),
        ({"account": "\u00a0"}, "INVALID_ACCOUNT"),
        ({"account": ""}, "INVALID_ACCOUNT"),
        ({"issuer": "\u0085"}, "INVALID_ACCOUNT"),
        ({"account": "x\u202e"}, "INVALID_ACCOUNT"),
        ({"account": "ż" * 129}, "INVALID_ACCOUNT"),
        ({"secret": "AB"}, "INVALID_ACCOUNT"),
        ({"secret": "AA======"}, "INVALID_ACCOUNT"),
        ({"item_id": "A" * 32}, "INVALID_ACCOUNT"),
    ],
)
def test_account_rejection(changes, code):
    with pytest.raises(ProtocolError) as failure:
        parse_offer(offer_bytes([record(**changes)]))
    assert failure.value.code == code
    assert failure.value.__context__ is None


@pytest.mark.parametrize("algorithm", ["SHA1", "SHA256", "SHA512"])
@pytest.mark.parametrize("digits", [6, 8])
@pytest.mark.parametrize("period", [1, 45, 86400])
def test_totp_parameters_and_unicode_preserved(algorithm, digits, period):
    expected = record(
        algorithm=algorithm, digits=digits, period=period, issuer="", account=" ż😀 "
    )
    assert parse_offer(offer_bytes([expected])).accounts[0].to_wire() == expected


@pytest.mark.parametrize("length,valid", [(1, True), (128, True), (129, False)])
def test_decoded_secret_limits(length, valid):
    payload = offer_bytes(
        [record(secret=base64.b32encode(bytes(length)).decode().rstrip("="))]
    )
    if valid:
        parse_offer(payload)
    else:
        with pytest.raises(ProtocolError):
            parse_offer(payload)


@pytest.mark.parametrize(
    "count,valid", [(0, False), (1, True), (50, True), (51, False)]
)
def test_batch_limits(count, valid):
    payload = offer_bytes([record(item_id=f"{i:032x}") for i in range(count)])
    if valid:
        assert len(parse_offer(payload).accounts) == count
    else:
        with pytest.raises(ProtocolError, match="LIMIT_EXCEEDED"):
            parse_offer(payload)


def test_exact_byte_digest_ownership_and_redaction():
    payload = offer_bytes()
    offer = parse_offer(payload)
    spaced = parse_offer(b" " + payload)
    assert spaced.sha256 != offer.sha256
    assert offer.payload is payload  # bytes already immutable; no mutable alias.
    with pytest.raises(FrozenInstanceError):
        offer.accounts[0].secret = "AE"
    assert repr(offer) == "Offer(redacted)"
    assert repr(offer.accounts[0]) == "Account(redacted)"


def test_mutable_input_cannot_change_offer_after_validation():
    original = offer_bytes()
    buffer = bytearray(original)
    offer = parse_offer(buffer)
    buffer[:] = b"x" * len(buffer)
    assert offer.payload == original
    assert offer.sha256 == hashlib.sha256(original).hexdigest()


@pytest.mark.parametrize("size,valid", [(MAX_FRAME, True), (MAX_FRAME + 1, False)])
def test_json_frame_byte_bound(size, valid):
    small = offer_bytes()
    payload = small + b" " * (size - len(small))
    if valid:
        assert parse_offer(payload).payload == payload
    else:
        with pytest.raises(ProtocolError, match="LIMIT_EXCEEDED"):
            parse_offer(payload)


def test_source_snapshot_canonicalization_without_rewriting():
    original = source(secret="a a======", algorithm="SHA512", digits=8, period=45)
    before = original.model_dump()
    offer = build_offer([original])
    assert original.model_dump() == before
    assert offer.accounts[0].secret == "AA"
    original.account_name = "changed source"
    assert offer.accounts[0].account == before["account_name"]
    assert (
        offer.accounts[0].algorithm,
        offer.accounts[0].digits,
        offer.accounts[0].period,
    ) == ("SHA512", 8, 45)


@pytest.mark.parametrize(
    "changes",
    [
        {"secret": ""},
        {"secret": "AB"},
        {"issuer": None},
        {"account_name": None},
        {"account_name": ""},
        {"digits": 7},
        {"period": 86401},
        {"account_name": "\ud800"},
    ],
)
def test_source_ineligible_positions_and_legacy_data_unchanged(changes):
    entries = [source(), source(**changes)]
    before = [entry.model_dump() for entry in entries]
    with pytest.raises(SelectionError) as failure:
        build_offer(entries)
    assert failure.value.positions == (1,)
    assert failure.value.__context__ is None
    assert [entry.model_dump() for entry in entries] == before


@pytest.mark.parametrize(
    "other",
    [
        {
            "account_name": "other-synthetic"
        },  # Same decoded key, regardless of parameters.
        {"secret": "AE"},  # Same exact name with a different key.
    ],
)
def test_source_duplicate_batch_rejected_without_changes(other):
    entries = [source(), source(**other)]
    before = deepcopy(entries)
    with pytest.raises(SelectionError, match="DUPLICATE_IN_BATCH") as failure:
        build_offer(entries)
    assert failure.value.positions == (0, 1)
    assert entries == before


@pytest.mark.parametrize(
    "kind,sender,body",
    [
        ("START", "watch", {"profile": PROFILE, "expected_sid": None, "wid": WID}),
        ("START", "watch", {"profile": PROFILE, "expected_sid": SID, "wid": WID}),
        ("CHALLENGE", "desktop", {"profile": PROFILE, "sid": SID, "wid": WID}),
        ("RESUME", "watch", {"profile": PROFILE, "sid": SID, "wid": WID}),
        ("RESUME_OK", "desktop", {"profile": PROFILE, "sid": SID, "wid": WID}),
        (
            "PAKE_A",
            "watch",
            {"sid": SID, "wid": WID, "message": base64.b64encode(bytes(32)).decode()},
        ),
        (
            "PAKE_B",
            "desktop",
            {"sid": SID, "wid": WID, "message": base64.b64encode(bytes(32)).decode()},
        ),
    ],
)
def test_preflight_direction_exact_fields_and_limits(kind, sender, body):
    value = {"v": 1, "type": kind} | body
    payload = encode_message(value, sender=sender, preflight=True)
    assert parse_preflight(payload, sender=sender).data() == value
    for bad in [value | {"extra": 1}, {k: v for k, v in value.items() if k != "wid"}]:
        with pytest.raises(ProtocolError):
            parse_preflight(json_bytes(bad), sender=sender)
    with pytest.raises(ProtocolError):
        parse_preflight(payload, sender="desktop" if sender == "watch" else "watch")
    assert parse_preflight(payload + b" " * (2048 - len(payload)), sender=sender)
    with pytest.raises(ProtocolError, match="LIMIT_EXCEEDED"):
        parse_preflight(payload + b" " * (2049 - len(payload)), sender=sender)


@pytest.mark.parametrize(
    "encoded",
    [
        base64.b64encode(bytes(31)).decode(),
        base64.b64encode(bytes(33)).decode(),
        base64.b64encode(bytes(32)).decode().rstrip("="),
        "A" * 42 + "B=",
        "!" * 44,
    ],
)
def test_pake_base64_length_and_canonical_bits(encoded):
    with pytest.raises(ProtocolError):
        parse_preflight(
            json_bytes(
                {"v": 1, "type": "PAKE_A", "sid": SID, "wid": WID, "message": encoded}
            ),
            sender="watch",
        )


@pytest.mark.parametrize(
    "kind,sender,body",
    [
        ("HELLO", "watch", {"session_id": SID}),
        (
            "READY",
            "desktop",
            {"session_id": SID, "max_accounts": 50, "max_frame": MAX_FRAME},
        ),
        ("STATUS", "desktop", {"transfer_id": TX, "offer_sha256": "a" * 64}),
        ("UNKNOWN", "watch", {"transfer_id": TX}),
        ("CANCELLED", "watch", {"transfer_id": TX}),
        ("CANCEL", "desktop", {"transfer_id": TX, "reason": "locked"}),
        ("PING", "watch", {}),
        ("PONG", "desktop", {}),
        ("ERROR", "watch", {"code": "NAME_CONFLICT", "item_ids": [ITEM]}),
        ("ERROR", "desktop", {"code": "TOO_LATE", "transfer_id": TX}),
    ],
)
def test_application_schemas_and_owned_data(kind, sender, body):
    value = {"v": 1, "type": kind} | body
    message = parse_application(encode_message(value, sender=sender), sender=sender)
    assert message.data() == value
    assert repr(message) == "Message(redacted)"
    copy = message.data()
    copy["v"] = 99
    assert message.data()["v"] == 1
    with pytest.raises(ProtocolError):
        encode_message(value | {"extra": 1}, sender=sender)


@pytest.mark.parametrize(
    "value,sender",
    [
        ({"type": "COMMIT", "transfer_id": TX}, "desktop"),
        ({"type": "HELLO", "session_id": SID}, "desktop"),
        (
            {
                "type": "READY",
                "session_id": SID,
                "max_accounts": True,
                "max_frame": MAX_FRAME,
            },
            "desktop",
        ),
        ({"type": "ERROR", "code": "TOO_LATE", "item_ids": [ITEM]}, "watch"),
        ({"type": "ERROR", "code": "synthetic secret must not leak"}, "watch"),
        ({"type": "CANCEL", "transfer_id": TX, "reason": []}, "desktop"),
    ],
)
def test_application_rejects_unknown_wrong_direction_and_wrong_types(value, sender):
    with pytest.raises(ProtocolError) as failure:
        encode_message({"v": 1} | value, sender=sender)
    assert failure.value.__context__ is None
    assert str(failure.value) == "INVALID_MESSAGE"


@pytest.mark.parametrize("kind", ["REVIEW", "RESULT"])
def test_receipt_exact_batch_partition_and_order(kind):
    offer = parse_offer(offer_bytes([record(item_id=f"{i:032x}") for i in range(3)]))
    ids = [account.item_id for account in offer.accounts]
    value = {
        "v": 1,
        "type": kind,
        "transfer_id": TX,
        "offer_sha256": offer.sha256,
        "added_item_ids": ids[:2],
        "skipped_item_ids": ids[2:],
    }
    match_receipt(parse_application(json_bytes(value), sender="watch"), offer)
    for changes in [
        {"transfer_id": SID},
        {"offer_sha256": "0" * 64},
        {"added_item_ids": ids[:1]},
        {"added_item_ids": ids[:1] * 2},
        {"skipped_item_ids": [ids[0]]},
        {"skipped_item_ids": ["f" * 32]},
    ]:
        with pytest.raises(ProtocolError):
            match_receipt(
                parse_application(json_bytes(value | changes), sender="watch"), offer
            )
    match_receipt(
        parse_application(
            json_bytes(value | {"added_item_ids": [], "skipped_item_ids": ids}),
            sender="watch",
        ),
        offer,
    )
    match_receipt(
        parse_application(
            json_bytes(value | {"added_item_ids": list(reversed(ids[:2]))}),
            sender="watch",
        ),
        offer,
    )


def test_message_repr_cannot_leak_direct_constructor_values():
    assert (
        repr(
            Message("synthetic-sensitive-kind", {"secret": "synthetic-sensitive-value"})
        )
        == "Message(redacted)"
    )


@pytest.mark.parametrize(
    "kind,sender",
    [
        ("START", "watch"),
        ("CHALLENGE", "desktop"),
        ("RESUME", "watch"),
        ("RESUME_OK", "desktop"),
    ],
)
def test_every_profile_bearing_preflight_rejects_unsupported_profile(kind, sender):
    value = {"v": 1, "type": kind, "wid": WID, "profile": "unsupported-synthetic"}
    value.update({"expected_sid": None} if kind == "START" else {"sid": SID})
    with pytest.raises(ProtocolError, match="INVALID_MESSAGE"):
        parse_preflight(json.dumps(value).encode(), sender=sender)


def test_literal_bidi_contract_preserves_non_override_formatting():
    # The approved shared rule bans Cc and U+202D/U+202E. T06 must expose other
    # directional marks in a safe local display, without changing wire names.
    name = "synthetic\u202a\u202c\u2066\u2069"
    assert parse_offer(offer_bytes([record(account=name)])).accounts[0].account == name


@pytest.mark.parametrize(
    "value,limit",
    [
        ({"x": "x" * (MAX_FRAME + 1)}, MAX_FRAME),
        ({"x": "\x00" * (MAX_FRAME // 6)}, MAX_FRAME),
        ({"x": [0] * MAX_FRAME}, MAX_FRAME),
        ({"x": "😀" * 512}, 2048),
    ],
)
def test_outbound_size_checked_before_json_dump(monkeypatch, value, limit):
    def forbidden(*args, **kwargs):
        raise AssertionError("JSON materialization must not start")

    monkeypatch.setattr("desktop_2fa.transfer.protocol.codec.json.dumps", forbidden)
    with pytest.raises(ProtocolError, match="LIMIT_EXCEEDED"):
        json_bytes(value, limit=limit)


@pytest.mark.parametrize(
    "value", ['ż😀"\\\t\b\n\f\r\0', [1, True, None, "x"], {"x": []}]
)
def test_outbound_byte_budget_matches_exact_serialization(value):
    obj = {"x": value}
    expected = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    assert json_bytes(obj, limit=len(expected)) == expected
    with pytest.raises(ProtocolError, match="LIMIT_EXCEEDED"):
        json_bytes(obj, limit=len(expected) - 1)


def test_oversized_source_names_rejected_before_encoding(monkeypatch):
    entry = source(account_name="x" * (MAX_FRAME + 1))

    def forbidden(*args, **kwargs):
        raise AssertionError("JSON materialization must not start")

    monkeypatch.setattr("desktop_2fa.transfer.protocol.codec.json.dumps", forbidden)
    with pytest.raises(SelectionError) as failure:
        build_offer([entry])
    assert failure.value.positions == (0,)
    assert len(entry.account_name) == MAX_FRAME + 1


def test_source_preserves_each_ineligibility_category():
    entries = [source(digits=7), source(account_name=None), source(period=86401)]
    with pytest.raises(SelectionError) as failure:
        build_offer(entries)
    assert failure.value.issues == (
        (0, ErrorCode.UNSUPPORTED_TOTP),
        (1, ErrorCode.INVALID_ACCOUNT),
        (2, ErrorCode.UNSUPPORTED_TOTP),
    )
    with pytest.raises(SelectionError) as failure:
        build_offer([source(digits=7)])
    assert failure.value.code == ErrorCode.UNSUPPORTED_TOTP


def test_item_id_collision_retries_with_bounded_failure(monkeypatch):
    values = iter([ITEM, ITEM, WID, TX])
    monkeypatch.setattr(
        "desktop_2fa.transfer.protocol.source.secrets.token_hex",
        lambda count: next(values),
    )
    entries = [source(), source(secret="AE", account_name="other-synthetic")]
    offer = build_offer(entries)
    assert [account.item_id for account in offer.accounts] == [ITEM, WID]
    assert offer.transfer_id == TX
    calls = []

    def constant(count):
        calls.append(count)
        return ITEM

    monkeypatch.setattr(
        "desktop_2fa.transfer.protocol.source.secrets.token_hex", constant
    )
    with pytest.raises(IdentifierError, match="Transfer identifiers unavailable"):
        build_offer(entries)
    assert len(calls) == 17


def test_fragmentation_coalescing_and_tls_handoff_without_read_ahead():
    wire = bytearray(frame(b"synthetic") + frame(b"second") + b"TLS-next")

    def read(count, remaining):
        assert remaining == 5
        part = bytes(wire[: min(count, 2)])
        del wire[: len(part)]
        return part

    assert read_frame(read, deadline=5, now=lambda: 0) == b"synthetic"
    assert read_frame(read, deadline=5, now=lambda: 0) == b"second"
    assert wire == b"TLS-next"


@pytest.mark.parametrize("count", [0, MAX_FRAME + 1, 2**31, 2**32 - 1])
def test_frame_length_rejected_before_payload_read(count):
    calls = []

    def read(size, remaining):
        calls.append(size)
        assert len(calls) == 1
        return count.to_bytes(4, "big")

    with pytest.raises(FrameError):
        read_frame(read, deadline=1, now=lambda: 0)
    assert calls == [4]


def test_absolute_frame_deadline_does_not_renew_with_slow_bytes():
    current = [0]
    wire = bytearray(frame(b"synthetic"))

    def read(count, remaining):
        current[0] += 0.25
        part = bytes(wire[:1])
        del wire[:1]
        return part

    with pytest.raises(FrameError):
        read_frame(read, deadline=1, now=lambda: current[0])
    assert current[0] == 1


@pytest.mark.parametrize("mode", ["eof", "overread", "throw", "late"])
def test_frame_errors_are_static_without_provider_context(mode):
    current = [0]

    def read(count, remaining):
        if mode == "throw":
            raise OSError("synthetic private path")
        if mode == "late":
            current[0] = 2
            return bytes(count)
        return b"" if mode == "eof" else bytes(count + 1)

    with pytest.raises(FrameError) as failure:
        read_frame(read, deadline=1, now=lambda: current[0])
    assert failure.value.__context__ is None
    assert str(failure.value) == "Transfer frame failed"


@pytest.mark.parametrize(
    "size,limit,valid",
    [
        (1, MAX_FRAME, True),
        (MAX_FRAME, MAX_FRAME, True),
        (0, MAX_FRAME, False),
        (2048, 2048, True),
        (2049, 2048, False),
    ],
)
def test_frame_writer_boundaries(size, limit, valid):
    if valid:
        payload = b"x" * size
        assert frame(payload, limit=limit) == size.to_bytes(4, "big") + payload
    else:
        with pytest.raises(FrameError):
            frame(b"x" * size, limit=limit)


def test_layer_does_not_import_ui_or_cli():
    root = Path(__file__).parents[1] / "src/desktop_2fa/transfer"
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        modules = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.append(node.module)
        assert not any(
            module.startswith(("textual", "desktop_2fa.cli", "desktop_2fa.ui_textual"))
            for module in modules
        )
