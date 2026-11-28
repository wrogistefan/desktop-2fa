# Transfer acceptance ledger

Checkpoint: 2026-11-28, Desktop PR #108 merged as `084d715`; Watch/core pin
`ff387fb6aaf3fa4316d4f10de3d0b6a24a7521d7`, BoringSSL
`594a44291086dcc7cef06cabec4c0b47afd674c0`. No Watch code/device was changed.
Rows refer to the exact T0–T12 requirements in the copied v0.3 contract, not the
Desktop roadmap task numbers. PARTIAL never means aggregate acceptance passed.

The final PR #108 head `9373205` passed
[ordinary CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/46180361353)
(all nine OS/Python jobs) and
[native CI](https://github.com/wrogistefan/desktop-2fa/actions/runs/46180361373)
(Windows Server 2022 x64, macOS 15 ARM64, Ubuntu 24.04 x64, Python 3.11, JDK17).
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
| T4 incorrect/tampered authentication | PARTIAL: real wrong-code/context/role cases fail; Python pre-auth application gates tested | All altered points/importer/sid/wid/PSK attacks, including real composed peer paths |
| T5 forbidden TLS modes | NOT RUN as a complete adversarial profile matrix; successful full TLS is not rejection evidence | Malicious certificate/TLS1.2/no-PSK/ALPN/0-RTT/psk_ke peers |
| T6 MITM/replay/mixing | PARTIAL: strict IDs, frozen bytes, generations and stale-callback tests | Real MITM proxy, replay and concurrent-session mixing campaign |
| T7 reconnect/restart | PARTIAL: real abrupt-disconnect fresh TLS, RESUME/STATUS/RESULT and unit retry policy | Graceful close_notify currently destroys credential; Watch JNI/product binding fixes and durable restart receiver gates |
| T8 attempts/expiry | PARTIAL: controlled monotonic session/review/code/frame/idle bounds and cancellation/late callbacks | Product Watch manual-attempt policy and complete paired state timing |
| T9 hostile framing/input | PARTIAL: strict JSON/UTF-8/Base32/Base64/length/depth/duplicate/fragments, native source and owner tests | Complete composed native-point and allocation/adversarial campaign |
| T10 platforms/install/device | PARTIAL: three-host source gates; optional installed-wheel gate prepared in T07 | Final installed-artifact evidence, supported libc/CRT/deployment/Python matrix, real Wear OS without phone/ADB/Internet |
| T11 save interruption | PARTIAL: Desktop validates receipts and preserves UNKNOWN, same-byte retry and untouched sources | Actual Watch consent/atomic storage/receipt restart, interruption during save and paired transactional retry |
| T12 packaging/logs/lifecycle | PARTIAL: production exports/notices, synthetic keylog/no-vault-I/O checks, joined teardown, both-source real native Textual flows | Final installed gates, adversarial leakage/composition review, release packaging decision and physical lifecycle acceptance |

The new [host-wheel checks](distribution.md) are prepared until a final-head
workflow passes; PR/issue results must identify that exact head/run. Linux tags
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

The native workflow now schedules five repetitions on each host. These additions
are prepared CI checks until an exact-head workflow passes. T3/T4/T6/T9 remain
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

## Separate prepared physical stage — NOT RUN

Use a dedicated synthetic vault/device and record model, API, app/core commits,
OS/architecture/libc-or-CRT/CFFI versions and network conditions. Verify Wi-Fi
without Internet and phone powered off, explicit Watch Network routing and
permissions, mDNS versus manual endpoint, firewalls, multiple interfaces/client
isolation, screen-off/lock, process death and interrupted storage. Measure 100
authentications (median/p95, p95 target <=3s excluding human code entry). Confirm
saved/unknown/status/retry behavior against durable receiver state.

The existing Watch receiver/consent/storage integration and three shared-core
issues (graceful-disconnect credential retention, JNI pending-write buffer
stability, missing product disconnect declaration) block this stage. They need
separate reviewed Watch changes and a coordinated unchanged source/pin import.
No personal Watch, real secrets or releases are authorized by this Desktop task.
The parent and T03/T05/T06/T07 acceptance remain open.
