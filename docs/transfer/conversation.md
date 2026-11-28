# Serialized authenticated conversation (T05, partial)

`watch_client.Conversation` connects the pure Session policy to an already
authenticated native Stream. It owns one connection phase, not LAN setup,
discovery, source collection or the complete configurator. The outer owner must
create Session before startup/authentication so its original lifetime is not
renewed, own listener/advertisement and enforce UI input inactivity separately.

The conversation emits AUTHENTICATED only for the matching authenticated owner,
then delivers complete Watch frames to the model. READY/OFFER, STATUS/retry,
CANCEL, PING/PONG and receipt outcomes come from ordered model effects; the UI
does not parse protocol. Outgoing payload bytes remain frozen. Only a matching
RESULT/STATUS receipt establishes SAVED; REVIEW and successful writes do not.

One task serializes local controls, incoming frame completions, write completions
and monotonic ticks. One reader and one ordered writer may operate concurrently.
Local controls carry immutable sid/generation identities; stale events are ignored
and invalid local phases do not become network errors. At most eight controls
and eight pending outgoing effects are queued; authenticated reply flooding
ends the channel instead of growing memory. No unbounded event stream is created.

Session exposes a complete-frame receive deadline separately from its earliest
heartbeat/termination tick. A ten-second heartbeat must not become a ten-second
read timeout. Incoming framing retains its absolute deadline; a local transition
does not extend an already-pending frame read. A transition
that shortens it is also enforced by the actor's next policy tick, which closes
the socket at the earlier boundary. Writes get fixed complete-frame budgets
when queued, capped by original session/review termination. Byte fragments,
outgoing heartbeats and callbacks never renew original lifetime or UI activity.

`stop(locked=True)` immediately ends an active policy, clears queued source
payload references and closes network output. It does not wait for CANCEL
acknowledgment. Asynchronous cleanup cancels/joins owned read, write, control and
stop tasks, joins native work and closes the native owner. Python cannot force a
native call to return or guarantee erasure of immutable/runtime copies. A
finished conversation rejects further controls/stop requests so old UI callbacks
cannot terminate a later authenticated generation; the outer session owner must
handle local end/lock while OFFLINE.

Transport failure returns OFFLINE only after old operations are joined and
native disconnect succeeds, retaining the original credential for explicit
incoming RESUME. A Python object alone is not evidence of native survival.
Native/protocol/internal failure is terminal. Stream retains fatal classification
across concurrent shutdown so a secondary socket-closed error cannot hide it;
failure of native disconnect also ends the context. Cleanup failure has a static
problem value rather than provider details. Existing SAVED outcome is not
downgraded by later transport/cleanup errors.

Snapshots contain only phase, outcome, validated receipt/review item IDs,
session/generation identities and static problem metadata. Their repr excludes
contents. They contain no names, source secrets, entered code or raw peer error
text. Callback failure ends the conversation and closes resources without
logging provider exception details. Network callbacks do not report user input.

Tests use a synthetic stream/native model for receipt uncertainty, cancellation,
stale controls, heartbeat/read budgets, bounded queues, lock during stalled
output, failure precedence, disconnect failure, and STATUS before explicit
byte-identical retry after separately represented authentication. A real-CABI
loopback gate composes initial PAKE/TLS, this model/actor/stream, HELLO/READY, a
50-account synthetic OFFER and matching RESULT. Its policy clock starts before
network startup. It does not exercise Watch UI/consent/storage or real accounts.

The [outer LAN owner](lifecycle.md) composes listener/discovery/manual mode and
the coordinated initial/RESUME/termination lifecycle. The [Textual configurator](textual.md)
supplies source and input-idle ownership; packaging, shared-core/JNI corrections and physical/adversarial
paired evidence remain open. The existing close-notify problem is not resolved
or covered by the controlled abrupt-loss tests.
