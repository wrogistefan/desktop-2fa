"""Synthetic source-to-session workflow; no claim of native TLS/device coverage."""

import base64
from dataclasses import replace

import pytest

from desktop_2fa.transfer.protocol.codec import (
    ErrorCode,
    ProtocolError,
    json_bytes,
    parse_offer,
)
from desktop_2fa.transfer.protocol.messages import match_receipt, parse_application
from desktop_2fa.transfer.session import Action, Event, Outcome, Phase, Session
from desktop_2fa.ui_textual.transfer_source import Source, transfer_error
from desktop_2fa.vault.models import TotpEntry


def entries(count):
    return [
        TotpEntry(
            account_name=f"synthetic-{i}",
            issuer="Synthetic",
            secret=base64.b32encode(i.to_bytes(4, "big")).decode(),
            algorithm="SHA512",
            digits=8,
            period=60,
        )
        for i in range(count)
    ]


def dispatch(session, action, payload=b""):
    return session.dispatch(
        Event(action, session.generation, session.session_id, payload), now=1
    )


def connected(source):
    offer = source.freeze()
    session = Session("1" * 32, offer, now=0)
    dispatch(session, Action.AUTHENTICATED)
    effects = dispatch(
        session,
        Action.RECEIVE,
        json_bytes({"v": 1, "type": "HELLO", "session_id": session.session_id}),
    )
    # Exact exported bytes, not reconstructed JSON, reach the receiver.
    assert effects[-1].payload == offer.payload
    return session, parse_offer(effects[-1].payload)


@pytest.mark.parametrize("count", [1, 50])
def test_source_through_offer_review_and_confirmed_receipt(count):
    original = entries(count)
    before = [entry.model_dump() for entry in original]
    source = Source(original)
    for i in range(count):
        source.select(i, True)
    source.validate()
    session, offer = connected(source)
    assert [(a.algorithm, a.digits, a.period) for a in offer.accounts] == [
        ("SHA512", 8, 60)
    ] * count
    receipt = {
        "v": 1,
        "type": "REVIEW",
        "transfer_id": offer.transfer_id,
        "offer_sha256": offer.sha256,
        "added_item_ids": [a.item_id for a in offer.accounts],
        "skipped_item_ids": [],
    }
    dispatch(session, Action.RECEIVE, json_bytes(receipt))
    assert session.phase == Phase.REVIEW and session.outcome != Outcome.SAVED
    dispatch(session, Action.RECEIVE, json_bytes(receipt | {"type": "RESULT"}))
    assert session.outcome == Outcome.SAVED
    assert len(session.receipt.added) == count
    dispatch(session, Action.END)
    assert session._offer is None
    assert [entry.model_dump() for entry in original] == before


def test_empty_and_large_vault_require_explicit_bounded_selection():
    with pytest.raises(ProtocolError) as failure:
        Source().freeze()
    assert failure.value.code == ErrorCode.LIMIT_EXCEEDED
    source = Source(entries(51))
    for i in range(50):
        source.select(i, True)
    with pytest.raises(ProtocolError):
        source.select(50, True)
    assert len(source.freeze().accounts) == 50
    assert source.count == 51


@pytest.mark.parametrize(
    "payload,code",
    [
        (b'{"v":2,"type":"RESULT"}', ErrorCode.UNSUPPORTED_VERSION),
        (b'{"v":1,"type":"RESULT"}', ErrorCode.INVALID_MESSAGE),
        (b"\xff{broken", ErrorCode.INVALID_MESSAGE),
    ],
)
def test_invalid_receiver_data_fails_closed_with_safe_diagnostic(payload, code):
    source = Source(entries(1))
    source.select(0, True)
    session, _ = connected(source)
    dispatch(session, Action.RECEIVE, payload)
    assert session.phase == Phase.ENDED
    assert session.outcome == Outcome.UNKNOWN
    assert session.rejection_code == code
    assert session._offer is None


def test_receipt_uses_wire_bytes_instead_of_forged_dto_metadata():
    source = Source(entries(1))
    source.select(0, True)
    offer = source.freeze()
    forged = replace(offer, transfer_id="f" * 32, accounts=())
    message = parse_application(
        json_bytes(
            {
                "v": 1,
                "type": "RESULT",
                "transfer_id": forged.transfer_id,
                "offer_sha256": offer.sha256,
                "added_item_ids": [offer.accounts[0].item_id],
                "skipped_item_ids": [],
            }
        ),
        sender="watch",
    )
    with pytest.raises(ProtocolError):
        match_receipt(message, forged)


@pytest.mark.parametrize("code", list(ErrorCode))
def test_all_error_codes_have_actionable_fixed_text(code):
    assert len(transfer_error(code)) > 30


def test_peer_refusal_is_retained_without_claiming_rollback():
    source = Source(entries(1))
    source.select(0, True)
    session, offer = connected(source)
    dispatch(
        session,
        Action.RECEIVE,
        json_bytes(
            {
                "v": 1,
                "type": "ERROR",
                "code": "VAULT_LOCKED",
                "transfer_id": offer.transfer_id,
            }
        ),
    )
    assert session.rejection_code == ErrorCode.VAULT_LOCKED
    assert session.phase == Phase.ENDED
    assert session.outcome == Outcome.UNKNOWN
