# GUI vault worker — #116, part 1

Integration review hardening: a Python exception while starting the worker now
releases its password reference, clears busy state and reports the existing
fixed unexpected-error identifier. Synthetic create/unlock regressions verify
that neither file access nor secret diagnostics occur and that retry succeeds.

This increment directly supports Desktop-2FA v1.0 create/unlock flows. It adds a
Qt background session adapter, not new cryptography or a storage format. Part 1
is delivered in #137. The next increment connects it to the approved create/open
forms and file-selection flow; see [GUI vault preview](design/gui-vault.md).

## Compatibility and boundaries

`app.vault_session.VaultSession` calls the existing `Vault.load` and `Vault.save`.
Creation always uses `overwrite=False`, including occupied or concurrently
created destinations. Read/authentication errors never fall back to creation.
The adapter accepts an explicit path and does not discover, migrate, remember
or open a default vault. CLI/Textual behavior and all crypto parameters, model
validation, size/type limits, revisions and publication guards are unchanged.
No migration or Watch standard update is required.

The desktop window validates non-empty matching new passwords and supplies a
creation-policy callback, executed in the worker. It uses the existing zxcvbn
score threshold of 3, explicit weak-password consent, and the existing
`~/.config/d2fa/config.toml` `security.reject_weak_passwords` setting. Consent
cannot override configured rejection. Malformed/unreadable settings fail closed.
The shared evaluator is unchanged; raw feedback is never displayed or logged.
The low-level session adapter is not a substitute for UI password validation.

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

Local Windows/Python 3.13: 23 focused adapter regressions passed. The integrated
forms increment passed all 107 focused GUI tests and a standard native full
run (1698 passed, 8 skipped). Ruff, targeted Black, mypy and workflow lint passed.
Exact evidence, earlier diagnostic failures and limitations are recorded in the
[GUI vault guide](design/gui-vault.md); these tests do not establish security.

Draft delivery: [PR #137](https://github.com/wrogistefan/desktop-2fa/pull/137),
stacked on #136. GUI checks passed on Windows/Python 3.11 and 3.13 for code
commit `33a6409`: [CI run](https://github.com/wrogistefan/desktop-2fa/actions/runs/47164397592).
This is not evidence that the full release gate or manual GUI acceptance passed.

The integrated preview masks password/repeat fields and clears both on submission
(including validation failure), Back, navigation away, lock and close. A language
change updates labels in place and preserves active input; it does not authenticate
the user or extend idle time. Explicit input updates a monotonic timer. Five
minutes without input locks the session, including invalidating active work.
Window close clears fields and waits for worker completion before destroying Qt
objects. Only fixed localized errors are shown. Selecting a file never unlocks
it automatically; startup never discovers or opens a default vault.

Remaining verification includes native accessibility, OS display scaling and
clean-machine acceptance; current tests do not establish security.
Manual account creation now follows those existing per-operation authentication
and stale-write protections; see [manual-account security review](design/gui-add-account.md#write-boundaries-and-threat-review).
Label editing and explicit selected-row deletion use the same authenticated-candidate
and encrypted-revision checks; see [their safety review](design/gui-edit-account.md#compatibility-and-write-safety-review).
Secret text and TOTP settings are retained exactly during label edits.
No networking, pairing
or transfer features are included.

Offline QR import reuses the authenticated add-account writer. Image processing,
resource limits, clipboard ownership and stale-worker handling are documented in
the [QR input safety review](design/gui-qr-import.md#input-and-secret-handling-review).

GUI encrypted backups and restore authenticate the source and use the existing
create-only atomic writer. They never replace an existing destination; restored
vaults require an explicit Open and password unlock. See the [backup/restore safety
review](design/gui-backup-restore.md#compatibility-and-threat-review).

## Consolidated desktop session review (#123)

The session/error review and regression map are maintained in
[GUI session boundaries](design/gui-session-errors.md). Worker-start failures for
explicit code copying and QR decoding release the pending code/image reference
and busy state, allowing an explicit retry. Clipboard image-read exceptions use
an existing fixed localized image-error message; raw exception details are never
displayed. This does not guarantee erasure of Python, Qt or operating-system
copies, cancellation of an already executing native call, or clipboard history.
