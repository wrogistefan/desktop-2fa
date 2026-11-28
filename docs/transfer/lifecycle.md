# Explicit LAN session ownership (T05)

`lifecycle.Transfer` composes the existing listener, advertisement, initial
authentication, conversation and incoming RESUME owners. Construct it on the
application event loop with a frozen Offer, explicitly selected IPv4 address,
trusted already-loaded NativeLibrary, asynchronous post-PAKE code callback and
nonblocking status callback. Construction creates a fresh random sid and starts
the original fifteen-minute policy clock; it opens no socket. `run()` is one-shot.
No ordinary application startup, product CLI or vault path calls this layer.

`advertise=True` publishes only the existing exact session metadata on the chosen
address. `advertise=False` explicitly selects manual IPv4:port entry on Watch.
Advertisement failure ends this session; it never silently changes interfaces,
enables manual fallback or retries initial PAKE. The status endpoint is available
only while the session is live. Discovery is public metadata, not authentication.

After initial full native TLS, Conversation runs the existing Session policy.
Only a transport loss followed by successful native disconnect returns OFFLINE
with a retained credential. Listener accepts another incoming connection on the
same endpoint. RESUME validates original sid/wid/profile before invoking the
serialized policy callback for at most two attempts, at least two seconds apart.
An unrelated/early candidate is closed without consuming a valid credential.
An accepted handshake failure is terminal. Fresh full TLS precedes HELLO/READY
and STATUS; the owner never retransmits OFFER on its own or reports REVIEW as
saved. The same Session, original expiry and original review deadline survive
reconnection. Existing uncertainty and matching receipt semantics are unchanged.

All user controls carry captured sid/generation identities. Stale controls are
rejected. Local END/LOCK, and CANCEL before authentication or while OFFLINE, end
locally and close listener/active sockets immediately. Active-conversation CANCEL
still follows its acknowledgment/uncertainty policy. The owner separately watches
the original/review termination deadline even during setup, code entry, idle
OFFLINE and worker cleanup. Network traffic never reports user input activity.

Each acquisition runs as an owned task. If cancellation races with a successful
listener/advertisement/authentication return, the result is registered before
cancellation propagates, so it can be closed. Stop cancels only the owned stage,
not its caller. External cancellation is propagated after joined cleanup; repeated
cancellation cannot skip joining. Advertisement withdrawal starts independently
of potentially slow native worker completion. Listener, advertisement and native
cleanup are all attempted even if one fails. Static problem metadata replaces
provider exception details; status repr excludes contents. Source names, secrets,
entered codes and raw peer errors are absent from status objects.

Python cannot terminate an executing native thread or guarantee memory erasure.
Immediate socket closure/starting withdrawal is distinct from completion of
joined native work. Network caches can retain previously advertised public
metadata. The shared-core close-notify and product JNI corrections remain open;
controlled abrupt disconnect gates do not resolve those issues.

Synthetic ownership tests cover late acquisition during local/external
cancellation, repeated cancellation during cleanup, explicit manual mode,
discovery/authentication/callback/cleanup failures, expiry and rejected candidates
before successful resume. Production-CABI loopback gates compose actual initial
PAKE/TLS and a synthetic OFFER/RESULT, and abrupt loss followed by new-TCP RESUME,
fresh TLS and STATUS/RESULT with exactly one code prompt. They do not prove Watch
consent, storage durability, real-device timing or readiness for real secrets.

The [experimental Textual configurator](textual.md) supplies source selection,
masked code/status screens, temporary memory-only sources and input-idle cleanup.
Compiler-free binaries
and physical/paired adversarial acceptance remain T07. These foundations alone
do not complete the aggregate T05 or transfer acceptance gates.
