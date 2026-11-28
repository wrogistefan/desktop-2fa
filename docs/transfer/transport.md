# Opt-in TCP transport foundation (T05, partial)

`desktop_2fa.transfer.transport` provides bounded asynchronous IPv4 TCP
primitives. Nothing imports it from the normal CLI/Textual startup or starts a
background service. This foundation does not implement an authenticated
account transfer or the `watch_client` controller. The separate
[discovery layer](discovery.md) provides IPv4 candidates and explicit DNS-SD
advertisement. T05 remains open, as do the independent shared-core T03 gates.

## Explicit binding and participant ownership

Create a listener only with `await Listener.listen(selected_ipv4)`, inside an
async context manager. The supported factory requires a canonical literal IPv4;
it performs no DNS resolution, interface scanning or default-interface choice.
It binds that exact address and OS-assigned port, with AF_INET only. Wildcard,
multicast, limited broadcast, host names and IPv6 are rejected before socket
creation. Public unicast addresses are not rejected merely for being outside
RFC 1918: an address range proves no security. Explicit loopback is allowed for
developer tests, not automatically selected for an end-user LAN session.

The public endpoint contains only address/port and formats as `IPv4:port` for
future manual display. Manual entry belongs on Watch. A future interface picker
must enumerate real local interfaces, identify/filter LAN/VPN/loopback choices
and require the user to select one; this module does not infer interface type
from an IP. There are no wildcard fallback, UPnP, relay or Internet requests.

One accept-loop task owns an OS backlog of one and at most one reserved socket.
The reservation starts at OS accept, before the controller takes it from the
single-slot queue. Extra connections are closed immediately rather than
replacing a pending code participant. Closing the connection releases its slot
only after owned I/O children finish. The accept loop yields between connections
so an always-ready peer cannot monopolize the event loop. These bounds do not
guarantee denial-of-service resistance: a legitimate pending participant can
occupy the slot until its controller deadline/cancellation.

## Framing, deadlines and native handoff

`read_preflight(deadline=...)` reads exactly four length bytes, validates
1..2048 before reading a payload, then returns a schema-checked Watch preflight
Message. Only one read may be active for the entire frame; a second reader
cannot consume part of its body. Every fragment uses the same absolute
event-loop monotonic deadline, including prefix and body. There is no Python
stream-reader read-ahead: following frames/TLS bytes remain in the socket for
the next operation. The method checks syntax/direction/profile, not ordering or
binding to this session's sid/wid; the controller must enforce those.

`write_preflight` accepts only validated Desktop preflight messages, never
HELLO/READY/OFFER or account data. Both preflight and raw writes enforce actual
deadline-bound socket backpressure. Timeout, EOF, malformed input or provider
failure closes the affected connection; a partially written frame cannot be
retried on that same TCP stream. Errors have static text without chained
provider exception text. Invalid local chunk sizes/concurrent operations are
rejected before I/O without disrupting the operation already in flight.

After preflight, `receive`/`send` move at most 16384 raw bytes per call. They are
low-level ciphertext/control primitives, not a TLS implementation or an
authentication check. Only the shared native owner may produce/consume TLS
chunks. The future controller must gate all application I/O on the native full
TLS/profile result, stream larger application frames through bounded chunks,
drain output, preserve pending native-write buffers and honor T04 identities.
The [initial authentication owner](pairing.md) and [application stream](stream.md)
provide these native/socket primitives; their session/controller integration
remains required. Raw transport availability is never permission to send
plaintext accounts.

## Cleanup and remaining integration

Use async context managers or `aclose()` for deterministic shutdown. `close()`
cancels owned I/O before closing the socket; `aclose()` additionally joins
children and the listener task. Closing a listener wakes an accept waiter and
closes its reserved participant. External cancellation propagates after closing
the affected resource; cancellation caused by its owner maps to TransportError
for the caller of that closed connection. The controller must also join its
own outer tasks; this layer cannot own native workers/UI callbacks.

The separate [initial authentication owner](pairing.md) provides bound initial
START/CHALLENGE/PAKE ordering, post-PAKE_A code submission and sequential native
workers through full TLS, with 5s startup, 180s entry and 15s PAKE/TLS budgets.
T05 still needs controller ownership of discovery/manual mode and the application
stream, authenticated session effects, retained-credential RESUME
and complete teardown. It must enforce T04 complete-frame/write deadlines
inside I/O. Do not substitute generic per-read timeouts or renew them per byte.
The current raw primitives do not choose those policy durations themselves.

Synthetic tests use loopback sockets and controlled I/O failures to cover
fragmentation, coalesced preflight/TLS-byte preservation, prefix bounds, wrong
direction/profile, reservation/rejection/release, cancellation, stalled reads
and writes, deadline propagation and redacted errors. They reject asyncio error
logs rather than suppressing them. No physical LAN, firewall, mDNS, native TLS
pump or paired Watch result is claimed; these remain separate evidence gates.
