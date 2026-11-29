# Experimental host wheels — T07

These are unreleased CI inspection artifacts, not approved releases or paired
acceptance. Ordinary builds retain the existing `py3-none-any` wheel without
native code. Missing native components disable transmission only.

The opt-in hook uses Hatch's
[build-data interface](https://hatch.pypa.io/1.16/plugins/build-hook/reference/)
and [wheel metadata](https://hatch.pypa.io/latest/plugins/builder/wheel/).
It never compiles, downloads or discovers libraries. In PowerShell:

```powershell
$env:D2FA_NATIVE_ARTIFACT = (Resolve-Path build/native-artifact).Path
try {
    .venv/Scripts/python.exe -m build --wheel --outdir build/native-wheel
} finally {
    Remove-Item Env:D2FA_NATIVE_ARTIFACT
}
```

The variable is a **build input only**, never a runtime search path. Supply only
a trusted production artifact containing exactly the library, `core.h`,
`source-manifest.json`, `DESKTOP-LICENSE`, `WATCH-LICENSE`, `BORINGSSL-LICENSE`.
Header, manifest and project licenses must equal repository copies. BoringSSL's
license has a SHA-256 pin for commit `594a44291086dcc7cef06cabec4c0b47afd674c0`
after CRLF-to-LF normalization only (checkout line endings differ on Windows).
The existing verifier checks source hashes and exactly eleven production exports,
rejecting test/JNI/dependency exports. Inspection needs developer tools;
installation/runtime do not. Editable native builds and checkouts containing an
installed `_native` directory are rejected. Sdists never acquire this binary.

Files go under `desktop_2fa/transfer/_native/`, with `Root-Is-Purelib: false`.
No vault/wire format, CLI or user-data migration changes. Installing an ordinary
wheel restores native absence without changing account files.

| CI host | Wheel tag | Scope |
| --- | --- | --- |
| Windows x64 | `py3-none-win_amd64` | Tested host architecture |
| macOS ARM64 | `py3-none-macosx_15_0_arm64` | Explicit 15.0 deployment target checked by `otool` |
| Linux x64 | `py3-none-linux_x86_64` | Host distribution; **not** manylinux/musllinux portability |

The C ABI has no CPython ABI dependency. Ordinary Python 3.11–3.13 tests remain;
installed-native tests initially use Python 3.11. Other combinations do not gain
support merely because pip accepts a tag. Other architectures, portable Linux
dependency auditing/repair, signing and publication remain separate gates.

CI builds pinned sources, stages only production artifacts, builds a wheel and
installs it with the transfer extra outside checkout in a fresh environment with
compiler variables disabled. Four synthetic helpers are copied there; isolated
Python checks loaded Desktop modules originate in the environment. Both-source
Textual tests use the real installed loader, actual PAKE/full TLS/OFFER/RESULT
and two import orders (stdlib SSL/cryptography first or native first), five runs
per source/order. Synthetic AES-GCM checks test coexistence before/after native
use. Vault I/O is forbidden. No personal devices or real Watch storage are used.

Checks detect packaging mistakes, not arbitrary binary provenance or compromise
of the build machine, artifact and metadata together. Only trusted reviewed
inputs are allowed; no signing, reproducibility or writable-install integrity
claim is made. Inspection artifacts expire after three days and never publish.
Installed checks passed on all three hosts at PR #109 head `f499f06` and PR #110
head `0c72182`; exact runs and the post-merge retry are recorded in the
[acceptance ledger](acceptance-ledger.md). These results qualify those tested
host/interpreter combinations only, not every platform accepted by a wheel tag.
T07 and paired acceptance remain open for adversarial/composition review,
shared-core/Watch corrections, receiver/consent/storage and physical T0–T12 gates.
