# Coordinated native lifecycle import

Local checkpoint: 2026-12-09. No publication, push or Watch worktree modification.
See [stabilization](stabilization.md) and its historical Windows DLL results.

## Source and compatibility

The provided Watch checkout is at `cbaa778`, with local Gradle/IDE work left
untouched. Its already merged lifecycle correction is commit
`4b0d1326f1c84dc9a505e3da1a0a3ebe4ba08389` (PR #81).
Desktop imports exact Git blob bytes from a separate clean local checkout at
that commit, never uncommitted Watch files. Source manifest, verifier constant
and two native-workflow checkout pins move together from `ff387fb` to `4b0d132`.
The verifier compares all imported paths/hashes with those committed blobs.
BoringSSL remains `594a44291086dcc7cef06cabec4c0b47afd674c0`; the copied v0.3
contract retains its separate historical source pin.

The saved local `origin/main` ref is newer:
`7033b0874e7612ace9e3ef32b12ad0f4e2df32b3`. A Git comparison found no differences
under `native/transfer/` between that ref and the imported #81 commit. That ref
was inspected without fetching or changing the owner's branch. Android
transport/review work on the newer ref is not treated as absent merely because
the owner's main working tree is older; its integration/device gates still need
separate current verification.

The Watch correction supplies a stable bounded native pending-write buffer,
credential retention after authenticated close_notify, a product JNI disconnect
declaration and test drivers. Production C ABI signatures/exports, algorithms
and wire messages are unchanged. Test-only shutdown/backpressure/key exports
must never enter a product artifact. Existing native artifacts require rebuilding
and revalidation; old binaries are not relabeled with the new source pin.
No vault/KDF/TOTP parameter or format changes, data migration or reset.

Watch's `docs/testing/transfer-native-lifecycle-2026-11-30.md` records historical
checks, not results of this Desktop import or current paired-device acceptance.

## Adapter change and threat analysis

Previously every negative native I/O result destroyed the Python-owned handle,
including credentials retained by the corrected shared core after close_notify.

Desktop now probes the existing native disconnect operation only after an
actual `-1` read/write result in its authenticated state. Only exactly `1`
permits retention. Native authentication/record/profile failures destroy the
credential; disconnect then fails and Desktop closes the handle. FFI exceptions,
other negative values, handshake/feed/drain failures and invalid output sizes
remain terminal. A peer cannot claim recoverability through a JSON message.
The local provenance-checked native library remains a trusted boundary.

The internal `NativeDisconnected` subclass of `NativeError` represents retained
credentials with no usable channel. Stream classifies it as transport loss;
the existing controller retains responsibility for original deadlines, attempts,
lock/quit and resume. Queued old-channel operations also report channel loss;
read/write/drain remain forbidden until fresh full TLS completes. Repeated
controller disconnect is idempotent and does not disconnect twice natively.

No automatic PAKE retry, extra code attempt, extended lifetime, profile fallback,
unauthenticated resume or public Vault/CLI contract change. Existing NativeError
consumers still catch the subclass; Stream deliberately distinguishes it.
Credential retention says nothing about saving: OFFLINE/STATUS/identical-retry
and UNKNOWN outcome semantics remain unchanged.

## Verification gates

- Exact source-blob/hash verification and production export checks.
- Unit regressions for retention/fatal failure, pending buffers, FFI exceptions,
  invalid returns, forbidden I/O and required fresh TLS.
- Stream classification and existing session deadline/fatal-race regressions.
- Fresh native CTest and CFFI checks using the imported source.
- Full Python suite and quality checks, distinct from historical DLL results.

`native/tools/check_close_notify.py --test-library <test-build-library>` uses
the non-shipping shutdown driver to generate real authenticated close_notify.
It requires retention, forbidden old-channel I/O, fresh TLS without another PAKE
and a synthetic marker exchange; a subsequent damaged TLS record must be fatal.
It never uses the full-key test API. Keep this test build separate from shipping
artifacts. Results are appended only after commands finish.

## Executed local checks

- Clean imported Watch checkout and byte-for-byte Git blob verification: PASS.
- Focused Windows tests: 140 passed, 1 skipped in 28.92 s. The skipped CMake
  source-tamper guard was rerun with the installed Android SDK CMake on PATH:
  1 passed in 6.48 s. These slices do not replace the full-suite run.
- Fresh WSL Clang 18.1.3 Release build using pinned clean BoringSSL:
  CTest 1/1 passed in 5.76 s (test body 5.23 s), including the imported
  native pending-write and authenticated-close regressions.
- New CFFI close_notify/fresh-TLS/damaged-record gate: 10 repetitions passed
  with Python 3.12.3/CFFI 2.0.0 in WSL. Test-only library SHA256:
  `644ca4cde27ad04cf3684b8723d15549c338e5978234e8f2a7d29668086f9012`.
  The first launch used an assumed venv path that did not exist; the successful
  run used the existing target-directory dependencies through PYTHONPATH.
- After the test run, the test library was preserved separately under
  `build/native-lifecycle-artifacts/test/`; the build was reconfigured with
  `D2FA_TEST_API=OFF`, `D2FA_JNI=OFF` and the shared library rebuilt. Production
  export guard passed with exactly the eleven allowed C ABI symbols.
  Production-export library SHA256:
  `cfcf4575a54d291458098b593a004c10939c107fed197cfbe94045d93f77f44e`.
- Real CFFI adapter gate against that rebuilt library: 1000 synthetic exchanges
  passed, including fresh-TLS reconnects, wrong-code/context/role rejections and
  the absent-keylog guard. JNI peer mode was not used in this current run.
- Ruff and mypy passed (75 source files); Black passed (198 files).
  Checksum-verified pinned actionlint passed. The full Windows Python suite was
  started with unique repository-local basetemp, cache disabled and JUnit output
  under `build/lifecycle-full-310beed59199478695c3fde4343e58cd/`; its final
  result is recorded below.
- A separate `tests/test_dev_tools.py` diagnostic run reproduced the known
  sandbox Git Bash mkdir permission error: 1 failed, 4 passed, 1 skipped.
  The same module in a fresh synthetic directory outside the sandbox passed:
  5 passed, 1 skipped, 6.93 s. No dev-reset code or test assertion changed.

Full Windows Python regression finished: **2220 passed, 10 skipped, 1 failed**,
one existing zxcvbn deprecation warning, 1215.88 s. JUnit confirms 2231 cases,
one failure, zero errors and ten skips. The only failure is
`test_reset_preserves_user_data_and_only_installs_in_project_environment[False]`,
with the same Git Bash mkdir permission error described above. All other
collected tests, including vault/crypto/TOTP and transfer tests, passed in this
run. The separate outside-sandbox module pass does not relabel the aggregate
run as entirely green. No timeout, storage/KDF setting or assertion was relaxed.

The fresh native host was Linux x86_64 under WSL, glibc 2.39, CMake 3.28.3 and
Clang 18.1.3. Local Markdown target checks and `git diff --check` passed; Git
reports existing CRLF-to-LF notices for two Python tools, not whitespace errors.

The native build path retains its original `native-lifecycle-test` name, but
the final CMake cache is test API OFF. The archived test library remains
explicitly non-shipping. No Windows DLL/Android ABI rebuild, fresh JNI peer,
sanitizer or upstream BoringSSL test-suite result is claimed for this checkpoint.

Watch transport/receiver and physical paired acceptance remain open. No Android
APK or personal Watch is installed by this task. Other platforms and missing
hardware evidence remain NOT RUN; tests are not a security audit.

Subsequent remote evidence at `2236cde`: the three-host native workflow and
Linux sanitizer/upstream job passed, including the Kotlin host PoC and new
authenticated-close gate. See the [2026-12-10 checkpoint](stabilization.md#host-checkpoint--2026-12-10)
for exact run links, the fresh Windows artifact hash, local replay/Qt checks and
the separate ordinary-CI failure. This supersedes the earlier lack of a fresh
remote host/JNI/sanitizer result; it does not change the original local-run
scope or establish Android-product/device acceptance.
