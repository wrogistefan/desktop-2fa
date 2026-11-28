# Compatibility and verification plan

The original documentation checkpoint ran no protocol/native/device tests.
[The baseline](baseline.md) identifies its historical evidence; the current
[acceptance ledger](acceptance-ledger.md) records implemented host gates and
remaining requirements. Record future
results per exact commit/command/environment with PASS, FAIL or NOT RUN; prepared
tests and passing unrelated CI are not evidence of transfer readiness.

## Compatibility

Desktop retains storage/header/payload v1, Vault API, exception and CLI contracts,
path resolution and historical fixtures. No migration or backup replacement is
needed for this documentation or selected-account sender. A Watch v2 file is
still unsupported by Desktop; do not open it as a wire package or add a reader
merely to support transfer. Watch migration and encrypted v1 safety-copy recovery
are separate local actions, with their own older-reader limitations.

Desktop legacy data may be ineligible for transfer: nullable/empty account
labels, seven-digit codes, oversized periods/names/secrets, controls/overrides,
historical empty/Unicode-folded/noncanonical Base32. Report selected rows without
revealing their secrets, leave all source bytes unchanged and let the user
explicitly cancel/change the selection. Never substitute names or SHA1/6/30.
Valid key formatting may be canonicalized only in the outgoing copy after strict
decoding/trailing-bit checks. Do not change common storage validation to enforce
wire-only rules. The transfer layer must not write any Desktop vault at all.

## Automated layers

| Layer | Required cases / evidence |
| --- | --- |
| Contract and shared vectors | Verify imported hash and fixture origin/hash; execute Watch OFFER vectors, exact UTF-8 bytes/digest and same expected errors; add shared preflight/response vectors with provenance |
| Strict codec | 0/1/2048/2049 and 262144/262145 bounds; fragmentation/coalescing/truncation; no read-ahead loss into TLS; BOM/invalid UTF-8, duplicate/escaped keys, surrogates, bool/float/exponent/NaN, depth 8/9, unknown fields/directions, ID/Base64/Base32 canonical bits |
| Source mapping | 1/50/51 entries, preserved Unicode/byte limits, algorithms/digits/period/secret boundaries, duplicates, nullable/legacy exclusions; immutable source snapshots and no vault writes |
| Native/CFFI | Exact ABI/lengths/roles/contexts, leading zeros, K length 64, production key API absent, correct/wrong codes, altered points/IDs/importer, certificate/TLS1.2/ALPN/0-RTT/psk_ke refusal; no pre-auth account bytes |
| State machine | Exact ordering, unexpected/late messages, response partition/ID/digest checks, duplicate/missing IDs, original monotonic deadlines, 10s ping/30s review idle/15s other frame budget, five-minute review/15-minute session; slow-byte/write stalls |
| Retry/outcome | Loss before/mid OFFER, REVIEW, before/during/after save and before RESULT; RESUME full fresh TLS, serialized two attempts, STATUS saved/UNKNOWN/TX_CONFLICT/storage error; byte-identical resend, eviction, no blind CANCELLED retry |
| Cancellation/lifecycle | Local cancel before/after boundary, TOO_LATE + RESULT, Lock/quit/error/expiry during native/socket tasks, credential closure once, stale callbacks ignored, no packet-driven inactivity extension |
| Textual | Both sources, row/filter selection, eligibility, masked/cleared code, literal labels, async responsiveness, five-minute Lock while transfer pending, outcome wording and cleanup |
| Packaging | Clean pinned sources at configure/build, private exports and licenses, no test API, correct wheel tags/dependency loading, OpenSSL coexistence, install/run without compiler outside checkout, missing-native safe failure |
| Leakage | Synthetic log/exception/repr/working-file/keylog assertions; no secrets/code/URI/OFFER/password in diagnostics or captured UI; no source-file deletion or automatic plaintext persistence |

Use existing `.venv` from the repository root:

```powershell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m ruff check .
.venv/Scripts/python.exe -m black --check .
.venv/Scripts/python.exe -m mypy src
```

Choose focused tests for small code PRs, plus relevant quality checks. Changes
to vault/crypto/TOTP require the full suite. Workflow changes also require
`.venv/Scripts/python.exe scripts/check_workflows.py`. Documentation-only review
checks links/provenance and `git diff --check`; repository CI may run more.

## Platform and final gates

The actual Desktop CI declares Windows/macOS/Linux with Python 3.11/3.12/3.13.
Runtime metadata is >=3.11. Preserve all nine test combinations. Native host PoC
results from Watch cover Windows Server 2022 x64, macOS 15 arm64 and Linux host;
these do not define minimum supported desktop OS/architectures or compatible
wheel tags. Each shipped architecture/distribution requires a compiler-free
installation and runtime check; record libc/deployment target/CRT and Python/CFFI
versions. Do not declare x86/arm64 support from source portability alone.

Required final T0–T12 from v0.3 include upstream-fix review, sanitizer/upstream
tests, 1000 cross-language exchanges, adversarial cases, restart/retry, real
device/platform/networking and logs/lifecycle/packaging. Create a per-platform
ledger; a partial host PASS never passes the aggregate item. Watch receipt
atomicity, durable restart behavior and full receiver consent remain dependencies.

Physical Watch/paired apps remain **NOT RUN** in this code/CI task. Final prepared
environment must test Wi-Fi without Internet and powered-off phone, explicit
Wi-Fi Network routing, permissions for minSdk30/targetSdk37, multicast/manual
IPv4/firewalls/multiple interfaces/client isolation, lock/screen-off/process
death/storage interruption and STATUS. Measure 100 authentications with device
model/API and median/p95 (target p95 <=3s excluding code entry). Do not install
onto the personal Watch or use actual secrets here. A separate prepared-device
stage and security review of wrapper/SPAKE2/importer/TLS composition remain
conditions for real-secret acceptance; tests alone do not prove security.
