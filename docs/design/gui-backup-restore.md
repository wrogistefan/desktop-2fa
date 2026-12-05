# GUI encrypted backups and restore — issue #121

Status: create-only export/restore policy and the Backups layout approved by the
maintainer on 2026-12-05. Branch: `feat/gui-backup-restore`. One cohesive PR for #121;
final automated and Windows-without-Python acceptance evidence is tracked there.

## Release contribution and approved interaction

Completes the v1.0 encrypted backup/export and restore workflows. In **Backups**,
choose **Export backup** for an unlocked vault or **Restore backup** even while
locked. Use native dialogs to select source/destination paths, a masked password
and explicit Export/Restore or Cancel. New suffixless destinations get `.d2fa`;
explicit extensions and existing legacy backup filenames remain usable.

Both operations create a new encrypted file and keep the source password. Existing
destinations, source aliases and symbolic-link destinations are refused. There is
no overwrite, account merge, password change or automatic migration. After restore,
**Open restored vault** explicitly switches to the normal password-unlock screen.
It does not automatically unlock or replace the previous vault on disk.

Preserve the approved sidebar, dark palette, blue actions, spacing and five live
languages. No new icons. Watch, transfer, synchronization and networking are future
work outside this PR. Installer and release-wide acceptance remain separate issues.

## Repository analysis and dependency order

CLI and Textual already load and re-encrypt authenticated vault data for backup.
Their prompting, printing and overwrite contracts are not appropriate for direct
GUI reuse. Reuse the underlying `Vault.load` and `Vault.save(overwrite=False)`
without changing Vault, crypto, KDF, TOTP, CLI/Textual or historical fixtures.

1. Add a GUI-local authenticated copy helper and extend the existing background
   session with export/restore operations, preserving the current open snapshot.
2. Add the approved Backups forms and native dialogs, explicit open-after-restore,
   lifecycle invalidation and fixed errors.
3. Translate EN/PL/DE/IT/JA and update end-user recovery instructions.
4. Verify round trips, errors, races and lifecycle; build a standalone preview and
   obtain maintainer acceptance before merge.

## Compatibility and threat review

Export loads a fresh authenticated source and compares its encrypted revision to
the displayed vault before saving. A stale displayed snapshot is refused. The
backup captures the authenticated snapshot read at that point; later edits by
other processes are not synchronized into it. Restore independently authenticates
the selected backup and keeps any unrelated open session until explicit Open.

Both operations call the existing atomic create-only writer. Even if another
process creates the destination during encryption, it cannot be overwritten.
Reject occupied files, directories, dangling links and source aliases. No manual
copy of ciphertext, plaintext export or weaker encryption is introduced: the new
file is re-encrypted with fresh salt/nonce by the existing writer, using the same
password and existing supported format. Unsupported input remains unsupported.

Wrong password, corruption, occupied destination and known pre-publication I/O
failure leave existing files intact. If publication succeeded but durable completion
is uncertain, report that the new destination may exist; do not claim rollback or
replace it on retry. The source remains intact. Export source conflicts or invalid
source data discard the stale open session; independent restore failures do not.

Passwords are cleared on submission, cancellation, navigation, lock and close.
Opening a file dialog and then locking cannot accept a late selection. Idle lock
also clears a restore form when there is no unlocked vault. Lock/close invalidates
late worker results and cannot automatically reopen a restored vault, but a save
already running can still create the requested new file. Close joins the existing
worker before owner destruction. Python does not guarantee erasure of memory copies.

No raw exception, password, code or decrypted entry is logged or sent in Qt signals.
File paths are displayed as plain text in the local form. Backups protect against
loss only if users keep accessible copies and know their password; they do not
recover a forgotten password or replace service recovery codes. Filesystem/device
durability and hostile host limitations remain those of the existing Vault writer.

## Verification

Use synthetic accounts, public RFC test key material and temporary directories.
Test round-trip models/TOTP settings/passwords, wrong password, damaged/unsupported
source, absent/directory source, aliases, occupied/racing target, failed and uncertain
write, stale export, cancellation, idle lock, language changes, keyboard activation,
late worker completion and explicit unlock after restore. A host that lacks symbolic
link privileges may skip that case; report it rather than claiming it passed.

Run the existing GUI/session regressions, full local regression and quality checks.
Capture native Windows forms with synthetic in-memory accounts and temporary GUI
preferences, then validate the standalone folder on Windows without Python. Exact
results, artifact provenance and remaining manual checks belong in the PR/issue.

## Native Windows previews

Captured at 1100×740 with temporary GUI preferences, synthetic display paths and
in-memory test accounts. The success state is a synthetic illustration, not a
claim of a real user's recovery operation.

![Export an encrypted backup](gui-backup-export-pl.png)

![Restore to a new file while locked](gui-backup-restore-pl.png)

![Explicitly open the restored vault](gui-backup-success-pl.png)
