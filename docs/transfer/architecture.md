# Desktop transfer architecture

Design with [protocol/source foundations](protocol-v1.md), a [LAN/session owner](lifecycle.md)
and [Textual](textual.md) and [Qt flows](developer-guide.md#qt-owner-and-real-receiver-simulator) implemented. Release distribution
and paired acceptance remain pending. Follow v0.3, especially
Sections 2–9, without substituting Python ssl or another SPAKE2 implementation.

## Boundaries

Keep existing `vault`, `crypto`, `totp`, `entry_service` and `ui_textual` paths.
Do not reorganize the project merely to match a conceptual diagram.

| Module under `desktop_2fa/transfer/` | Responsibility |
| --- | --- |
| `source` | Shared copied selection, secret-free previews and source eligibility; no GUI framework or vault I/O |
| `protocol` | Strict preflight/application schemas, bounded framing, outgoing eligibility, exact OFFER bytes/digest and directional parsing |
| `session` | Pure serialized state/effect machine, injected monotonic clock/random source, one batch, deadlines, outcomes and retry policy |
| `discovery` | User-selected IPv4 interface enumeration and python-zeroconf advertisement lifecycle; public metadata only |
| `transport` | Async listener/socket and bounded read/write tasks, plaintext-to-native TLS transition, native CFFI resource owner |
| `watch_client` | UI-independent orchestration of source snapshot, protocol/session/transport and safe events; Desktop remains the network server |

Textual imports the public orchestration boundary, never TLS functions or wire
parsers. The transfer layer imports no Textual or CLI helpers. Use typed events
and static errors without secret-bearing repr/tracebacks; inject fake transport,
clock and account source for tests. Keep a future CLI caller possible without
adding commands, options or changed exit statuses now.

An account source provides an explicit copied selection from the unlocked
vault, or a temporary in-memory list. It never passes a vault password/file to
the transport. Preserve source order and explicit row identity even after UI
filtering. Freeze selection before generating CSPRNG item/transfer IDs; one
session owns one immutable OFFER. Strictly check eligibility before listening.
Map `account_name` to mandatory wire `account`; do not invent missing labels,
truncate, repair keys, substitute parameters or silently drop invalid rows.
Canonicalize only an eligible source key's outgoing copy after checking ASCII,
valid decoding and canonical trailing bits. Never modify the source vault.

## Connection and session flow

1. User selects 1–50 eligible accounts and one LAN IPv4 interface. Desktop starts
   a listener on that address and OS-assigned port, not all interfaces/VPNs.
   Advertise `_d2fa-xfer._tcp.local.` with only the contract's v/sid/auth fields.
   Display IPv4:port for manual entry **on Watch** if mDNS fails. Discovery and
   machine labels are untrusted; Desktop does not search for a listening Watch.
2. Watch connects with START; Desktop answers CHALLENGE. Verify exact roles,
   profile and sid/wid. Read PAKE_A, then enable masked Desktop code input.
   Remove only the display grouping space, preserve leading zeros and require
   eight ASCII digits. Permit one pending participant, never replace its input
   with another connection. Cancellation closes that pending socket/context.
3. Native Bob generates/processes exact PAKE messages, sends PAKE_B and starts
   TLS on the same socket. Preserve buffered TLS bytes during parser handoff.
   Authentication completes only when native `tls_step` confirms full Finished
   and the exact profile. No names, secrets, HELLO/READY/OFFER before that gate.
4. Receive matching HELLO, send exact READY limits, then initial OFFER. Retain
   the exact serialized bytes and SHA-256, excluding frame prefix. REVIEW is
   a preview, never success. Verify response transfer ID, digest and complete,
   disjoint added/skipped item-ID partition before accepting REVIEW/RESULT.
5. Only matching RESULT establishes saved outcome, including all-skipped receipt.
   Watch performs its own local approval and atomic receipt/account save. No
   Desktop COMMIT, remote migration or remote approval exists.
6. After authenticated loss, accept Watch RESUME only for retained sid/wid and
   credential. Perform fresh full TLS/ECDHE, HELLO/READY, then STATUS. Watch owns
   at most two automatic reconnect attempts, two seconds apart; Desktop rejects
   overlapping channels and retains original expiry, never starts PAKE silently.
   UNKNOWN permits identical OFFER retry and renewed Watch approval; it does not
   prove no historical save. A changed selection needs a fresh session/IDs.

All lengths, exact encodings, names, importer contexts, error codes and timers
come from the unmodified contract. Implement absolute complete-frame deadlines
so slow byte delivery cannot renew them. Bound queues as well as frame sizes:
native chunks are at most 16384 bytes, BIO queues at most 65536; a 262144-byte
application frame must be streamed through bounded chunks with backpressure.
Watch storage/KDF delays must not block heartbeat servicing.

## Native ownership and distribution

Reuse the shared core from a pinned Watch source commit, with an explicit source
manifest and controlled update process; do not copy the developer RPC/PoC server
as a product. Verify BoringSSL HEAD and clean tracked/staged/nonignored untracked
state at configure **and build** time. Keep same pin on both endpoints. Review
upstream security fixes separately; a correct pin is no vulnerability assessment.

Use CFFI against the bounded C ABI. One serialized owner creates/closes handles
and checks every return/length; Python tasks must not call a freed handle. Native
crypto runs outside Textual's event loop. Cancellation/exception/expiry closes
socket/tasks/handle in a guaranteed cleanup path. Retain only the imported native
credential for reconnect, not code or K. `disconnect` retains credentials only
after authentication; terminal `close` destroys the entire context.

Private static BoringSSL, hidden/prefixed dependency symbols, stable exported
wrapper ABI, production test API OFF and exact CFFI/JNI signatures are mandatory.
Ship platform binaries and project/upstream license notices. Users must not need
a compiler, JDK, source checkout or runtime download. Test coexisting Python
OpenSSL dependencies. Missing/invalid native binaries must disable transfer with
a static message, preserving ordinary vault/TOTP use; never choose a fallback
profile. Wheel platform/architecture tags and minimum OS/runtime versions need
explicit packaging evidence; generic CMake support does not supply it.

## Textual integration

Extend existing `ui_textual`, using its worker/form conventions. Add a transfer
entry point with multi-selection tied to original rows, eligibility reasons,
count/preview, interface/address screen, pending participant and masked code,
authentication progress, waiting-for-Watch review, reconnect/STATUS, outcome and
end-session action. Include a temporary account source in the same UI without
creating a vault. Never display secrets/current TOTP merely for confirmation.
Keep original wire names intact, but visibly escape otherwise allowed Unicode
directional marks/embeddings/isolates in local previews and details so they
cannot spoof the selected identity. Test that display policy in T06; do not
silently broaden the contract's Cc/U+202D/U+202E rejection rule.

Own the controller with the screen/app generation. Route events to the event
loop and reject late callbacks after Lock, screen teardown, quit or a new
session. Transfer network activity must not set app `busy` for the session:
`_check_inactivity` currently skips busy file operations, which must not become a
transfer lock bypass. Heartbeats/progress are not user input. Preserve existing
five-minute policy; Lock/quit closes the listener/advertisement, clears widgets
and ends the credential. A local source edit requires ending the frozen transfer.
The current root-screen guard also skips inactivity when `vault is None`.
T06 must replace that guard with explicit sensitive-session ownership: a
temporary list/code/transfer counts even without an unlocked vault or modal.
Start its idle clock on explicit entry, clear the temporary source on idle Lock
and test root-screen operation without a vault, including the exact deadline.

UI outcomes must distinguish confirmed not saved (e.g. matching CANCELLED for
an initial pending offer), saved (matching RESULT), and unknown. A disconnect,
timeout, STORAGE_ERROR, TOO_LATE or closed window after possible submission is
not rollback. Say: “Could not confirm the result. The accounts may have been
added.” TOO_LATE keeps waiting for RESULT; UNKNOWN from STATUS is distinct from
that delivery uncertainty. Do not retry cancelled offers or claim cancellation
from sending CANCEL. Static error categories may identify selected item IDs,
never raw input, paths or exception messages.

Success/end screens explain that Desktop/source files remain intact and service
recovery codes should be retained. Restart loses temporary lists/OFFER/credentials;
no automatic recovery or receipt journal is promised.


## Qt composition

`app.watch_transfer` renders selection and bounded controls using the same
Source and Transfer objects as Textual. `app.transfer_worker` runs the existing
asyncio owner on a QThread and queues only fixed status and code-input controls
across the boundary. Qt never calls native TLS or reads/writes a vault from its
transfer window. Window lock/close clears output immediately; cleanup retains
and joins thread owners. External app-loop exit also joins them. See the
[developer guide](developer-guide.md) for DTO compatibility, loopback Watch
simulation and checks against copied frozen payloads.
