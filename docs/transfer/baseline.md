# Investigation baseline — 2026-11-28

This is a source/GitHub review, not a new run of Watch tests. Source references
below are relative to the named repository at its pinned commit.

| Repository | Local / GitHub state |
| --- | --- |
| Desktop | Clean `main`, `6457b420213f9bdc11fa5902b3bad5dc1792a75d`, same GitHub main; 0.11.0 |
| Watch | Local main `00fa84c` predates GitHub main `ff387fb6aaf3fa4316d4f10de3d0b6a24a7521d7`; PR #80 confirmed MERGED at that SHA |

Desktop has multiple existing worktrees for earlier stabilization work. Watch
has existing worktrees, a modified `gradle/libs.versions.toml`, untracked IDE
files and `.worktrees/`. They were left intact. A new Desktop documentation
branch is used; no Watch file is changed. Only root AGENTS.md files were found
in the inspected tracked source areas. Both require synthetic data, explicit
compatibility analysis and honest evidence reporting.

GitHub queries found no open Desktop issues or PRs and no existing transfer
task to reuse. Closed Desktop roadmap #31 covers previous stabilization, not
transfer. Watch roadmap [#13](https://github.com/wrogistefan/desktop-2fa-watch/issues/13)
already tracks transfer; #33/#34 and draft PRs #60/#58 are historical proposals,
not accepted replacements for v0.3. #10 covers separate whole-vault exchange.
Open #27/#30/#37 include physical/platform evidence relevant to final acceptance.
Use those existing Watch issues; any missing receiver integration needs its own
Watch PR, outside this Desktop change.

## Requirements, implementation and evidence

| Area | Actual implementation inspected | Evidence / gap |
| --- | --- | --- |
| Desktop vault/TOTP | `vault/models.py`, `vault/vault.py`, `utils/base32.py`, `totp/generator.py`; Argon2id/AES-GCM v1 | Existing fixture/RFC suites; no transfer format or native integration |
| Desktop UI | `ui_textual/app.py`, `forms.py`, `operations.py`; row indices, workers, five-minute input idle lock | Existing headless form/validity/lock tests; no transfer selection or screens |
| Desktop model boundary | Nullable names, digits 6/7/8, positive unbounded period; legacy Base32 accepts cases outside wire profile | Must validate outgoing copies strictly; never tighten loaded vault schema to implement transfer |
| Watch storage | v2 codec, encrypted receipts, migration/archive recovery and commit gate | Synthetic codec/migration/fault/interop reports; no implicit migration, no complete device durability proof |
| Watch validation | `transfer/TransferOffer.kt`, `TransferPlan.kt`; shared `app/src/test/resources/transfer-v1/offer-vectors.json` | Whole-batch validation/duplicates and exact-byte digest; Desktop must execute same vectors |
| Watch wire/state | `TransferWire.kt`, `TransferProtocol.kt` | Strict directional codec, deadlines, STATUS/receipt and consent effects; does not authenticate/open sockets |
| Watch ownership | `presentation/VaultTransferOwner.kt`, `VaultSession.kt` | Session/write mutex, local candidate identity, stale callback rejection, heartbeat without user activity; transport/UI caller absent |
| Shared native | `native/transfer/core.h`, `core.cc`, CMake/JNI/CFFI PoC | Standalone SPAKE2/importer/TLS; serialized handles, bounded BIO queues, profile checks; not a production Desktop package |
| Watch #80 | Optional pinned app JNI packaging, binding and license/export/source guards | Default off, no native caller, network permission or receiver/consent UI; enabled build alone proves no runtime transfer |

The native API exposes `create/message/finish/tls_start/tls_step/feed/drain/read/
write/disconnect/close` operations. Role 1 is Desktop/Bob/TLS server. Application
I/O requires authenticated full TLS. Host code still owns socket deadlines,
credential lifetime and reconnect limits. Production must not expose the
`D2FA_TEST_API` key-copy function. The pin is BoringSSL
`594a44291086dcc7cef06cabec4c0b47afd674c0`.

## Historical checks and current GitHub observations

- Desktop CI covers Windows/macOS/Linux × Python 3.11/3.12/3.13, quality,
  installed wheel/sdist and CLI minimum dependency checks. Last release CI run
  [42962513164](https://github.com/wrogistefan/desktop-2fa/actions/runs/42962513164)
  succeeded; scheduled CodeQL run 46102587732 succeeded. Neither tests transfer.
- Watch main #80 runs Android CI
  [46103351412](https://github.com/wrogistefan/desktop-2fa-watch/actions/runs/46103351412),
  optional native [46103351401](https://github.com/wrogistefan/desktop-2fa-watch/actions/runs/46103351401),
  native PoC [46103351512](https://github.com/wrogistefan/desktop-2fa-watch/actions/runs/46103351512)
  and isolated transport [46103351500](https://github.com/wrogistefan/desktop-2fa-watch/actions/runs/46103351500)
  were successful at inspection. These are distinct scopes.
- Watch `docs/testing/transfer-native-poc-2026-11-12.md` records Linux enabled
  upstream suites/sanitizers and 1000 JNI/CFFI exchanges on Linux, Windows x64
  and macOS 15 arm64. Full T0–T12 remains open, including security-fix review,
  adversarial composition and real Wear OS.
- Watch `docs/testing/transfer-watch-poc-2026-11-12.md` records synthetic
  loopback/startup/hidden-input and three-ABI APK checks. Its isolated APK has no
  accounts, approval, receipts, STATUS or mDNS implementation.
- Watch `docs/testing/transfer-owner-2026-11-13.md` records 32 focused cases and
  a 474-case JVM/interoperability run with a Windows symlink skip. PR #80 review
  report records 474 JVM cases with two skips (symlink and unconfigured external
  bridge). These are different runs, not contradictory totals or current reruns.
- Read the related offer/commit/activation/session/wire/protocol reports and
  `docs/testing/README.md` in Watch for scope. Earlier physical vault/lifecycle
  evidence does not exercise the new transfer receiver or paired Desktop.

## Release blockers

Watch still needs explicit activation/consent screens, Wi-Fi-bound receiver,
discovery/manual endpoint, native/socket/session hookup and lifecycle cleanup.
Its minSdk is 30, target/compile SDK 37; required permissions and routing need
actual version/device checks. Every new Watch vault session requires its manual
password; no Remember/cache unlock. Its 60-second idle lock wins over five-minute
review and packets cannot renew it. Desktop has a separate five-minute policy.

No physical device, paired-app, new native or application test was run for this
investigation. Nothing here authorizes receiving real secrets. No shared
security-standard change is proposed; Watch AGENTS.md needs no matching change.
