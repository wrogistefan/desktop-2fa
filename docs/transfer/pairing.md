# Initial incoming authentication owner (T05, partial)

`desktop_2fa.transfer.pairing.authenticate` takes ownership of one reserved
Connection and performs only the initial START → CHALLENGE → PAKE_A → PAKE_B →
full native TLS exchange. It returns an explicit Authenticated socket/native
owner only after the native full-handshake/profile result. No application
frames or accounts are sent. It is not wired into normal CLI/Textual startup.

The caller supplies a fresh session ID, original monotonic session expiry, an
explicit trusted NativeLibrary and an asynchronous masked-code UI callback.
The listener must reserve one participant throughout this call. The callback
is invoked only after a valid PAKE_A with the bound sid/wid. START may specify
the advertised sid or null for manual addressing. Other session IDs, participant
IDs, wrong message order and RESUME in this initial-attempt path are rejected.

Each complete START, CHALLENGE write and PAKE_A has a separate five-second
budget, capped by original session expiry. START uses the connection's original
accept/reservation time, so taking a queued participant does not renew it.
Code entry has at most 180 seconds
after receipt of PAKE_A. The Watch independently enforces three minutes from
its own display time; Desktop cannot know that exact instant. After code
submission the remaining PAKE/TLS exchange has one 15-second absolute budget.
Fragments and native drain/feed cycles do not renew it. Code entry accepts a
mutable eight-ASCII-digit buffer and preserves leading zeros; presentation-layer
group-space handling remains the UI's responsibility. No automatic PAKE retry
is implemented.

Native creation, SPAKE2 and TLS calls run in workers, sequentially. Handle
ownership is assigned inside the creation worker, so cancellation cannot lose
a newly-created handle. Cancellation closes the socket immediately while
joining any already-running native call before closing the handle. Python
cannot safely terminate a native call/thread; the event loop remains responsive,
but cleanup can wait beyond a deadline for that call to return. The deadline
still prevents continuing the exchange or returning authenticated success.
This is an explicit limitation, not a hard real-time execution guarantee.

The entered mutable buffer is overwritten after native creation and on all
terminal paths; Python/native temporary copies cannot be guaranteed erased.
Failures have static text and no provider exception chain. Initial connection
loss, native failure, timeout or cancellation destroys this attempt; none of
them returns a retained credential or restarts PAKE. The returned owner must
be closed on lock, quit and terminal session end. It does not manage its own
15-minute timer after returning: that belongs to the session/controller owner.

The handshake pump drains bounded native ciphertext through deadline-bound
TCP writes before requesting more input. PAKE_B is the final plaintext frame;
TLS follows on the same socket, using the transport's exact-read handoff.
Only the shared native TLS implementation authenticates, without Python ssl
or a substitute cipher. Future application pumping must additionally preserve
pending SSL_write buffers and serialize reads/writes, enforce complete-frame
deadlines and apply the pure session's HELLO/READY/effect policy.

Synthetic tests cover prompt ordering, identity binding, manual START, leading
zeros, invalid-code clearing, code/session expiry, cancellation during native
creation, immediate socket closure and worker/handle cleanup. The separate
`native/tools/check_pairing.py` gate runs fragmented-preflight loopback exchanges
against a real Alice C ABI peer, with no account data. Native CI runs it on
the three existing native host platforms. It supplements, rather than replaces,
the 1000 CFFI/Kotlin-JNI marker/reconnect exchanges and upstream suites.

The separate [incoming RESUME owner](resume.md) reuses the full native TLS gate
after validated preflight and explicit credential transfer, without another PAKE.
T05 remains incomplete: application/session/discovery ownership and Textual
lifecycle still need integration.
The independent T03 shared-core/JNI/close-notify gates remain open. No physical
Watch, real LAN/firewall, paired account save or real-secret readiness is claimed.
