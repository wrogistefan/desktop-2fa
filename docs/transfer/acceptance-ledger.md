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
