# Desktop ? Watch transfer review

Review date: 2026-12-08. Scope: Desktop product functionality, Qt integration,
synthetic Watch testing and the packaging changes strictly needed to run it.
No version changes, release notes, CI/CD changes, installer preparation or
publication. Existing user file `native/tools/check_replay.py` is untouched.

## What was completed

- Retained strict v1 in-memory OFFER export, preflight validation, 1?50 account
  bounds, exact-byte digest, immutable retry, directional messages and source
  preservation. No Desktop vault format/API migration or cryptographic parameter
  change. Corrupted/unsupported input fails closed with a fixed diagnostic.
- Hardened receipt matching against inconsistent directly constructed Offer
  metadata. Both IDs and membership come from exact payload bytes. Preserved
  fixed refusal/parser codes through session observations to actionable UI text,
  independently of saved/not-saved/unknown outcomes.
- Added Qt **Send accounts to Watch** and locked-screen **Temporary Watch
  transfer**: selection, eligibility, preview, temporary add/remove, explicit
  adapter/discovery mode, masked pairing, status, cancel, identical retry,
  receipt checking and end-session controls. Transfer never writes a vault.
- Shared Source/Row/eligibility logic lives in `transfer/source.py`; the old
  Textual module retains compatibility imports. There is one codec/model path,
  not competing Qt/Textual export schemas.
- Qt worker owns an asyncio loop and existing Transfer backend off the GUI
  thread. Enumeration is also off-thread. Closing/locking clears visible data
  immediately; owners survive until resources join. External app-loop exit also
  joins workers. User-input idle policy covers the temporary source without a
  vault, and network notifications do not renew it.
- Added a small loopback Watch simulator using real production PAKE/full TLS,
  strict frames, in-memory receipts and commit counting. Gates cover Qt and the
  UI-independent owner, approval/refusal, locked/storage failures, malformed and
  unsupported input, cancellation, lost RESULT/STATUS, UNKNOWN/identical retry
  and 50-account transfers. It uses synthetic data and does not print accounts.
- Windows packaging includes transfer dependencies and an explicitly supplied
  native artifact, using the existing wheel provenance/license policy. Added an
  opt-in PE export inspector requiring x64 DLL and exact production exports.
  No arbitrary runtime library path or fallback is introduced. Added dependency
  notices and updated the runtime legal inventory for changed build inputs.
- Added an isolated copied-payload smoke option for real Qt/native transfer.
  The production verifier still rejects dirty or changed source trees; local
  functional artifacts do not become release candidates or installer manifests.
- Updated user/developer guides, security boundaries and DTO ownership docs.

## Remaining blockers

The Desktop workflow is testable against a synthetic receiver. Physical
Desktop ? Watch and release acceptance remain separate:

- Actual Watch receiver/consent/atomic receipt storage, Android network routing,
  process-death behavior and device timing require Watch-side integration and
  physical testing. A simulated in-memory commit is not durability evidence.
- The pinned shared core still destroys credentials on graceful TLS
  `close_notify`. Abrupt-loss RESUME/STATUS works in synthetic native gates;
  the graceful case needs a reviewed coordinated Watch/core correction and pin
  import. The shared source/ABI was not silently forked here. Existing JNI
  issues are also Watch integration dependencies.
- Independent native/profile/composition review and the remaining hostile
  TLS/replay/device gates in the [acceptance ledger](transfer/acceptance-ledger.md)
  remain open. The 13-case hostile-authentication run is not that full review.
- New transfer-specific Qt strings use English fallback where existing catalogs
  lack translations. Full translation review remains before localized rollout.
- The new zeroconf LGPL notice is included. Before external distribution, review
  corresponding-source/relinking obligations for this added dependency alongside
  the existing runtime legal review. No external distribution occurred here.

## Technical debt discovered

- Historical roadmap/native README checkpoints understate newer implementation;
  use dated evidence and the current developer guide rather than infer readiness.
- Direct DTO constructors are not validation. Continue to revalidate at trust
  boundaries and avoid duplicate wire schemas.
- Separate stream/LAN problem enums describe distinct failure layers. The optional
  trailing Snapshot rejection code preserves existing positional constructors.
- Python/Textual/Qt/OS can copy secrets. Reference cleanup and controlled buffer
  clearing do not guarantee memory erasure, restart recovery or host protection.
- Installed component absence deliberately refuses transfer; pure source installs
  do not automatically search developer build directories.

## Recommended next steps before Watch integration

1. Reuse unchanged v1 fixtures and the [developer guide](transfer/developer-guide.md),
   then connect a synthetic Watch product build to the completed Desktop UI.
2. Coordinate shared-core graceful-close and Watch JNI fixes in reviewed upstream
   changes and import the exact approved pin. Do not repair provenance by merely
   editing the local source manifest.
3. Test real local consent/refusal/lock, account conflicts, storage interruption,
   durable restart receipts, STATUS/UNKNOWN, identical retry and cancel/commit races.
4. Exercise LAN/manual/mDNS/firewall and phone-off/no-Internet conditions on devices.

## Recommended next steps before release

1. Close the native composition/adversarial and physical gates; repeat per supported
   OS/architecture. Passing this Windows run is not macOS/Linux evidence.
2. Complete localization and new dependency license/source obligations.
3. Build from reviewed committed sources with the explicit production artifact;
   run the unchanged strict production verifier and copied-payload transfer smoke.
4. Confirm the user/recovery guidance against paired Watch evidence. No release
   preparation or authorization is implied by these recommendations.

## Verification

All supplied accounts/passwords are explicitly synthetic. No personal vault or
Watch device was used. Current task results are recorded below after completion.

Previous checkpoint: 2196 passed, 10 skipped in the full Windows repository suite;
259 protocol/session/workflow/conversation and 98 workflow/UI/lifecycle focused
checks also passed. Those earlier results are historical, not substituted for
verification of the new Qt/packaging changes.


Completed checks for the Qt/simulator task:

- Production native verification with the PE inspector: passed (pinned source
  bytes and exact production exports); no shared core source/ABI was modified.
- Real native loopback receiver gate: all 9 scenarios plus the 50-account batch
  passed. Hostile authentication: 13 cases ? 1 repetition passed.
- Qt source/native gate: 8 scenarios plus the temporary 50-account batch passed.
- Local Windows onedir build with explicit native artifact: passed. Copied
  payload with `python -I -S` and no installed site-packages: 9 Qt/native
  scenarios passed, including real loopback discovery registration/withdrawal.
- Read-only artifact check: all 55 frozen application modules match current
  source code fingerprints; all private native files match validated inputs.
- Focused final GUI/Textual/source/packaging checks: 102 passed. Account/add GUI
  regression: 87 passed. Existing backup round-trip check: 1 passed.
- Mypy: passed (75 source files). Ruff: passed. Black check of source/tests and
  changed native/build tools: passed (164 files). Runtime legal inventory and
  corresponding existing Qt source checksums: passed. `git diff --check`: passed.
- The full repository run is recorded below after it completes. Its dev-reset
  fixture encountered a sandbox Git Bash mkdir permission error. The same test
  passed outside the sandbox in a new synthetic workspace directory; the
  unrelated dev-reset script was not changed.

The local artifact is at `build/transfer-qt-freeze/dist/Desktop2FA`; copied-payload
results are in `build/transfer-qt-freeze/smoke-report.json`. This dirty-tree
functional artifact has no production installer/release manifest. No clean-host
EXE installation, physical Watch or macOS/Linux check was performed.

Full Windows repository run: **2205 passed, 10 skipped, 2 failed**, one existing
zxcvbn deprecation warning, 1405.46 seconds. The command used a fresh workspace
`--basetemp` and disabled pytest's inaccessible cache provider.

The failures were:

- `test_reset_preserves_user_data_and_only_installs_in_project_environment[False]`:
  Git Bash mkdir permission error in the sandbox. A separate run outside the
  sandbox passed, using only a new synthetic project and mocked installer.
- `test_destination_created_during_work_is_not_overwritten[False]`: the existing
  15-second GUI test wait expired. Both False/True cases passed in a separate
  rerun (2 passed) without modifying persistence code, KDF or the test timeout.
  The full run is therefore **not claimed entirely green**. The timeout remains
  a validation limitation; an isolated pass does not prove it cannot recur.

Final focused checks cover the completed outcome-notice behavior and optional
packaging input. Earlier full-suite collection is supplemented by those final
checks and the rebuilt copied-payload gate. The global Black check is not
claimed green: the existing untracked `native/tools/check_replay.py` formatting
issue remains untouched. Source/tests and changed build/native tools passed
the explicitly scoped Black check above.
