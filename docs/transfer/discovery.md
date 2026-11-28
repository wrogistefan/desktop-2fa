# Explicit interface selection and DNS-SD (T05, partial)

`desktop_2fa.transfer.discovery` is opt-in infrastructure, with no normal
CLI/Textual startup integration. Install the optional `transfer` extra for
python-zeroconf and ifaddr. Importing this module neither enumerates interfaces
nor opens sockets. No vault format, CLI or source-account behavior changes.

`await interfaces()` queries OS adapter metadata in a worker, without DNS or
network probes. It returns IPv4 candidates and adapter names, removing loopback,
wildcard, multicast and limited broadcast. It does not select a default, infer
physical/VPN identity from address ranges, or declare an interface trusted.
The future picker must require an explicit LAN choice, show escaped OS names
and explain VPN/virtual-adapter ambiguity. Public unicast ranges are eligible.
An OS interface query already running in a worker can finish after caller
cancellation; it owns no transfer sockets, credentials or source accounts.

After creating a listener on the selected IPv4, the controller can explicitly
call `await Advertisement.publish(listener.endpoint, sid)`. It must own the
returned object in an async context manager or call `aclose()` on every exit.
The instance is `D2FA-<first eight sid characters>._d2fa-xfer._tcp.local.`.
TXT contains exactly `v=1`, the full lowercase 32-hex `sid`, and
`auth=D2FA-SPAKE2-BSSL1`. The only address record is the selected IPv4 and the
port is the listener's OS-assigned port. The ephemeral hostname uses the same
session label, never the computer name, username, account names or Watch ID.

AsyncZeroconf receives an explicit one-address interface list, V4Only and
`apple_p2p=False`; it never receives its default/all-interface choice. This
selects the outbound multicast interface; mDNS libraries may use a wildcard
receive socket for multicast. It does not change the TCP listener's exact bind.
Name changes on collision are disabled. A collision/provider/startup failure
becomes a static DiscoveryError after cleanup; no alternate name, interface or
automatic fallback is chosen. Registration and its returned announcement
awaitable share one five-second budget.

Closing withdraws records and shuts down the private provider, with a three-second
budget. If goodbye/shutdown fails, the public synchronous emergency socket close
is attempted on the same event loop. Concurrent/repeated closes share one task;
caller cancellation waits for cleanup and then propagates. Failure of emergency
shutdown raises a static error; it is not reported as successful cleanup.
If cleanup fails during caller cancellation, CancelledError retains precedence
and carries a static cleanup-failure note, without provider details.
Peers can retain cached records until TTL expiry, so withdrawal is not instantaneous.
The controller must remove the advertisement when the original session ends,
including idle lock, quit and expiry; this layer does not own a session clock.

The listener's endpoint remains available if the user explicitly selects manual
mode without mDNS, including when the optional dependency is missing. The user
enters that IPv4:port **on Watch**. Discovery records and manual addresses are
unauthenticated hints; neither permits account output before native TLS
authentication. No browsing, peer-provided metadata, UPnP, relay or Internet
request is implemented here.

Tests use synthetic adapters/providers and an optional real ServiceInfo object
without multicast sockets. They cover exact records, rejected metadata before
provider construction, missing dependencies, announcement cancellation,
repeated cancellation during shutdown, emergency cleanup and redacted errors.
Physical multicast, firewall, interface disappearance and paired Watch discovery
remain NOT RUN. Native/TCP/session orchestration and Textual integration still
remain before T05/T06 acceptance.

Provider API reference: [python-zeroconf documentation](https://python-zeroconf.readthedocs.io/en/latest/api.html).
