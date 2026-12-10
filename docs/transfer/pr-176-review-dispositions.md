# PR #176 — Kilo review dispositions

Review: 2026-12-10, baseline `78b4d29`. Kilo reported two suggestions and no
critical or warning findings. This is a review result, not a security audit.
Maintainer approval of the dispositions is still required before merge.

## Positive short SSL_write — deferred coordinated hardening

[Kilo finding](https://github.com/wrogistefan/desktop-2fa/pull/176#discussion_r4871725873)
identifies that `d2fa_tls_write` clears retained bytes after any positive result,
without separately checking that the count equals the pending length.

The exact pinned BoringSSL `594a442` header (`include/openssl/ssl.h`, SSL_write
contract at lines 325–328) specifies all-input success by default. Partial success
requires `SSL_MODE_ENABLE_PARTIAL_WRITE`. The imported core enables no such mode;
its TLS contexts are private. Therefore this review has not demonstrated a short
positive result in the current configuration. Existing pending-write/backpressure
checks do not simulate that hypothetical result and are not claimed to cover it.

Accept the suggested explicit full-count guard as future hardening, but defer
implementation to a coordinated Watch source correction and Desktop pin update.
`native/transfer/` must remain byte-identical to Watch commit `4b0d132`; changing
only Desktop or updating its manifest alone would violate the provenance gate.
The owner restricted the Watch checkout to read-only reference. No Watch or
imported native file was modified for this disposition.

The follow-up should fail closed on an unexpected positive count, invalidate
the retained credential, and add an explicit injected-short-result regression
beside existing full-write, WANT_WRITE/identical-retry and cleanup cases. Import
the resulting committed source and repeat native/JNI/production-ABI gates on all
hosts. This item is **not fixed** by the present PR follow-up and must remain
visible until that coordinated work is completed.

## PE export rejection — implemented

[Kilo finding](https://github.com/wrogistefan/desktop-2fa/pull/176#discussion_r4871725885)
identifies inconsistent exceptions for a missing PE export directory and
non-ASCII export names. Both inputs already failed closed, but their diagnostics
did not match the inspector's other `ValueError` rejections.

The inspector now explicitly rejects a missing directory and converts a name
decoding failure to a fixed `ValueError`, preserving exception chaining without
embedding an export name in the message. Wrong architecture, ordinal-only and
forwarded exports retain their existing checks. No supplied DLL is loaded.

Synthetic regressions cover missing directories, non-ASCII names and a valid
ASCII export. The negative tests require the exact `ValueError` type because
`UnicodeDecodeError` itself subclasses `ValueError`; a broad raises check would
not catch the old behavior.

Validation: 40 PE/native-source tests passed, one CMake-dependent source-guard
case skipped in this local invocation. Ruff and Black were checked for the two
changed Python files. Source/ABI behavior and algorithms are unchanged; no fresh
full-suite or native rebuild result is inferred from this tooling-only change.
