"""Synthetic, controlled-monotonic-time session transitions and outcome faults."""

import pytest

from desktop_2fa.transfer.protocol.codec import ErrorCode, json_bytes, parse_offer
from desktop_2fa.transfer.protocol.messages import parse_application
from desktop_2fa.transfer.session import (
    Action,
    EffectKind,
    Event,
    Outcome,
    Phase,
    Session,
    SessionError,
)

SID, TX = "1" * 32, "3" * 32
ITEMS = ["4" * 32, "5" * 32]


@pytest.fixture
def offer():
    return parse_offer(
        b" \n"
        + json_bytes(
            {
                "v": 1,
                "type": "OFFER",
                "transfer_id": TX,
                "accounts": [
                    {
                        "item_id": item,
                        "kind": "totp",
                        "issuer": "Synthetic",
                        "account": "synthetic" + str(index),
                        "secret": secret,
                        "algorithm": "SHA1",
                        "digits": 6,
                        "period": 30,
                    }
                    for index, (item, secret) in enumerate(zip(ITEMS, ["AA", "AQ"]))
                ],
            }
        )
        + b"\n"
    )


@pytest.fixture
def session(offer):
    return Session(SID, offer, now=0)


def event(session, action, now=0, payload=b"", generation=None):
    return session.dispatch(
        Event(
            action,
            session.generation if generation is None else generation,
            session.session_id,
            payload,
        ),
        now=now,
    )


def receive(session, kind, now=0, **fields):
    return event(
        session,
        Action.RECEIVE,
        now,
        json_bytes(
            {
                "v": 1,
                "type": kind,
                **fields,
            }
        ),
    )


def connect(session, now=0):
    assert event(session, Action.AUTHENTICATED, now) == ()
    return receive(session, "HELLO", now, session_id=SID)


def receipt(session, offer, kind="REVIEW", now=1, **changes):
    return receive(
        session,
        kind,
        now,
        **(
            {
                "transfer_id": TX,
                "offer_sha256": offer.sha256,
                "added_item_ids": ITEMS,
                "skipped_item_ids": [],
            }
            | changes
        ),
    )


def test_io_deadline_is_separate_from_heartbeat_and_original_termination(
    session, offer
):
    assert session.termination_deadline == 900
    assert session.receive_deadline is None
    connect(session)
    assert session.receive_deadline == 15
    receipt(session, offer, now=1)
    assert session.next_deadline == 11
    assert session.receive_deadline == 31
    assert session.termination_deadline == 301
    event(session, Action.LOST, now=2)
    assert session.receive_deadline is None
    assert session.termination_deadline == 301
    event(session, Action.END, now=3)
    assert session.receive_deadline is None


def reconnect(session, now=2):
    event(session, Action.LOST, now)
    event(session, Action.RESUME, now)
    return connect(session, now)


def sent(effects):
    return [
        parse_application(effect.payload, sender="desktop").kind
        for effect in effects
        if effect.kind == EffectKind.SEND
    ]


def test_hello_ready_offer_are_ordered_and_exact(session, offer):
    assert session.outcome == Outcome.NOT_SAVED
    assert session.next_deadline == 900
    effects = connect(session)
    assert sent(effects) == ["READY", "OFFER"]
    assert effects[1].payload == offer.payload
    ready = parse_application(effects[0].payload, sender="desktop").data()
    assert ready == {
        "v": 1,
        "type": "READY",
        "session_id": SID,
        "max_accounts": 50,
        "max_frame": 262144,
    }
    assert session.outcome == Outcome.UNKNOWN  # Before SEND is consumed.
    assert session.phase == Phase.REPLY
    assert session.next_deadline == 15


@pytest.mark.parametrize(
    "action", [Action.RECEIVE, Action.END, Action.LOCK, Action.CANCEL]
)
def test_before_submission_terminal_outcome_is_not_saved(session, action):
    effects = event(session, action, payload=b"SYNTHETIC_PRIVATE_VALUE")
    assert session.phase == Phase.ENDED
    assert session.outcome == Outcome.NOT_SAVED
    assert effects[0].kind == EffectKind.END
    assert session._offer is None


@pytest.mark.parametrize(
    "kind,fields",
    [
        ("HELLO", {"session_id": "9" * 32}),
        ("PING", {}),
        ("UNKNOWN", {"transfer_id": TX}),
    ],
)
def test_first_authenticated_frame_must_be_matching_hello(session, kind, fields):
    event(session, Action.AUTHENTICATED)
    assert receive(session, kind, **fields)[0].kind == EffectKind.END
    assert session.outcome == Outcome.NOT_SAVED


def test_review_does_not_confirm_storage(session, offer):
    connect(session)
    receipt(session, offer)
    assert session.phase == Phase.REVIEW
    assert session.outcome == Outcome.UNKNOWN
    assert session.review.added == tuple(ITEMS)
    assert session.receipt is None
    receipt(session, offer, "RESULT", 2)
    assert session.phase == Phase.CONFIRMED
    assert session.outcome == Outcome.SAVED
    assert session.receipt.added == tuple(ITEMS)
    assert session.review is None


@pytest.mark.parametrize(
    "changes",
    [
        {"transfer_id": "9" * 32},
        {"offer_sha256": "f" * 64},
        {"added_item_ids": ITEMS[:1]},
        {"added_item_ids": ITEMS + ["9" * 32]},
        {"added_item_ids": [ITEMS[0], ITEMS[0]]},
        {"skipped_item_ids": ITEMS},
    ],
)
@pytest.mark.parametrize("kind", ["REVIEW", "RESULT"])
def test_bad_receipt_never_confirms_success(session, offer, changes, kind):
    connect(session)
    assert receipt(session, offer, kind, **changes)[0].kind == EffectKind.END
    assert session.outcome == Outcome.UNKNOWN


def test_updated_review_and_permuted_partitions(session, offer):
    connect(session)
    receipt(session, offer)
    receipt(session, offer, now=2, added_item_ids=[], skipped_item_ids=ITEMS[::-1])
    assert session.phase == Phase.REVIEW
    assert session._review_due == 301
    receipt(
        session, offer, "RESULT", 3, added_item_ids=[], skipped_item_ids=ITEMS[::-1]
    )
    assert session.outcome == Outcome.SAVED


def test_status_must_precede_explicit_identical_retry(session, offer):
    connect(session)
    receipt(session, offer)
    effects = reconnect(session)
    assert sent(effects) == ["READY", "STATUS"]
    status = parse_application(effects[1].payload, sender="desktop").data()
    assert status["offer_sha256"] == offer.sha256
    with pytest.raises(SessionError):
        event(session, Action.RETRY, 2)
    assert receive(session, "UNKNOWN", 3, transfer_id=TX) == ()
    assert session.outcome == Outcome.UNKNOWN
    assert session.phase == Phase.RETRY
    effects = event(session, Action.RETRY, 4)
    assert sent(effects) == ["OFFER"]
    assert effects[0].payload == offer.payload
    receipt(session, offer, "RESULT", 5)
    assert session.outcome == Outcome.SAVED


def test_saved_receipt_resolves_lost_result_without_resending(session, offer):
    connect(session)
    receipt(session, offer)
    reconnect(session)
    assert receipt(session, offer, "RESULT", 3) == ()
    assert session.outcome == Outcome.SAVED
    with pytest.raises(SessionError):
        event(session, Action.RETRY, 4)


def test_cancelled_initial_attempt_is_confirmed_not_saved_and_terminal(session, offer):
    connect(session)
    receipt(session, offer)
    event(session, Action.CANCEL, 2)
    receive(session, "CANCELLED", 3, transfer_id=TX)
    assert session.outcome == Outcome.NOT_SAVED
    assert session.phase == Phase.ENDED
    assert event(session, Action.RETRY, 4) == ()
    assert event(session, Action.RESUME, 4) == ()


def test_watch_local_cancel_requires_no_desktop_cancel(session):
    connect(session)
    receive(session, "CANCELLED", 1, transfer_id=TX)
    assert session.outcome == Outcome.NOT_SAVED


def test_cancelled_retry_cannot_prove_no_earlier_save(session):
    connect(session)
    reconnect(session)
    receive(session, "UNKNOWN", 3, transfer_id=TX)
    event(session, Action.RETRY, 4)
    receive(session, "CANCELLED", 5, transfer_id=TX)
    assert session.outcome == Outcome.UNKNOWN


def test_too_late_keeps_waiting_for_result(session, offer):
    connect(session)
    receipt(session, offer)
    effects = event(session, Action.CANCEL, 2)
    assert sent(effects) == ["CANCEL"]
    assert receive(session, "ERROR", 3, code="TOO_LATE", transfer_id=TX) == ()
    assert session.phase == Phase.CANCELLING
    assert session.outcome == Outcome.UNKNOWN
    receipt(session, offer, "RESULT", 4)
    assert session.outcome == Outcome.SAVED


def test_cancel_ack_loss_does_not_enable_replay(session):
    connect(session)
    event(session, Action.CANCEL, 1)
    reconnect(session)
    effects = receive(session, "UNKNOWN", 3, transfer_id=TX)
    assert effects[0].kind == EffectKind.END
    assert session.outcome == Outcome.UNKNOWN
    assert event(session, Action.RETRY, 4) == ()


@pytest.mark.parametrize("action", [Action.END, Action.LOCK, Action.CANCEL])
def test_local_stop_at_frame_deadline_always_ends_session(session, action):
    effects = connect(session)
    generation = session.generation
    terminal = event(session, action, 15)
    assert terminal[-1].kind == EffectKind.END
    assert session.phase == Phase.ENDED
    assert session.outcome == Outcome.UNKNOWN
    assert session.generation != generation
    assert all(effect.generation != session.generation for effect in effects)
    if action == Action.LOCK:
        cancel = parse_application(terminal[-1].payload, sender="desktop").data()
        assert cancel["type"] == "CANCEL" and cancel["reason"] == "locked"


@pytest.mark.parametrize(
    "code", ["STORAGE_ERROR", "VAULT_LOCKED", "SESSION_EXPIRED", "BUSY"]
)
def test_uncertain_errors_never_claim_rollback(session, code):
    connect(session)
    receive(session, "ERROR", 1, code=code)
    assert session.outcome == Outcome.UNKNOWN
    assert session.phase == Phase.ENDED


@pytest.mark.parametrize(
    "code",
    [
        item.value
        for item in ErrorCode
        if item.value
        in {
            "INVALID_ACCOUNT",
            "UNSUPPORTED_TOTP",
            "DUPLICATE_IN_BATCH",
            "NAME_CONFLICT",
            "PARAMETER_CONFLICT",
        }
    ],
)
def test_initial_validation_error_is_not_saved_but_retry_history_is_uncertain(
    offer, code
):
    for retry in (False, True):
        session = Session(SID, offer, now=0)
        connect(session)
        if retry:
            reconnect(session)
            receive(session, "UNKNOWN", 3, transfer_id=TX)
            event(session, Action.RETRY, 4)
        receive(session, "ERROR", 5, code=code, item_ids=ITEMS[:1])
        assert session.outcome == (Outcome.UNKNOWN if retry else Outcome.NOT_SAVED)


@pytest.mark.parametrize(
    "fields",
    [
        {"transfer_id": "9" * 32},
        {"item_ids": ["9" * 32]},
    ],
)
def test_error_must_reference_this_batch(session, fields):
    connect(session)
    receive(session, "ERROR", 1, code="INVALID_ACCOUNT", **fields)
    assert session.outcome == Outcome.UNKNOWN


def test_review_heartbeat_does_not_extend_idle_or_approval_deadline(session, offer):
    connect(session)
    receipt(session, offer)
    assert sent(event(session, Action.TICK, 11)) == ["PING"]
    assert sent(event(session, Action.TICK, 21)) == ["PING"]
    assert event(session, Action.TICK, 31)[0].kind == EffectKind.DISCONNECT
    assert session.phase == Phase.OFFLINE
    assert session.next_deadline == 301
    assert event(session, Action.TICK, 301)[0].kind == EffectKind.END


def test_valid_heartbeats_keep_channel_but_cannot_extend_review(session, offer):
    connect(session)
    receipt(session, offer)
    for now in range(11, 301, 10):
        event(session, Action.TICK, now)
        receive(session, "PONG", now)
    assert event(session, Action.TICK, 301)[0].kind == EffectKind.END
    assert session.outcome == Outcome.UNKNOWN


def test_exact_complete_frame_deadline_rejects_late_result(session, offer):
    connect(session)
    effects = receipt(session, offer, "RESULT", 15)
    assert effects[0].kind == EffectKind.DISCONNECT
    assert session.outcome == Outcome.UNKNOWN


def test_original_session_expiry_survives_reconnect(session):
    connect(session)
    event(session, Action.LOST, 1)
    event(session, Action.RESUME, 898)
    connect(session, 898)
    assert event(session, Action.TICK, 900)[0].kind == EffectKind.END
    assert session.next_deadline is None


def test_two_reconnect_attempts_at_least_two_seconds_apart(session):
    connect(session)
    event(session, Action.LOST, 1)
    event(session, Action.RESUME, 1)
    event(session, Action.LOST, 1)
    with pytest.raises(SessionError):
        event(session, Action.RESUME, 2.999)
    event(session, Action.RESUME, 3)
    event(session, Action.LOST, 3)
    assert event(session, Action.RESUME, 5)[0].kind == EffectKind.END


def test_stale_callbacks_cannot_close_or_feed_new_channel(session, offer):
    connect(session)
    old = session.generation
    reconnect(session)
    phase = session.phase
    for action in (Action.LOST, Action.AUTHENTICATED, Action.RECEIVE):
        assert event(session, action, 3, b"SYNTHETIC_PRIVATE_VALUE", old) == ()
    assert session.phase == phase
    receipt(session, offer, "RESULT", 4)
    assert session.outcome == Outcome.SAVED


def test_saved_outcome_is_never_downgraded_by_eviction_or_error(session, offer):
    connect(session)
    receipt(session, offer, "RESULT", 1)
    assert sent(event(session, Action.STATUS, 2)) == ["STATUS"]
    receive(session, "UNKNOWN", 3, transfer_id=TX)
    assert session.phase == Phase.CONFIRMED
    with pytest.raises(SessionError):
        event(session, Action.RETRY, 4)
    receive(session, "ERROR", 5, code="STORAGE_ERROR")
    assert session.outcome == Outcome.SAVED


@pytest.mark.parametrize("now", [float("nan"), float("inf"), True, -1])
def test_invalid_or_backwards_clock_rejected(session, now):
    with pytest.raises(SessionError):
        event(session, Action.TICK, now)
    assert session.phase == Phase.AUTHENTICATING


def test_all_reprs_are_redacted(session):
    payload = b"SYNTHETIC_PRIVATE_VALUE"
    assert repr(session) == "Session(redacted)"
    assert repr(Event(Action.RECEIVE, 1, SID, payload)) == "Event(redacted)"
    assert all("synthetic" not in repr(effect) for effect in connect(session))


def test_previous_session_callbacks_and_effects_cannot_target_new_session(offer):
    old = Session(SID, offer, now=0)
    old_effects = connect(old)
    new = Session("8" * 32, offer, now=10)
    assert old.generation == new.generation
    for action in (Action.AUTHENTICATED, Action.LOST, Action.LOCK, Action.RECEIVE):
        assert new.dispatch(Event(action, old.generation, old.session_id), now=0) == ()
    assert new.phase == Phase.AUTHENTICATING
    assert all(effect.session_id != new.session_id for effect in old_effects)


def test_review_deadline_is_capped_by_original_session_lifetime(offer):
    session = Session(SID, offer, now=0)
    connect(session, 880)
    receipt(session, offer, now=881)
    assert session._review_due == 900
    assert event(session, Action.TICK, 900)[0].kind == EffectKind.END


def test_connection_loss_before_first_authentication_ends_without_resume(session):
    assert event(session, Action.LOST, 1)[0].kind == EffectKind.END
    assert session.outcome == Outcome.NOT_SAVED
    assert event(session, Action.RESUME, 2) == ()


def test_unsolicited_second_hello_cannot_start_another_batch(session):
    connect(session)
    assert receive(session, "HELLO", 1, session_id=SID)[0].kind == EffectKind.END
    assert session.outcome == Outcome.UNKNOWN


def test_loss_before_hello_does_not_invent_an_earlier_offer(session):
    event(session, Action.AUTHENTICATED)
    effects = reconnect(session)
    assert sent(effects) == ["READY", "STATUS"]
    receive(session, "UNKNOWN", 3, transfer_id=TX)
    assert session.outcome == Outcome.NOT_SAVED
    event(session, Action.RETRY, 4)
    receive(session, "CANCELLED", 5, transfer_id=TX)
    assert session.outcome == Outcome.NOT_SAVED


@pytest.mark.parametrize("review_seen", [False, True])
def test_late_cancel_heartbeat_is_armed_even_before_review(session, offer, review_seen):
    connect(session)
    if review_seen:
        receipt(session, offer)
    event(session, Action.CANCEL, 2)
    receive(session, "ERROR", 3, code="TOO_LATE", transfer_id=TX)
    assert sent(event(session, Action.TICK, 12)) == ["PING"]
    assert session._frame_due == 18  # Sending does not renew incoming idle time.
    receive(session, "PONG", 12)
    assert session._frame_due == 27
    receipt(session, offer, "RESULT", 13)
    assert session.outcome == Outcome.SAVED


def test_confirmed_idle_disconnect_preserves_receipt_and_saved_outcome(session, offer):
    connect(session)
    receipt(session, offer, "RESULT", 1)
    saved = session.receipt
    assert event(session, Action.TICK, 16)[0].kind == EffectKind.DISCONNECT
    assert session.phase == Phase.OFFLINE
    assert session.outcome == Outcome.SAVED
    assert session.receipt is saved
    assert session.next_deadline == 900
    event(session, Action.RESUME, 16)
    assert sent(connect(session, 16)) == ["READY", "STATUS"]
    receive(session, "UNKNOWN", 17, transfer_id=TX)
    assert session.phase == Phase.CONFIRMED
    assert session.outcome == Outcome.SAVED
    assert session.receipt is saved
    with pytest.raises(SessionError):
        event(session, Action.RETRY, 18)
