# Desktop transfer implementation roadmap

Status: T00 merged in PR #96 (`4b9f34b`); T01 merged in PR #97 (`998d928`);
T02 merged in PR #98 (`c2c01b7`); T04 merged in PR #100 (`e50d225`).
T03 has the CFFI foundation in PR #99 (`3b6c369`), with shared-core acceptance
gates still open. T05 has raw TCP in PR #101 (`599fa88`), discovery in PR #102
(`83e6c9b`), initial authentication in PR #103 (`1d72fb0`), application streaming
in PR #104 (`c240b64`) and incoming RESUME in PR #105 (`e340fbb`). Serialized
conversation merged in PR #106 (`17ad5ee`); the [LAN session owner](lifecycle.md)
merged in PR #107 (`6435248`). The [experimental Textual checkpoint](textual.md)
merged in PR #108 (`084d715`) with source selection and input-idle cleanup.
Experimental [host-wheel assembly and installed gates](distribution.md) merged
in PR #109 (`196e2be`). Synthetic hostile loopback authentication checks merged
in PR #110 (`f0ed635`); three-host gates passed, including the post-merge retry
after a Maven HTTP 429 download failure. See the [acceptance ledger](acceptance-ledger.md)
for exact runs and their limited scope. A [local stabilization follow-up](stabilization.md)
runs a completed-transcript replay/session-mixing slice on Windows; broader
MITM and forbidden-TLS-profile testing remains open. The separate
[PQ transition plan](pq-transition.md) does not change the existing protocol.
Shared-core corrections from Watch #81 are imported locally in the
[native lifecycle follow-up](native-lifecycle-update.md); cross-platform/JNI
revalidation and paired acceptance remain open.
T06/T07 and the parent remain open. No
release/publication or repository-setting change is included. Tasks below are
small review units; split further when a change cannot be reviewed independently.
All changes use synthetic accounts and preserve the existing CLI and vault.
GitHub task links are maintained here after creation.

## Order and completion policy

T00 → T01 → T02 → T03 → T04 → T05 → T06 → T07, with independent codec and native
work possible only after T00. Land each reviewed PR after relevant local checks,
required CI and concrete bot-finding review. Verify reports in code; explain
false positives without broad scanner exclusions. Do not auto-close tasks whose
required evidence is absent. Keep the parent open until final gates, including
separately prepared physical/paired evidence, are satisfied.

Prefer an early minimal synthetic vertical slice: explicit selection → secure
connection → actual Watch review/consent → atomic save → matching RESULT/STATUS
and retry. A scripted peer can test Desktop before Watch is ready but cannot
substitute for that slice. Watch changes require separate Watch PRs; reuse its
roadmap #13 and open #27/#30/#37 for relevant existing dependencies.

## T00 — Contract, investigation and architecture

- Goal/scope: this documentation PR; exact source copy, provenance/update
  process, source-based baseline, boundaries, threats, UI and test plan.
- Depends on: review of both repositories and current GitHub, v0.3 in full.
- Acceptance: copy byte/hash match, all local decisions separate, no misleading
  readiness claims, issues linked and dependency/acceptance criteria explicit.
- Tests/docs: provenance/link/source review and `git diff --check`; CI reviewed.
- Existing users: no runtime/storage/CLI change or migration.
- Closure blocker: documentation PR not merged or unresolved contract conflict.

## T01 — Strict protocol and source eligibility

- Goal/scope: independent `transfer/protocol`, exact preflight/directional
  application codec/framing and immutable OFFER builder; no sockets or UI logic.
- Depends on: merged T00; pinned Watch shared OFFER fixtures.
- Acceptance: v0.3 exact schemas/limits/types, exact digest, canonical encodings,
  all algorithms/6-or-8 digits/periods; explicit ineligible rows; unchanged source.
- Tests/docs: shared vectors and provenance, malformed/boundary/fragmented inputs,
  response partition validation; document safe errors and mapping.
- Existing users: existing stored seven-digit/null/legacy records still load;
  wire restrictions do not alter storage models or CLI.
- Closure blocker: vector divergence, coercion/repair or unbounded parsing.

## T02 — Shared native source and reproducible build boundary

- Goal/scope: vendor or reference the exact shared Watch core with source/hash
  manifest, same BoringSSL pin, private static build and license/export guards.
  No fork of PAKE/TLS mathematics and no product listener.
- Depends on: T00; current shared core/PR #80 reviewed. Coordinate any core
  correction in Watch separately and import the reviewed update explicitly.
- Acceptance: clean source checked at configure/build; stable documented ABI,
  test API OFF, hidden dependency symbols, required notices; no moving branch.
- Tests/docs: source-tamper/pin/export tests, enabled upstream suites/sanitizers
  and per-host build evidence; document update/security-fix review responsibility.
- Existing users: no vault/API change; ordinary operation works without native.
- Closure blocker: wrong pin, exposed key/dependency symbols, missing licenses or
  unverified claimed host build. Full adversarial/device acceptance stays in T07.

## T03 — CFFI owner and synthetic authenticated transport gate

- Goal/scope: thin Python adapter, serialized resource owner and bounded native
  I/O pump; synthetic marker only, no real accounts or production UI.
- Depends on: T02; T01 startup codec.
- Acceptance: Desktop Bob/TLS server, exact bytes, full handshake/profile before
  app I/O, fresh TLS reconnect with retained credential, no secret-bearing errors.
- Tests/docs: CFFI/JNI 1000 host exchanges, incorrect code/role/context, partial
  I/O, cleanup/cancellation and SSLKEYLOGFILE guard; per-platform evidence ledger.
- Existing users: optional/experimental capability; unavailable library fails
  safely without breaking normal vault/TOTP use.
- Closure blocker: adapter ABI mismatch, leaked handles/K, pre-auth application
  output or undocumented platform skips. Physical gates remain open in T07.

## T04 — Pure Desktop session and STATUS/retry outcomes

- Goal/scope: independent serialized event/effect state machine with injected
  monotonic time; frozen batch, cancellation, expiry and reconnect policy.
- Depends on: T01; integrate authenticated adapter contract from T03.
- Acceptance: HELLO/READY ordering, one batch/credential/channel, matching result
  partition, UNKNOWN semantics, STATUS before identical retry, TOO_LATE handling,
  no automatic PAKE/cancelled replay; three distinct outcome categories.
- Tests/docs: controlled-clock state/fault matrix, lost RESULT/receipt eviction,
  stale callbacks, all timeouts and heartbeat during delayed peer storage.
- Existing users: no Desktop vault writes, password/session policy or CLI change.
- Closure blocker: inferred rollback/success, changed retry bytes or revived session.

## T05 — LAN listener, advertisement and bounded orchestration

- Goal/scope: async user-selected IPv4 listener, python-zeroconf advertisement,
  manual endpoint display and UI-independent `watch_client` orchestration.
- Depends on: T03/T04; Watch Wi-Fi receiver/discovery/native hookup is a separate
  dependency for paired completion, not code to add in this repo.
- Acceptance: Watch connects to Desktop; exact DNS-SD fields, no wildcard/VPN
  autobind/UPnP/Internet/phone relay; bounded single pending code attempt,
  lossless preflight-to-TLS handoff and serialized reconnect/cleanup.
- Tests/docs: synthetic loopback, malicious discovery/peer input, slow reads and
  writes, interface selection, no mDNS/manual mode, cancellation/task shutdown.
- Existing users: networking only after explicit local action; no startup service.
- Closure blocker: wildcard bind, protocol in UI, orphan listener/advertisement or
  an unbounded I/O path. Firewall/physical LAN cases stay NOT RUN until T07.

## T06 — Textual sources, selection and transfer flow

- Goal/scope: selected unlocked-vault entries and temporary memory-only list;
  preview, LAN session, masked code, progress, Watch consent wait, outcome/retry.
- Depends on: T01/T04/T05. Real paired demonstration also needs Watch activation
  and batch-consent screens, session/native/socket integration and cleanup.
- Acceptance: explicit row identity/multi-selection/eligibility; responsive UI,
  no protocol logic in screens, no vault changes/autosave/temp persistence;
  five-minute input idle policy preserved, Lock/quit destroys transfer resources.
  Temporary-source sessions must also expire and clear their data on the root
  screen with no unlocked vault; update the existing no-vault inactivity guard.
- Tests/docs: headless both-source flows, filter/selection, masking/late events,
  no packet-renewed idle lock, not-saved/saved/unknown wording, synthetic captures;
  cover the exact idle boundary for the no-vault/root-screen temporary source;
  show allowed Unicode directional formatting as visible escapes in previews
  and details, preserving original wire names and testing spoof-resistant display;
  update manual, Textual security and changelog.
- Existing users: existing entry points and CLI unchanged; existing vault source
  stays intact, configurator creates none, no restart recovery promise.
- Closure blocker: absent Watch integration means paired slice remains open;
  synthetic peer screenshots cannot claim a working receiver.

## T07 — Distribution, adversarial and paired acceptance gates

- Goal/scope: production platform wheels/private binaries and compiler-free
  installs, full adversarial matrix, final evidence consolidation. Separate
  prepared physical/paired stage is tracked here, not executed on personal data.
- Depends on: T01–T06 and Watch roadmap #13 receiver/storage/lifecycle readiness.
- Acceptance: Windows/macOS/Linux tested Python matrix retained; each shipped
  architecture/OS explicitly verified, licenses/exports/source pin and OpenSSL
  coexistence checked; complete v0.3 T0–T12 evidence and composition review before
  real-secret acceptance. No release publication is authorized by this task.
- Tests/docs: installed artifacts outside checkout, fault/replay/MITM/fallback,
  logs/backup/lifecycle, LAN/manual/firewall/no-Internet/phone-off checks;
  prepared real Watch 100-authentication timing and paired transactional retry.
- Existing users: no Desktop format migration; native absence preserves core
  operation; explain Watch v2 reader/safety-copy limitations without importing it.
- Closure blocker: any required platform/device/security-review evidence NOT RUN,
  incomplete Watch receiver or unsupported packaging claim. Code/CI completion
  alone cannot close this task or the parent.

## GitHub tracking

- [Parent](https://github.com/wrogistefan/desktop-2fa/issues/87)
- [T00](https://github.com/wrogistefan/desktop-2fa/issues/88)
- [T01](https://github.com/wrogistefan/desktop-2fa/issues/89)
- [T02](https://github.com/wrogistefan/desktop-2fa/issues/90)
- [T03](https://github.com/wrogistefan/desktop-2fa/issues/91)
- [T04](https://github.com/wrogistefan/desktop-2fa/issues/92)
- [T05](https://github.com/wrogistefan/desktop-2fa/issues/93)
- [T06](https://github.com/wrogistefan/desktop-2fa/issues/94)
- [T07](https://github.com/wrogistefan/desktop-2fa/issues/95)
