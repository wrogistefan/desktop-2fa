# Local transfer stabilization

Owner decision: 2026-12-09. Stabilize the existing classical profile using
synthetic data while preparing the [PQ assessment](pq-transition.md). Work stays
local initially. The owner subsequently authorized a separate remote branch and
CI runs; releases, Store submissions and real-account transmission remain outside
the authorized scope.
This is an execution plan and evidence checkpoint, not a release approval.

Owner constraint: the Watch repository is read-only reference material. Do not
edit it or launch Android Studio, Gradle or Watch/device tests during this work.
Run local Desktop host checks sequentially to limit RAM use. GitHub CI may run
the existing pinned Kotlin/JNI host peer on remote runners. Arrange a separate device
test session with the owner when the physical-Watch gate is reached.

## Gates in order

| Gate | Required result | Current boundary |
| --- | --- | --- |
| S0 local baseline | Clean starting tree; source/ABI check; Desktop regressions | Starting branch `feat/watch-qt-workflow`, HEAD `843f162`; results below |
| S1 Desktop composition | Real PAKE/TLS loopback through both sources, rejection, cancellation, lost receipt, STATUS before retry, exactly one simulated commit | Expanded Qt native gate; simulator is not Android/durable storage |
| S2 shared core and Watch | Coordinated fixes for graceful-close credential retention, JNI pending-write stability and product disconnect binding; new provenance and repeated cross-language gates | Watch PR #81 already contains the fixes; Desktop import/adapter work is recorded in [the follow-up](native-lifecycle-update.md); remaining gates stay open |
| S3 adversarial/platform | Complete forbidden-TLS, replay/MITM/session-mixing matrix; installed artifact and cleanup across supported platforms | Existing hostile-authentication slice is partial; local Windows results cannot close the matrix |
| S4 paired synthetic device | Consent, lock, network loss, restart, interrupted save and durable receipt/idempotent retry on actual Watch | NOT RUN; requires a dedicated synthetic vault, correct device/app identification and coordinated Watch implementation |
| S5 pre-release decision | Composition review, complete evidence ledger, PQ target/residual risk decision and owner approval | Blocked by open gates; publication currently forbidden |

S2–S4 may reveal regressions that reopen S1. Keep the original v0.3 contract and
T0–T12 [acceptance ledger](acceptance-ledger.md) authoritative; passing one gate
does not turn a PARTIAL/NOT RUN requirement into PASS. Simulator success is not
evidence of Watch atomic storage or completed shared-core corrections.

## Changes at this checkpoint

This S0/S1 subsection and its Windows DLL results precede the subsequent
[S2 native import](native-lifecycle-update.md). The S2 record contains the
product adapter changes, fresh native build and later regression results;
earlier DLL checks are not relabeled as tests of the new source pin.

`native/tools/check_qt.py` additionally drives the actual Qt Cancel button after
authenticated OFFER delivery and requires a matching non-save outcome. The
gate now checks simulated commit counts for every outcome, including refusal
and errors, and exercises 50-account temporary batches through lost RESULT,
UNKNOWN/explicit retry and cancellation as well as success. Source entries must
remain unchanged. This improves the composition gate without changing product
code, wire messages, cryptography, vault formats, native ABI or timeouts.

The existing completed-transcript replay gate initially failed during Windows
TCP cleanup, after an expected rejection of replayed foreign identifiers.
`StreamWriter.wait_closed()` raised `ConnectionResetError`. The gate now ignores
only `ConnectionError` from that cleanup await. Independent Desktop acceptance,
prompt-count, native-channel closure and code-buffer checks remain mandatory;
authentication errors, unexpected outcomes and timeouts are not suppressed.
Before-fix diagnostic output was restricted to exception type and frame names,
never transcript contents or secrets. No product networking code changed.

## Verification record

Environment: local Windows, existing Python 3.13.11 virtual environment.
Synthetic loopback only; GUI checks use Qt offscreen. The starting Desktop
checkpoint was `843f162`; changes in this document's working tree are uncommitted.

- Focused transfer/Qt/Textual suite before the gate extension: **444 passed**,
  50.58 seconds, one existing zxcvbn deprecation warning. Covered GUI transfer,
  workflow, Watch client, lifecycle, session, resume, pairing, streams, transport,
  protocol, availability, wheel and Textual source/UI tests. Unique repository
  basetemp; pytest cache disabled.
- `native/tools/verify.py --library build/t03-native-host/d2fa_transfer.dll --windows-pe`:
  **PASS** for local imported-source consistency and production exports. This
  uses an existing local DLL, not a fresh native build or independent proof that
  its bytes were compiled from the source pin.
- `native/tools/check_watch_simulator.py --library build/t03-native-host/d2fa_transfer.dll`:
  **PASS**, nine scenarios plus a 50-account batch. Includes cancellation,
  malformed/unsupported messages, lost RESULT/STATUS and UNKNOWN/explicit retry.

- Expanded `native/tools/check_qt.py --library build/t03-native-host/d2fa_transfer.dll`:
  **PASS**, nine one-account scenarios and four 50-account temporary scenarios
  (saved, lost RESULT, UNKNOWN/explicit retry and actual Qt cancellation).
- `native/tools/check_replay.py --library build/t03-native-host/d2fa_transfer.dll --count 5`:
  **PASS after the cleanup correction**, five campaigns. Each checks completed
  transcript replay with original/different/rebound public identifiers, two
  simultaneous independent sessions and crossed PAKE points, plus successful
  control handshakes. Before the correction it failed with a cleanup reset;
  this is not evidence that replay authenticated or that all MITM cases pass.
- `native/tools/check_adversarial.py --library build/t03-native-host/d2fa_transfer.dll --count 5`:
  **PASS**, 13 hostile cases times five repetitions, with positive controls.
- `mypy src`: **PASS**, 75 source files.
- `ruff check .`: **PASS**. `black --check --workers 1 .`: **PASS**, 197 files,
  using a repository-local `BLACK_CACHE_DIR`. The first Black check identified
  formatting in the changed Qt gate and the existing replay gate; both were
  formatted once the replay tool also needed its cleanup fix. A formatter attempt
  using its default cache was interrupted; the local-cache rerun completed.
- `git diff --check`: **PASS**, with the existing Git CRLF-to-LF notice for the
  Qt tool, not a whitespace error.

Native DLL SHA256 for these local gates:
`2e34ab6c34bd7fdde35c7775ac0c023dba9d6938bd7ca000ffb8fb42db6ca382`.
No new full-suite result is implied by these slices. Native tests use an existing
local DLL; no new native build, Android receiver, device or platform acceptance
is inferred for that initial slice. Product source did not change during S0/S1,
so that regression run was not repeated solely for test-tool formatting/docs.
The subsequent S2 adapter change has its own focused and full-suite checks.

S2 follow-up: **2220 passed, 10 skipped, 1 failed** in the full Windows Python
suite (1215.88 s). The sole Git Bash sandbox permission failure passed with the
other dev-tools tests outside the sandbox (5 passed, 1 skipped). Fresh WSL
native CTest, ten CFFI authenticated-close/fatal-record checks, production export
verification and 1000 adapter exchanges also passed. See the [complete S2
record](native-lifecycle-update.md) for hashes, command scope and limitations;
this is not an aggregate all-platform or paired-Watch acceptance.

## Next concrete work

Earlier Desktop-only host slice (2026-12-09):
`native/tools/check_tls_rejection.py --library build/native-lifecycle-test/libd2fa_transfer.so --count 10`
passed in WSL using the fresh S2 production-export artifact (SHA256 recorded in
the lifecycle follow-up). After valid synthetic PAKE, TLS 1.2 and TLS 1.3 clients
with correct ALPN and no imported PSK were rejected terminally: two cases times
ten repetitions, bracketed by successful native exchanges. Ruff and Black passed
for the new tool. No product code or Watch files changed in this slice. This is
partial T5 evidence: correct-PSK forbidden groups/ALPN, PSK-only exchange,
resumption and early data remain untested. No new full-suite result is claimed.

## Host checkpoint — 2026-12-10

Both remote workflows ran at `2236cde0c1a90458be4a55a16faa895116608812`:

- [Native CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/48398815296):
  all three host jobs and the Linux sanitizer/upstream job passed. This repeats
  pinned-source checks, native CTest, Kotlin host-PoC/CFFI exchanges, the new
  authenticated-close/fatal-record gate, production exports, no-PSK TLS rejection,
  installed host-wheel checks and enabled upstream tests for the S2 pin.
  It is remote host/JNI evidence, not a local Gradle run or Android-product test.
- [Ordinary CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/48398841472):
  failed. Python regression jobs passed, but the Python 3.13 GUI job failed
  `test_temporary_without_vault_expires_on_idle`; Windows artifact generation was
  consequently skipped. Do not mark this workflow or S2 entirely green.

The failing idle test used `(real_uptime + 300) - real_uptime` to simulate the
exact boundary. For example, uptime `212.01459854014598` produces
`299.99999999999994`, which correctly does not satisfy the product's `>= 300`
condition. The test now supplies fixed timestamps, verifies the transfer remains
active at 299.5 seconds and is cleared at exactly 300 seconds, and substitutes
only the window module's clock instead of mutating the shared `time` module.
No idle threshold or application code changed. CI did not record its actual
timestamps, so this arithmetic defect is not proof of the sole cause of that
particular failure. The corrected GUI transfer module passed locally: 8 tests,
one existing zxcvbn deprecation warning, 15.77 seconds.

Downloaded the Windows production artifact from the successful native run to
`build/native-s2-ci-windows/`. It passed local source/export verification; its
manifest pins Watch `4b0d132` and BoringSSL `594a442`. DLL SHA256:
`4fd5239fbd0d694155ad36b74c3066d5a90ff04b1c37c3531ece421e42936a6b`.
This is the reviewed CI artifact, not an independently reproduced local build.

Against that DLL, five completed-transcript replay/session-mixing campaigns
passed, as did the Qt native gate: nine one-account scenarios and four temporary
50-account batches (saved, lost RESULT, UNKNOWN/explicit retry and cancellation).
Unlike the earlier S1 Windows runs, these exercise the updated S2 source pin.
The replay gate is now added to production-configuration native CI on all three
hosts; that workflow edit has not yet run remotely. The earlier native success
does not retrospectively include this added replay step.

No Watch files, vault formats, cryptographic parameters or production native
sources changed in this follow-up. No publication or paired-device acceptance
is implied. PQ analysis remains planning-only; the current profile is classical.

Additional local validation: 170 tests passed across GUI transfer, workflow,
lifecycle, session, native adapter and stream modules (12.59 seconds, one
existing zxcvbn deprecation warning). Ruff and Black passed for the changed
test and replay tool; pinned/checksummed actionlint passed for the workflow.
No production Python change was made, and no new full-suite result is claimed.

## Correct-PSK profile checkpoint — 2026-12-10

At `ab5f007`, both [ordinary CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/48504009986)
and [native CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/48503988927)
passed. The latter includes the newly wired production replay gate on all three
hosts. This is a new result; it does not rewrite the earlier idle-test failure.

The separate [correct-PSK hostile peer](../../native/profile-gate/README.md)
now checks missing, wrong and extra ALPN, and X25519-only/P-384-only proposals.
It derives its own imported credential after fresh synthetic PAKE; no production
key export or configurable production profile was added. Each negative attempt
requires independent Bob rejection, blocked subsequent I/O/restart and successful
controls before and after it. Client failure or timeout does not count as a pass.
Handles use RAII; explicit byte/iteration limits and a CTest timeout bound the gate.

The final local WSL build (GCC 13.3.0, Release, pinned BoringSSL `594a442`) passed
all 25 negative cases and 50 marker-exchanging controls. Final CTest time: 0.44
seconds. The source and production-export verifier passed for the newly built
library. Copied native blobs, production parameters, vault format and Watch files
remain unchanged. This tests a hostile peer that knows the pairing code, rather
than attributing no-PSK authentication failure to a forbidden profile setting.

The gate and export check are wired into the three-host workflow; remote results
for this new peer are pending. It is not a sanitizer or physical-device result.
T5 remains partial: valid-imported-PSK TLS 1.2, certificate fallback, PSK-only
exchange, resumption and early-data cases still need separate evidence. T6's full
MITM matrix and S4 actual Watch/receiver acceptance also remain open. No PQ
readiness, product release or publication is implied.

Additional checks: 65 native source/adapter regression tests passed (37.00
seconds); pytest reported an existing cache-directory permission warning, not a
test failure. Pinned/checksummed actionlint passed. No fresh full Python suite,
Windows/macOS build, sanitizer run or device test is claimed for this new peer.

## Credential-binding checkpoint — 2026-12-10

At `fc7c534`, [native CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/48513523560)
passed, including the correct-PSK profile gate and its production-export check on
Windows, Linux and macOS. The Linux sanitizer/upstream job also passed; that job
does not instrument the separate profile peer. These are host results, not
Android-product or physical-Watch acceptance.

[Ordinary CI attempt 1](https://github.com/wrogistefan/desktop-2fa/actions/runs/48513532308/attempts/1)
failed its final gate because macOS/Python 3.12 was cancelled without running any
steps. GitHub's annotations report that no hosted runner acquired the job after
multiple attempts and mention macOS arm64 capacity constraints. The other eight
regression jobs, both GUI jobs, quality, package and minimum-CLI checks passed.
Windows release-artifact generation was skipped. The failed/incomplete jobs were
rerun; attempt 2 is pending. No source fix or weakened CI gate was used to mask
the unavailable runner.

The separate hostile peer now also completes normal matching PAKE, then mutates
one Alice credential-construction input: importer session ID, A/B transcript
order, or external PSK identity's Watch ID. TLS version, group and ALPN remain
valid. These deliberately mismatched imported credentials are T6 binding tests,
not further correct-imported-PSK TLS profile tests. They exercise rejection when
a peer knows the synthetic pairing code but constructs a differently bound TLS
credential; they are not a complete network MITM implementation or proof.

Final local WSL CTest passed in 0.35 seconds: 25 existing profile rejections,
15 new credential-binding rejections and 80 successful marker controls. Each
negative requires Bob's own fatal handshake result and blocked subsequent
I/O/restart; peer failure or exhausted bounds cannot satisfy it. The source and
production-export verifier passed again. No production/native-imported source,
protocol, cryptographic parameters, Watch files or release configuration changed.
The existing three-host CI step will exercise these additional modes; their
remote results are pending. Full T5/T6 matrices and S4 remain open.

The 16 local Markdown file/heading targets in the changed documents were checked;
`git diff --check` passed. No Python or workflow files changed in this follow-up;
the previous 65-test regression result is not relabeled as a new run.

## Mandatory PSK-selection checkpoint — 2026-12-10

The [binding native run](https://github.com/wrogistefan/desktop-2fa/actions/runs/48517809010)
passed at `3b33091`, including all three hosts. The earlier ordinary run's
[second attempt](https://github.com/wrogistefan/desktop-2fa/actions/runs/48513532308/attempts/2)
also passed at `fc7c534`, resolving the unavailable-runner checkpoint without a
source change. The separate ordinary run at `3b33091` remains queued; these are
distinct commit/attempt results.

The hostile peer now reverses roles for one additional case: production
Alice/client must reject a ServerHello that does not select PSK. The peer runs
matching PAKE and generates a real TLS 1.3 response with the matching imported
credential. A bounded structural parser requires the original PSK-selection
extension, removes it and repairs its enclosing lengths. Only the resulting
plaintext ServerHello is delivered; encrypted records and Finished are withheld.
Thus a changed encrypted transcript cannot supply the expected rejection. The
production endpoint must itself fail, block subsequent I/O/restart and pass
unmodified reversed-role controls before and after the attempt.

The final local WSL CTest passed in 0.34 seconds: 25 profile, 15 binding and five
missing-selection rejections, plus 90 controls. The pinned-source/production-ABI
verifier passed. The new case is a narrow mandatory-PSK-selection check, not
certificate-chain validation, a full certificate fallback matrix, resumption,
early-data or PSK-only evidence. Those gates remain open, as do the full MITM
matrix and actual Watch acceptance. No production code, protocol, copied native
blob, Watch file or cryptographic parameter changed.

Feasibility review against the pinned source found that public imported-PSK
credentials are TLS 1.3-only and the client hardcodes the PSK-DHE exchange-mode
offer. An independent PSK-only offer needs a separately reviewed harness, not
a source-pin edit or a mutated ClientHello with an invalid binder counted as
correct-PSK evidence. The existing TLS 1.2 no-PSK probes retain their actual scope.

All 17 local Markdown targets/fragments in the changed documents and
`git diff --check` passed. No Python, workflow or packaging file changed;
no fresh Python-suite or new-peer sanitizer result is claimed.

## PR preparation — 2026-12-10

The subsequent [Kilo review dispositions](pr-176-review-dispositions.md) distinguish
the implemented PE-inspection correction from deferred coordinated native hardening.

Review branch: `feat/transfer-stabilization-review`, based on current main
`b5996c5`. The original `feat/transfer-stabilization-pq-plan` branch remains
unchanged at `00031c3`, preserving every historical CI reference above. Seven
transfer commits were replayed on main without the three already merged legal
commits. This reduces the review from 655 paths to 68 before this checkpoint.

Conflict resolution retains current Store onboarding and release history,
package version 1.1.1, the published dependency corrections and the complete
current legal inventory. The legal manifest additionally includes the two
transfer dependency notices and hashes the resulting requirements file.
Application transfer code, native code and tests match the original transfer
branch byte-for-byte; the inherited package-version correction and current
Windows dependency pins come from main. No Watch worktree was changed.

[Ordinary CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/48520555339)
passed at original head `00031c3`. The corresponding native run's first attempt
failed while downloading the Kotlin plugin BOM (Maven HTTP 429), before the
Linux peer build/test. Its second attempt is running; Windows/macOS and Linux
sanitizer/upstream results are retained separately. These original-branch
results are not relabeled as checks of the review branch. A fresh local full
Python suite is running; the review PR remains draft pending fresh checks,
review dispositions and the still-open acceptance gates.

## Remaining work in order

1. Preserve this local baseline and the unresolved physical/shared-core gates.
2. The owner supplied the Watch path; it contains the already committed PR #81
   fixes and unrelated local Gradle/IDE work. Follow the [native lifecycle
   import](native-lifecycle-update.md); do not change that user's worktree.
3. Complete forbidden-TLS and broader MITM/session-mixing checks; the existing
   completed-transcript replay slice now passes locally on Windows. Do not
   substitute successful handshakes or fake-controller tests for hostile-peer
   requirements, nor infer other platforms from this local result.
   The correct-PSK ALPN/group slice now passes locally as recorded above; review
   its remote results, then extend the remaining matrix with separately scoped
   evidence. Keep independent rejection/cleanup and successful matching controls;
   do not expose production key-export/configuration APIs.
4. Follow PQ1 feasibility research alongside these gates. A new profile remains a
   separate reviewed change, with no silent fallback and no public activation.
