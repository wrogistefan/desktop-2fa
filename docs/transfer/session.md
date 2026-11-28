# Pure Desktop session policy (T04)

`desktop_2fa.transfer.session.Session` accepts events and monotonic timestamps
and returns ordered effects. It performs no network, native, file, vault or UI
operations. Source data is one validated, immutable OFFER snapshot; no mutation
or second batch is possible. This model does not authenticate a transport.

## Controller boundary

One controller serializes dispatch and consumes effects. Every callback and
effect carries `(session_id, generation)`. Use a fresh CSPRNG sid for each new
session; never retag an old callback with the current session's identity. Old
callbacks are ignored before parsing or advancing time. After disconnection or
termination the generation changes, invalidating queued application SENDs.
Cleanup effects target their original identity, never a new socket/session.

Only dispatch AUTHENTICATED after the native owner has completed full TLS and
profile verification. Plaintext RESUME_OK, PAKE finish and a TCP connection are
insufficient. T05 must bind the exact sid/wid/profile, permit only one channel,
serialize native disconnect/handshake/closure, and enforce preflight/PAKE/TLS
deadlines. A fatal native error destroys the credential: dispatch END rather
than promising reconnect. OFFLINE is only for loss with retained credentials.

| Phase/event | Ordered effects / result |
| --- | --- |
| Native authentication | Await matching Watch HELLO; no application SEND yet |
| First matching HELLO | READY with exact v1 limits, then original OFFER |
| REVIEW | Validated immutable partition, still UNKNOWN; await Watch consent/save |
| Matching RESULT | SAVED plus receipt partition; REVIEW is cleared |
| Authenticated channel loss | DISCONNECT old generation, retain original lifetime; never repeat PAKE |
| Incoming reconnect admission | At most two attempts per session, at least two seconds apart; Watch initiates TCP |
| Full fresh TLS and HELLO after reconnect | READY then STATUS for the original ID/digest, never blind OFFER |
| STATUS → UNKNOWN | No automatic send; explicit RETRY may emit identical original bytes |
| User CANCEL | Send CANCEL, await CANCELLED or RESULT; TOO_LATE continues waiting |
| Matching initial CANCELLED | NOT_SAVED, terminal; no replay/resume |
| Lock/end/expiry/protocol error | END, drop source/OFFER/review references; keep established outcome |

SEND is only a proposal: it may fail before, during or after a partial write.
The model therefore marks UNKNOWN before emitting OFFER. This conservative
boundary also covers cancellation between READY and OFFER effect consumption.
T05 must recheck identity/deadlines before writing queued bytes. END may carry
a best-effort `CANCEL(reason=locked)` control payload for the old connection;
cleanup may attempt it within existing bounds, but must not delay local Lock or
wait for acknowledgement. It must close native/socket/listener/advertisement
regardless. END never carries account data.

## Outcomes, retry and cancellation

Only a RESULT whose transfer ID, exact-byte SHA-256 digest and complete disjoint
item partition match the frozen OFFER confirms SAVED. Partition order is not a
wire constraint. Updated REVIEW replaces display metadata without confirming
storage or renewing the original review budget. No Desktop COMMIT exists.

NOT_SAVED means no OFFER effect was emitted, or a matching initial CANCELLED /
initial account-validation error proves rejection before save. Storage errors,
vault errors, timeout, loss and window closure after possible submission remain
UNKNOWN. A later account-validation error or CANCELLED after lost history and
STATUS UNKNOWN cannot prove that an earlier save never happened. UNKNOWN means
no retained receipt, not rollback or proof of absence. The future UI must say:
“Could not confirm the result. The accounts may have been added.”

An unacknowledged local cancellation may reconnect only to resolve STATUS;
UNKNOWN then ends the session without offering replay against that intent.
Confirmed cancellation always ends the credential/session. Explicit retry is
available only after STATUS UNKNOWN, never after confirmed cancellation/success.
A previously matching RESULT remains SAVED even if a later receipt was evicted
or a status request fails; these events cannot undo established evidence.

## Deadlines and scheduling

The caller passes finite, nondecreasing numeric monotonic time. Booleans and
other invalid local clock/event usage raise a static SessionError.
Session deadline is the original start +900s,
including offline/handshake time. First REVIEW starts a maximum 300s approval
budget, capped by session expiry. This model conservatively keeps that original
budget across updated REVIEW/reconnect rather than extending it with traffic.

`next_deadline` schedules TICK and bounds the transport's complete-frame reads
and writes: 30s without a valid frame in REVIEW, 15s elsewhere after HELLO/TLS.
Complete frames at or after the deadline are too late. A delayed partial frame
cannot renew the budget. While review/late-cancel completion is pending, emit
PING every 10s and answer valid PING with PONG. Sending heartbeats does not renew
peer idle time; valid incoming frames do, never the session/review deadline.
In cancellation the complete-frame budget is 15s. Deadline expiry is checked
before accepting frames; local Lock/end still terminate at an idle boundary.

CONFIRMED retains the original session for optional STATUS, so its connection
also has the outside-REVIEW 15s idle budget. An idle DISCONNECT is transport
cleanup, not a failed transfer: it preserves SAVED and the validated receipt.
Fresh authenticated reconnect/STATUS remains possible within original limits;
no receipt eviction, idle event or error can downgrade established success.

T05 must enforce deadlines inside I/O, not only call dispatch afterward. T06
must separately enforce Desktop's five-minute sensitive-session inactivity;
network traffic is not user activity. This pure model neither implements those
workers nor verifies a physical Watch, atomic Watch receipts or native faults.
Shared T03 gates and T05/T06/T07 acceptance remain independent requirements.

## Verification

`tests/test_transfer_session.py` uses synthetic accounts and controlled time for
ordering, exact resend bytes/digest, receipt partitions, lost RESULT/eviction,
initial and uncertain cancellation, TOO_LATE/storage faults, cross-session stale
callbacks, reconnect limits, exact time boundaries, original session/review
expiry and heartbeat during delayed storage. These tests are protocol-policy
evidence only; final-head full CI and review results belong on the PR.
