# GUI vault worker — #116, part 1

Integration review hardening: a Python exception while starting the worker now
releases its password reference, clears busy state and reports the existing
fixed unexpected-error identifier. Synthetic create/unlock regressions verify
that neither file access nor secret diagnostics occur and that retry succeeds.

This increment directly supports Desktop-2FA v1.0 create/unlock flows. It adds a
Qt background session adapter, not new cryptography or a storage format.
The current application window does not instantiate it yet; GUI forms and file
selection remain a separate increment pending maintainer decisions.

## Compatibility and boundaries

`app.vault_session.VaultSession` calls the existing `Vault.load` and `Vault.save`.
Creation always uses `overwrite=False`, including occupied or concurrently
created destinations. Read/authentication errors never fall back to creation.
The adapter accepts an explicit path and does not discover, migrate, remember
or open a default vault. CLI/Textual behavior and all crypto parameters, model
validation, size/type limits, revisions and publication guards are unchanged.
No migration or Watch standard update is required.

The caller must validate creation forms and apply the existing interactive
password policy before submitting work. The adapter enforces non-empty
passwords but does not replace that UI policy. It is not a user-facing API
for bypassing password confirmation or strength checks.

## Lifetime and failure behavior

- All KDF and file operations run in one owned `QThread` at a time. Session
  methods and result adoption run on the owning GUI thread.
- Passwords are operation-local. The worker releases its reference in `finally`;
  an unlocked session retains the decrypted `Vault`, not its password.
- Only fixed `VaultFailure` identifiers cross the error boundary. Raw exception
  messages, paths, credentials and decrypted fields are not logged or emitted.
- Lock/shutdown releases the session and increments a generation. Older worker
  results cannot unlock it again. The worker result is cleared on collection.
- Native KDF and filesystem calls cannot be forcibly cancelled. A create that
  is already running may still publish its requested new file after a lock or
  close request. This is not a rollback or deletion operation.
- A post-publication durability failure is classified separately as
  `UNCERTAIN_WRITE`. The caller must explain that the destination may exist
  and require a fresh read before retrying; it must not claim rollback.
- Before owner destruction or Qt exit, call `shutdown()`. If it returns False,
  defer close until `ready_to_close`. Completion joins thread teardown before
  allowing destruction. Do not terminate a worker or discard its owner early.

Python/Qt/OS copies cannot be guaranteed to be erased. This boundary does not
protect against a compromised host, malicious filesystem races outside the
existing Vault guarantees, forced process termination or filesystem failure.

## Verification and integration still needed

All tests use temporary directories and clearly synthetic passwords/files.
Regressions cover real create/unlock, wrong password, ciphertext manipulation,
invalid/unsupported/missing files, occupied destinations, pre-publication I/O
failure, post-publication uncertainty, late unlock/create after lock/shutdown,
event-loop responsiveness, fixed errors and password-reference release.

Local Windows/Python 3.13: 23 focused regressions passed. Ruff, targeted Black,
mypy and workflow lint passed. A full regression run has been started; its
result will be recorded separately, rather than inferred from focused tests.

Draft delivery: [PR #137](https://github.com/wrogistefan/desktop-2fa/pull/137),
stacked on #136. GUI checks passed on Windows/Python 3.11 and 3.13 for code
commit `33a6409`: [CI run](https://github.com/wrogistefan/desktop-2fa/actions/runs/47164397592).
This is not evidence that the full release gate or manual GUI acceptance passed.

Part 2 must integrate approved forms, password policy, manual/idle locking,
secret-field clearing, language switching, safe close deferral and actionable
localized errors. It must not expose an unlocked GUI without those protections.
Account mutations/export/backup remain separate tasks requiring their existing
per-operation authentication and stale-write protections. No networking, pairing
or transfer features are included.
