# Shared transfer native source boundary (T02)

The native source boundary below remains pinned. Current repository builds
have CFFI/session owners and opt-in Textual and Qt configurators. Source/pure
installations without the private component refuse transfer while preserving
ordinary vault/TOTP operation. Windows builds can explicitly include a reviewed
production artifact. See the [current Desktop developer guide](../docs/transfer/developer-guide.md)
for Qt, synthetic receiver and packaged-payload checks, and the
[acceptance ledger](../docs/transfer/acceptance-ledger.md) for historical native
and remaining paired/security gates. No release or physical Watch acceptance
is implied by a local build.

`transfer/` and `legal/WATCH-LICENSE` are unchanged source bytes from Watch
commit `4b0d1326f1c84dc9a505e3da1a0a3ebe4ba08389` (the committed Watch
lifecycle fix, imported unchanged locally). The machine-readable
[source manifest](source-manifest.json) records each upstream path and SHA-256.
Git attributes preserve bytes. The shared code uses BoringSSL exactly at
`594a44291086dcc7cef06cabec4c0b47afd674c0`, original SPAKE2 + RFC9258 importer +
TLS1.3 profile `D2FA-SPAKE2-BSSL1`. No cryptographic algorithm/parameter changes
are made. Do not substitute system OpenSSL/BoringSSL or a moving upstream branch.

CI also checks out Watch at that exact commit, requires its clean HEAD, and
compares each imported file and recorded source path with its original Git blob.
Changing a local source and its manifest hash together therefore fails that
provenance gate. `--watch-source C:/path/to/clean/pinned-watch` enables the same
developer check without a network request; local hash-only checks establish
consistency with the reviewed manifest, not independent upstream attestation.

## Developer build and checks

Use a trusted clean BoringSSL checkout at the pin, CMake >=3.22, C/C++17 compiler
and the host toolchain. Windows CI uses VS2022 x64/NASM2.16.03, macOS CI uses
macOS15 arm64, Linux CI uses Ubuntu24.04. These are test hosts, not product
minimum-OS/architecture promises. Run from the repository root:

```powershell
.venv/Scripts/python.exe native/tools/verify.py
cmake -S native/transfer -B build/native -DD2FA_BORINGSSL_SOURCE=C:/path/to/pinned-source -DD2FA_TEST_API=OFF -DD2FA_JNI=OFF
cmake --build build/native --config Release --target d2fa_transfer --parallel 2
.venv/Scripts/python.exe native/tools/verify.py --library build/native/Release/d2fa_transfer.dll
```

Choose the generator/library path for the actual host. Unix single-config builds
produce `build/native/libd2fa_transfer.so` or `.dylib`. Use `D2FA_TEST_API=ON`
only in a separate nonshipping test build, build `d2fa_core_test`, then run
CTest. The imported shell helpers also enable the test API and are not product
build commands. Never ship their output. Production exports must equal the
eleven C ABI functions, with no full-key, JNI or dependency exports for this
Desktop configuration. JNI remains in the shared sources for T03 interoperability
but is disabled here. Preserve `core.h` signatures and serialized handle use;
source or ABI updates require both repositories' review and repeated gates.

CMake checks BoringSSL HEAD and clean tracked/staged/nonignored-untracked state
at configuration and on every dependency/core build. Source/toolchain trust is
still required; this does not defend against a compromised Git/compiler/OS or
concurrent tampering. SHA-256/pins establish integrity/provenance, not security.
Private static linking and hidden exports avoid dependence on Python's OpenSSL.
Track upstream fixes; the current pin's newer-security-fix assessment remains
open and no vulnerability-free claim is made.

The developer verifier trusts the installed `nm`, Visual Studio `vswhere` and
`dumpbin` executables and their PATH/ProgramFiles location. It does not sandbox
a malicious SDK/toolchain. Every subprocess uses an argv list with `shell=False`,
and the binary path is absolute so it cannot become a tool option. Synthetic
tests preserve spaces and shell metacharacters as one argument on all three
platform adapters. Audited subprocess sites have rule-specific Opengrep
false-positive annotations; no scanner or repository-wide rule is disabled.
The Git blob reader uses the same shell-free argv boundary. New-workflow actions
use full commits and test requirements use exact versions plus wheel SHA-256;
review updates explicitly. This does not pin the entire hosted runner image or
claim complete reproducibility of arbitrary future toolchains.

## Licensing, artifacts and lifecycle

The wrapper is covered by its imported Watch project license and the Desktop
project license. BoringSSL retains its own upstream license. Developer artifacts
must include `core.h`, the non-test binary, both project notices and the exact
pinned BoringSSL LICENSE. Never upload test-key binaries, runtime data or dumps.
No release/PyPI publication is part of this task.

Handles are process-local and serialized. The CFFI owner/caller must close every
handle on termination, retain only native imported credentials for authenticated
reconnect within original session limits, and reject application I/O until full
TLS/profile verification. The native context clears controlled buffers where
possible; Python/JVM/library/OS copies cannot be guaranteed erased. No key-log
callback or SSLKEYLOGFILE handling is added.

The imported product Android Kotlin binding currently omits a `disconnect`
declaration although `jni.cc` exports it and the C ABI implements credential
retention. This is a concrete Watch receiver/reconnect dependency for a separate
Watch PR. It does not affect the Desktop C ABI or justify modifying the imported
copy here. Do not claim paired reconnect acceptance until the Watch caller is
connected and tested. The Desktop task does not authorize Watch code edits.

## Evidence boundaries

The new workflow builds/test-checks Windows/macOS/Linux and runs enabled upstream
tests plus wrapper ASan/UBSan on Linux. Until actual runs pass these are prepared
checks, not evidence. Watch historical host results are recorded separately in
[the Desktop baseline](../docs/transfer/baseline.md). All T0–T12 aggregate gates,
adversarial composition/security-fix review, CFFI/JNI/device/paired operation and
final packaging/real-secret acceptance remain open. No physical test or personal
vault/device access is performed here.

To update: compare reviewed pinned Watch files against the manifest, coordinate
any core change in a separate Watch PR, import complete unchanged files at its
new commit, update hashes/attributes/notices together and rerun source/ABI,
sanitizer/upstream and all affected host interoperability gates. Copies do not
synchronize automatically; never patch PAKE/TLS locally to make a test pass.

### Local checkpoint — 2026-11-28

The existing repository virtual environment ran `native/tools/verify.py`: PASS.
Focused `tests/test_transfer_native_source.py` passed **21 tests**, including the
actual CMake 3.22.1/Git guard against clean, staged, unstaged, untracked and
wrong-revision synthetic checkouts. CMake came from the existing local SDK;
no SDK/application install or actual BoringSSL build was performed. Ruff and
Black passed for the two new Python files, `git diff --check` passed, and
`scripts/check_workflows.py` passed pinned/checksummed actionlint.

The initial batch formatting command did not terminate after formatting and
was cancelled; it is not a successful whole-tree check. Explicit no-cache Black
verification of both files passed afterward. One test setup could not access
the existing shared pytest temp directory; another needed a parent directory.
Using a fresh checked temporary path under this worktree's ignored build
directory resolved setup; the 21-case run above includes the actual guard.
No passing native compile/sanitizer/host result is claimed until CI executes it.

### Review follow-up

At head `bf61dec`, [native run 46109635086](https://github.com/wrogistefan/desktop-2fa/actions/runs/46109635086)
passed all three host builds, CTest, exact production exports, notices and the
real build-time dirty-source guard. Linux sanitizers/upstream and final follow-up
CI remain separate required results. The older `2a1ff7a` run was cancelled after
integration of T01, not counted as a pass.

Review adds direct clean pinned Watch Git-blob/path comparison, negative tests
for file/manifest corruption (including editing both), explicit action SHAs and
hashed pytest dependencies. The fixture's original CMake bytes are compared as
raw bytes; `-text` already preserves them in Windows checkouts. Synthetic
provenance tests initially hit Git `show` filename/revision ambiguity under deep
Windows temporary paths; using `cat-file blob` reads the object directly and
avoids that ambiguity. These tests never change the real Watch checkout.
Subprocess calls are shell-free with argument-preservation regressions; only
specific audit rules at the reviewed calls are annotated. The Android Kotlin
disconnect declaration stays a separate Watch dependency as described above.

## Python adapter

The experimental [CFFI owner and verification guide](adapter.md) describes
explicit developer loading, bounded I/O and the remaining T03 acceptance gates.

## Correct-PSK hostile profile peer

The separate [TLS profile gate](profile-gate/README.md) pairs a synthetic Alice
with the production Desktop C ABI and checks forbidden ALPN/group proposals.
It does not modify the imported core or expose production keys. Consult the
[stabilization ledger](../docs/transfer/stabilization.md) for executed results
and the remaining forbidden-TLS and physical-device gates.
