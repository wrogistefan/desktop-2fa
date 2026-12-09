# Post-quantum transfer assessment and transition plan

Decision checkpoint: 2026-12-09. Local research and planning only. The owner
authorized stabilization of the existing transfer alongside this assessment,
with no push, PR, release, Store submission or other publication. This document
does not authorize a new cryptographic implementation or change the copied
[v0.3 contract](desktop-2fa-transfer-v0.3.md).

## Current assessment

The implemented `D2FA-SPAKE2-BSSL1` profile is **not post-quantum ready**:

| Boundary | Current mechanism | Assessment |
| --- | --- | --- |
| Code-based authentication | BoringSSL standalone SPAKE2, Edwards25519/SHA-512 | Classical discrete-log construction; no PQ authentication claim |
| TLS key establishment | TLS 1.3 external PSK imported from SPAKE2; mandatory fresh P-256 ECDHE | Classical key establishment; no PQ confidentiality claim |
| Record protection | Three allowed standard TLS AEAD suites | Symmetric encryption does not replace PQ key establishment/authentication |
| Reconnect | Retained credential, fresh full TLS, exact participant binding | Must be assessed with initial pairing; not a separate PQ boundary |

Evidence: `native/transfer/core.cc` configures `SSL_GROUP_SECP256R1` and checks
the negotiated group against `NID_X9_62_prime256v1`. The profile, importer and
role/context bindings are specified in v0.3 Sections 3.1–3.3. No ML-KEM group
is enabled by this wrapper. Library support alone would not enable one.

## Threats and distinct claims

Selected TOTP seeds can remain useful until the service secret is rotated.
A LAN attacker can retain both preflight/PAKE and TLS traffic. Expiry of the
eight-digit code does not expire those recordings or the transferred seeds.
Future cryptanalysis of classical exchanges must therefore be considered.
Later upgrades cannot retroactively protect previously captured exchanges.

Evaluate these claims separately:

1. **Recorded-session confidentiality:** a passive recorder who obtains a
   cryptographically relevant quantum computer later cannot recover transferred
   seeds. A standard hybrid TLS exchange is a candidate mitigation, subject to
   the full PSK/importer/transcript composition assessment.
2. **Authentication against an active quantum attacker:** an attacker with that
   capability during pairing cannot impersonate either endpoint. Keeping
   classical SPAKE2 does not establish this property, even if TLS uses ML-KEM.
3. **Credential compromise and reconnect:** define what remains protected after
   code, native credential or endpoint compromise, and whether reconnect inherits
   all claimed properties. Never infer these from one successful handshake.

Malware, a compromised compiler/library/OS, screen observation and endpoint
memory compromise remain outside the current protection boundary. A PQ profile
would not fix them. This is a threat assessment, not a proof of exploitability
of today's product or a prediction of when quantum attacks become practical.

## Stabilize before replacing the profile

First make the existing profile a reliable **synthetic test baseline** through
the [stabilization gates](stabilization.md). Preserve source data, explicit
unknown outcomes, idempotent retry, local consent, bounded cleanup and fail-closed
installation behavior. Those requirements survive any cryptographic replacement.

Do not treat that baseline as approval for real-secret use or public release.
Before public release, decide and document the target profile and acceptable
residual risk. The owner has currently forbidden publication. A future release
requires a separate decision and the existing composition/platform/device gates.

## Candidate approaches to investigate

| Candidate | Potential benefit | Unresolved requirement |
| --- | --- | --- |
| Standard hybrid TLS key exchange, existing SPAKE2 | Candidate protection for recordings; much of the application workflow can stay | Classical pairing remains; establish exactly which passive confidentiality claim the composition supports |
| Hybrid TLS with reviewed PQ-capable password authentication | Retains a short-code workflow while addressing active authentication | Select and assess a concrete reviewed scheme/library; no custom PAKE mathematics or unreviewed combination |
| Hybrid TLS with a high-entropy authenticated out-of-band bootstrap | Could avoid relying on a short password as the sole trust anchor | A feasible trusted bootstrap on Desktop/Wear OS, entropy and replay/transcript analysis, and acceptable user interaction |

These are research options, not three approved profiles. No replacement PAKE or
out-of-band channel has been selected. In particular, do not assume that eight
digits are a high-entropy PSK, that an unauthenticated QR code provides identity,
or that an ephemeral PQ key alone authenticates its owner.

For hybrid TLS, assess the standard ML-KEM groups in RFC 10024 rather than
inventing a KEM combiner. Compare X25519MLKEM768 and SecP256r1MLKEM768 against
actual pinned-library APIs, supported target builds and the PSK importer.
This is not a decision to change from BoringSSL to OpenSSL. It does not imply
that the currently pinned BoringSSL revision implements the required complete
profile. Initial web retrieval of the pinned headers failed; a subsequent local
inspection in WSL verified clean BoringSSL HEAD
`594a44291086dcc7cef06cabec4c0b47afd674c0`. Its `include/openssl/ssl.h` declares
`SSL_GROUP_X25519_MLKEM768` (`0x11ec`), `SSL_GROUP_MLKEM1024` (`0x0202`) and
`SSL_set1_group_ids`; the listed public constants do not include a P-256/ML-KEM
hybrid. The same header documents the RFC 9258 PSK importer, and the current
wrapper uses `SSL_CREDENTIAL_new_pre_shared_key`. This narrows the initial
hybrid-TLS feasibility candidate to X25519MLKEM768 at this pin. It does **not**
establish that the combined profile works: imported-PSK/hybrid interop, Android
ABI builds, active authentication, security composition and device costs remain
unverified. No PQ group was enabled, compiled into a modified profile or tested.

## Sequenced work and acceptance

| Step | Deliverable | Exit condition |
| --- | --- | --- |
| PQ0 inventory | This assessment and a local decision record | Distinguish passive confidentiality, active authentication and endpoint compromise; enumerate both endpoint changes |
| PQ1 feasibility | Exact library revisions/APIs, candidates and references | Verify hybrid group plus imported-PSK support on Windows/macOS/Linux/Android; document maintenance/legal constraints and reviewed authentication options |
| PQ2 composition design | Reviewed protocol proposal with threat model | Specify bindings, KDF/importer use, downgrade rejection, failure behavior, reconnect and security claims; independent cryptographic review before real-secret acceptance |
| PQ3 isolated prototype | Separate profile and synthetic cross-endpoint harness | No default/fallback activation; negative group/profile/authentication tests; reproducible artifact/provenance checks |
| PQ4 device comparison | Measured classical and candidate results | At least 100 authentications per profile on the named Watch/host pair; median/p95 excluding human input, CPU/memory, battery methodology, bytes and fragmented I/O; no invented measurements |
| PQ5 release decision | Accepted claims and compatibility/rollout plan | Complete device/security gates, explicit owner approval, and no implication that older captured sessions are protected |

PQ0 is drafted locally. PQ1 has local pinned-header/API evidence only; PQ1–PQ5
remain open. No PQ prototype or device measurement has been performed. Use
synthetic seeds exclusively in all stages.

## Compatibility, migration and coordinated repositories

- Stabilization does not change the wire format, native ABI, vault formats, KDF
  parameters, source data or existing installed interfaces.
- A future algorithm change requires a **new profile identifier**. Decide
  separately whether the framing/wire version also changes; a new TLS group is
  not permission to silently reinterpret an existing profile.
- Bind the selected profile, roles, both endpoint identifiers and authentication
  transcript into the reviewed authentication/key-derivation design. Require the
  expected negotiated group before any account data. Never invent ad-hoc KDFs.
- Reject unknown/mismatched profiles. No automatic retry using the classical
  profile after PQ failure, and no credential reuse across profiles. End existing
  sessions and generate a new code/context for a new profile.
- Specify old/new Desktop–Watch compatibility explicitly. Prefer a clear upgrade
  requirement before public rollout rather than silent downgrade. Wire receipts
  and storage migrations are separate decisions; do not promise either unchanged
  or changed until the candidate design is reviewed.
- Keep Desktop and Watch storage formats and passwords independent of transport.
  A future transport upgrade does not itself require rewriting vaults or rotating
  TOTP secrets; previously exposed/captured secrets require separate assessment.
- Watch requires matching specification, native/JNI bindings, receiver and
  lifecycle tests, profile handling, user guidance and benchmark records.
  Desktop requires matching CFFI/native pin, packaging, UI and adversarial gates.
  Update both repositories through the existing provenance process. The Watch
  repository was not edited in this checkpoint; no shared security-standard
  change is introduced here. Compare its applicable AGENTS.md before that work.

## Sources and evidence limits

Primary sources checked on 2026-12-09:

- [RFC 9794](https://www.rfc-editor.org/rfc/rfc9794.html), terminology and recorded-traffic threat.
- [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html), standard hybrid TLS groups and composition requirements.
- [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), ML-KEM standard;
  official search metadata was available, but full-page retrieval failed.
- [BoringSSL ssl.h](https://boringssl.googlesource.com/boringssl/+/HEAD/include/openssl/ssl.h),
  current API context only; not a statement of pinned revision support.
- Local copied contract, native wrapper and source manifest, plus the
  [acceptance ledger](acceptance-ledger.md). Historical host successes do not
  establish Android-product, device or PQ acceptance.

No benchmark, independent security audit, formal proof, Watch build, library-pin
upgrade or cryptographic parameter change is claimed by this document.
