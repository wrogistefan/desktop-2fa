# Transfer acceptance ledger

Checkpoint: 2026-11-29, Desktop PR #110 merged as `f0ed635`; Watch/core pin
`ff387fb6aaf3fa4316d4f10de3d0b6a24a7521d7`, BoringSSL
`594a44291086dcc7cef06cabec4c0b47afd674c0`. No Watch code/device was changed.
Rows refer to the exact T0–T12 requirements in the copied v0.3 contract, not the
Desktop roadmap task numbers. PARTIAL never means aggregate acceptance passed.

Verified checkpoints (PR runs below identify the reviewed head, rather than the
later squash commit):

| Checkpoint | Reviewed head / merge | Passing evidence |
| --- | --- | --- |
| PR #109 host wheels | `f499f06` / `196e2be` | [Ordinary CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/46182726483), [native CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/46182726538): installed host wheels outside checkout, both OpenSSL import orders |
| PR #110 hostile authentication | `0c72182` / `f0ed635` | [Ordinary CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/46200310052), [native CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/46200310173): 13 hostile cases x 5 repetitions per host, existing installed-wheel and sanitizer gates |
| Post-merge main | `f0ed635` | [Ordinary CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/46201104299), [native CI attempt 2](https://github.com/wrogistefan/desktop-2fa/actions/runs/46201104215/attempts/2) |

Ordinary CI covers all nine OS/Python jobs. Native hosts are Windows Server 2022
x64, macOS 15 ARM64 and Ubuntu 24.04 x64, Python 3.11, JDK17. Post-merge native
attempt 1 failed while downloading the Kotlin Gradle dependency: Maven returned
HTTP 429 before native tests. Rerunning the failed Ubuntu job passed; the other
successful jobs were retained. This is not evidence of a product regression or
a change to Watch sources/pins.
Commands and exact dependency pins are in
[the workflow](../../.github/workflows/transfer-native.yml). Hosted-runner
toolchains/dependencies may change; this is a record of those runs, not a
reproducible-build or independent security-audit claim.

| Contract gate | Evidence and state | Remaining requirement |
| --- | --- | --- |
| T0 source/API/fix review | PARTIAL: source manifest, pinned Git blobs, build-time dirty-source guards and production ABI verified on three hosts | Independent upstream security-fix and composition review; coordinated shared-core corrections |
| T1 upstream/sanitizers | PASS for the pinned host checkpoint: enabled `crypto_test`/`ssl_test`, wrapper ASan/UBSan with leak detection on Linux | Repeat after every core/pin/toolchain change; no device-sanitizer claim |
| T2 1000 CFFI/JNI exchanges | PASS for the host PoC: 1000 per host, test-only K comparison, fresh IDs, full TLS and synthetic marker | Host PoC is not the Android product binding or physical receiver |
| T3 bytes/roles/zeros | PARTIAL: leading zeros and wrong-role/context cases in real gates, strict ASCII UI input | Complete UTF-8/NUL/context mutation matrix on both product endpoints |
| T4 incorrect/tampered authentication | PARTIAL: PR #110 real composed wrong-code/role/native-context, zero-point and altered-PAKE cases fail; Python pre-auth application gates tested | Complete altered-point/importer/PSK campaign; both product endpoints |
| T5 forbidden TLS modes | NOT RUN as a complete adversarial profile matrix; successful full TLS is not rejection evidence | Malicious certificate/TLS1.2/no-PSK/ALPN/0-RTT/psk_ke peers |
| T6 MITM/replay/mixing | PARTIAL: strict IDs, frozen bytes, generations and stale-callback tests | Real MITM proxy, replay and concurrent-session mixing campaign |
| T7 reconnect/restart | PARTIAL: real abrupt-disconnect fresh TLS, RESUME/STATUS/RESULT and unit retry policy | Graceful close_notify currently destroys credential; Watch JNI/product binding fixes and durable restart receiver gates |
| T8 attempts/expiry | PARTIAL: controlled monotonic session/review/code/frame/idle bounds and cancellation/late callbacks | Product Watch manual-attempt policy and complete paired state timing |
| T9 hostile framing/input | PARTIAL: strict JSON/UTF-8/Base32/Base64/length/depth/duplicate/fragments, PR #110 composed malformed-TLS/disconnect and owner-cleanup cases | Complete composed native-point and allocation/adversarial campaign |
| T10 platforms/install/device | PARTIAL: three-host source and outside-checkout installed-wheel gates passed at the checkpoints above | Supported libc/CRT/deployment/Python matrix beyond the tested hosts, portable Linux, real Wear OS without phone/ADB/Internet |
| T11 save interruption | PARTIAL: Desktop validates receipts and preserves UNKNOWN, same-byte retry and untouched sources | Actual Watch consent/atomic storage/receipt restart, interruption during save and paired transactional retry |
| T12 packaging/logs/lifecycle | PARTIAL: production exports/notices, synthetic keylog/no-vault-I/O checks, joined teardown, both-source installed native Textual flows and OpenSSL coexistence passed | Adversarial leakage/composition review, release packaging decision and physical lifecycle acceptance |

The [host-wheel checks](distribution.md) passed for the exact heads/runs above. Linux tags
are host-only, not manylinux/musllinux. macOS uses an explicit deployment target;
other architectures and interpreter combinations are not inferred from pip tags.

## T07 hostile authentication slice

`native/tools/check_adversarial.py` drives the production Desktop pairing owner
and real C ABI with synthetic loopback peers. Run from the repository root:

```powershell
.venv/Scripts/python.exe native/tools/check_adversarial.py --library build/t03-native-host/d2fa_transfer.dll --count 5
```

Select the actual host library path. The 13 cases cover foreign START/PAKE IDs,
foreign native sid/wid, wrong role/code, zero point, substitution of another
PAKE_A, altered PAKE_B, invalid TLS record and disconnect after PAKE_A/PAKE_B.
The substituted PAKE_A belongs to another newly generated context; this is not
replay of a captured completed session. Each case requires Desktop PairingError,
no returned authenticated owner, closed socket/native owners and cleared submitted
code buffers. Native/peer errors alone cannot pass the gate. A bounded Desktop
authentication timeout also counts as failure to authenticate; the gate does not
claim that every hostile point is rejected immediately by the crypto library.
Successful synthetic handshakes bracket each repetition to detect a broken
environment. No accounts, vaults or application payloads are involved.

The native workflow ran five repetitions on each host at PR #110 head `0c72182`
and post-merge main `f0ed635` (see the runs above). T3/T4/T6/T9 remain
PARTIAL: this is no complete malicious TLS profile, MITM proxy, concurrent-session
campaign, memory-erasure proof or independent cryptographic review. T5 and the
physical stage remain open. No shared core, protocol or vault format is changed.

Local Windows checkpoint (2026-11-28): 13 cases x 5 repetitions passed with the
existing `build/t03-native-host/d2fa_transfer.dll`; this is a local library run,
not a fresh build/provenance or installed-wheel result. Focused pairing/native/
protocol/transport pytest: 243 passed. Ruff, Black (`--workers 1`, 124 files),
`mypy src`, source-manifest verification and pinned actionlint passed. The
additional whole-suite pytest run was interrupted and has no aggregate result.
These local results do not establish macOS/Linux or physical Watch acceptance.

Follow-up local Windows run (2026-11-29): whole-suite pytest completed with
1590 passed, 8 skipped and one failure, `test_generator_publishes_complete_snapshot`.
The failure was `WinError 5` on a synthetic directory rename under the sandbox.
All three fixture-generator tests passed outside the sandbox (0.13s); no fixture
was regenerated or code changed to suppress the error. This is not an aggregate
local whole-suite pass. The nine hosted OS/Python jobs above passed independently.

Completed-transcript replay, concurrent-session mixing and additional hostile
TLS-profile tests are deferred outside the current validation scope.
No such acceptance is inferred from PR #110. Watch source, binding and pin
changes remain outside the authorized Desktop-only scope.

## Desktop-only follow-up — 2026-11-29

With no production or test code changes, the existing installation/availability
suite passed **18 tests**, followed by **38 headless source/UI tests**:

```powershell
.venv/Scripts/python.exe -m pytest -q tests/test_transfer_availability.py tests/test_transfer_wheel.py
.venv/Scripts/python.exe -m pytest -q tests/test_ui_transfer.py tests/test_ui_transfer_source.py
```

The UI suite uses a fake controller, not a cryptographic peer or Watch. It checks
native absence, the five-minute temporary-source input-idle boundary, lock/quit,
joined teardown and late callbacks without vault writes. These results do not
extend native, replay or physical-device acceptance.

An additional offline smoke built the ordinary `py3-none-any` wheel and installed
it with `pip --no-index --no-deps --target` into a temporary directory outside
checkout. Isolated Python loaded Desktop from that target, CLI version/help/add
help passed, and the installed loader rejected the absent native component.
This reused the existing virtual environment's dependencies; it was not a fresh
dependency-environment or compiler-free native-wheel qualification. No vault,
native handshake, external download or Watch change was involved.

## Local stabilization follow-up — 2026-12-09

The [local stabilization record](stabilization.md) records 444 focused regression
passes, real native simulator/expanded Qt checks, five completed-transcript
replay/concurrent-session campaigns and 13 hostile-authentication cases repeated
five times on Windows. The replay gate needed an expected TCP-reset cleanup fix;
its independent Desktop rejection checks remain intact. Historical deferred
statements above describe their original checkpoints. T6 remains PARTIAL: this
slice is not the complete MITM campaign or cross-platform/product acceptance.
No shared native source/pin or Watch code changed. The [PQ assessment](pq-transition.md)
is planning only and does not change the existing profile or its security claims.

Subsequent S2 work imports the already committed Watch #81 lifecycle fix and
adapts Desktop recoverable-close handling; see the [dated import record](native-lifecycle-update.md).
That record separates fresh Linux/WSL native checks from the preceding Windows
DLL checkpoint. It supersedes the earlier statement that these shared-core
fixes are absent from Watch, without claiming paired-device acceptance or
closing any T0–T12 gate based on source import alone.

## Separate prepared physical stage — NOT RUN

The [2026-12-10 host checkpoint](stabilization.md#host-checkpoint--2026-12-10)
adds passing three-host/JNI and Linux sanitizer/upstream evidence for source
`2236cde` / Watch pin `4b0d132`. Authenticated-close and no-PSK rejection gates
passed remotely; completed replay/session mixing and expanded Qt scenarios
passed locally on the new Windows CI DLL. The newly wired three-host replay
step has not run yet. Ordinary CI still has the recorded idle-test failure;
its deterministic test correction requires a new run. These results advance
T2/T5/T6/T7 evidence without completing their full product-endpoint matrices.

At that checkpoint, T5 still lacked correct-PSK forbidden groups/ALPN, PSK-only
exchange, resumption and early-data adversarial evidence. T6 still lacks the complete MITM campaign.
No physical Watch, product JNI pending-write stress or durable receiver result
is inferred from host success. The historical table above retains its original
checkpoint scope.

Use a dedicated synthetic vault/device and record model, API, app/core commits,
OS/architecture/libc-or-CRT/CFFI versions and network conditions. Verify Wi-Fi
without Internet and phone powered off, explicit Watch Network routing and
permissions, mDNS versus manual endpoint, firewalls, multiple interfaces/client
isolation, screen-off/lock, process death and interrupted storage. Measure 100
authentications (median/p95, p95 target <=3s excluding human code entry). Confirm
saved/unknown/status/retry behavior against durable receiver state.

At the original checkpoint, Watch receiver/consent/storage integration and three shared-core
issues (graceful-disconnect credential retention, JNI pending-write buffer
stability, missing product disconnect declaration) blocked this stage.
Watch #81 subsequently supplied the native corrections; the current local
[coordinated import](native-lifecycle-update.md) records Desktop changes and
remaining validation. It does not complete receiver or paired-device acceptance.
No personal Watch, real secrets or releases are authorized by this Desktop task.
The parent and T03/T05/T06/T07 acceptance remain open.

## Correct-PSK host follow-up — 2026-12-10

The [next checkpoint](stabilization.md#correct-psk-profile-checkpoint--2026-12-10)
records green ordinary/native CI at `ab5f007`, including three-host replay.
A separate local WSL production-ABI peer then passed 25 correct-PSK forbidden
ALPN/group attempts bracketed by 50 successful controls. Rejection must come
from Bob, not merely a failed client; follow-up I/O/restart must be blocked.
Pinned source and production exports were verified. The new gate is wired into
CI, with its own remote results pending; earlier host success does not include it.

This advances only the ALPN/group slice of T5. Valid-imported-PSK TLS 1.2,
certificate fallback, PSK-only exchange, resumption and early-data evidence remain
open, as do the full T6 MITM matrix and physical receiver acceptance. Do not
promote T5 or the historical T0–T12 table to PASS from this host slice.

## Credential-binding follow-up — 2026-12-10

The [next checkpoint](stabilization.md#credential-binding-checkpoint--2026-12-10)
records three-host success for the original correct-PSK gate at `fc7c534`.
Ordinary CI's unavailable macOS runner and pending retry are recorded separately.
Three new post-PAKE mutations (importer session ID, transcript order and PSK
identity) passed locally in five campaigns, with matching controls before and
after each attempt. The combined gate reports 25 profile and 15 binding rejections
plus 80 controls; pinned sources and production ABI remain verified.

The new binding cases deliberately change the imported credential, keeping the
TLS profile valid. They advance T6 evidence without closing its full MITM matrix
or counting as more correct-PSK T5 profile cases. Their remote CI result is
pending. No physical Watch, durable receiver or PQ result is inferred.

## Mandatory PSK-selection follow-up — 2026-12-10

The [next checkpoint](stabilization.md#mandatory-psk-selection-checkpoint--2026-12-10)
records passing three-host binding CI at `3b33091` and the successful ordinary
CI retry at `fc7c534`; ordinary CI at `3b33091` is separately queued.
The local gate adds five reversed-role attempts: production Alice rejects a
ServerHello with its PSK-selection extension removed. Only that plaintext
message is delivered, avoiding a false pass from changed encrypted transcripts.
Ten successful reversed-role controls bracket these attempts. The combined local
result is 45 rejections and 90 controls, with source/ABI verification passing.

This is partial T5 mandatory-selection evidence, not certificate-chain testing
or closure of the complete fallback/resumption/early-data/PSK-only requirements.
The public pinned client always offers PSK-DHE; extending that part of the matrix
requires a separate harness. The new missing-selection case awaits remote CI.
Historical T0–T12 results and physical-device gates retain their previous scope.
