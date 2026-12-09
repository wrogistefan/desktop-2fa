# Selected-account transfer to Watch

Status: experimental transfer integration, local checkpoint 2026-12-09. Desktop has opt-in
Textual and Qt configurators backed by the UI-independent LAN/session owner; there is no
transfer CLI. The configurator fails closed without the private installed native
component. Release distribution and paired acceptance remain pending; no real-secret
acceptance is claimed. See [Textual behavior and limits](textual.md).

The product direction is one-way addition of selected TOTP accounts through the
existing Textual or Qt interface. Desktop accounts stay intact. No synchronization,
replacement, deletion, whole-vault exchange or separate transfer application is
included. A temporary, memory-only account source is also required by the
contract; it must not create a vault. Both sources use the same transfer layer.

Offline-first means no Internet requirement, cloud service, relay or external
synchronization. Explicit local device-to-device communication over the LAN is
part of this model. Development dependency downloads and GitHub CI are separate
from application runtime.

- [Unmodified source contract v0.3](desktop-2fa-transfer-v0.3.md)
- [Provenance, precedence and controlled updates](contract-source.md)
- [Repository investigation and evidence boundaries](baseline.md)
- [Desktop architecture, native boundary and Textual flow](architecture.md)
- [Threat model and memory lifecycle](security.md)
- [Compatibility and test/acceptance plan](verification.md)
- [Implementation roadmap and task criteria](roadmap.md)
- [Implemented strict protocol/source foundations](protocol-v1.md)
- [Shared native source/build boundary](../../native/README.md)
- [Experimental host wheels and installed checks](distribution.md)
- [T0–T12 evidence and remaining acceptance gates](acceptance-ledger.md)
- [Checks for this documentation checkpoint](documentation-checks.md)
- [Local stabilization gates and results](stabilization.md)
- [Coordinated native lifecycle import and compatibility](native-lifecycle-update.md)
- [Post-quantum assessment and transition plan](pq-transition.md)

The document version **v0.3**, wire version **1**, profile
`D2FA-SPAKE2-BSSL1`, Desktop storage version **1** and Watch storage version
**2** are independent. Wire compatibility requires no Desktop vault migration.

The copied contract contains historical statements that no implementation had
been tested when it was written. They remain unchanged as source material;
[the dated baseline](baseline.md) records later implementation and evidence.
Historical Watch E1/E2 proposals and draft PRs #58/#60 do not override v0.3.
Code and passing CI do not establish readiness for real secrets.

The [pure Desktop session policy](session.md) documents the implemented T04
event/effect boundary, outcome semantics and pending orchestration obligations.

The [initial authentication owner](pairing.md) covers bounded START/PAKE/native
TLS ordering and worker cleanup, without account frames (T05, partial).

The [authenticated frame stream](stream.md) documents bounded native/socket
application pumping and its separate session/credential ownership obligations.

The [retained-credential authentication owner](resume.md) binds RESUME to the
original participant and performs fresh full TLS without repeating PAKE.

The [serialized conversation](conversation.md) connects policy effects, concurrent
frame I/O, local controls and ticks, without enabling the end-user configurator.

The [explicit LAN session owner](lifecycle.md) composes initial authentication,
conversation, discovery/manual mode, incoming RESUME and terminal cleanup.

The [discovery foundation](discovery.md) documents explicit IPv4 candidates,
exact session-only DNS-SD metadata and advertisement cleanup (T05, partial).

The [opt-in TCP foundation](transport.md) records the partial T05 listener,
bounded I/O, cleanup guarantees and remaining application/session orchestration.

For Desktop implementation, DTO ownership, data format and future Watch hooks,
see the [developer guide](developer-guide.md) and
[Desktop review](../transfer-desktop-review.md).


Qt implementation and synthetic receiver instructions are in the
[developer guide](developer-guide.md#qt-owner-and-real-receiver-simulator).
A Windows GUI build with working transfer requires an explicit reviewed
production native artifact; source installations without it still refuse transmission.
Local builds and simulator checks do not close physical Watch acceptance.

Without that explicit artifact the existing Windows build remains available,
but transfer fails closed when requested. An explicitly invalid artifact fails
the build; it never silently produces a non-transfer build. Existing CI calls
are preserved and no CI configuration was changed.
