# GUI account editing and deletion — issue #119

Status: label-only editing and the proposed Edit/Delete layout approved by the
maintainer on 2026-12-04; implemented, final delivery/acceptance tracked in #119.
Branch: `feat/gui-edit-account`. One cohesive PR for issue #119.

## Release contribution

Completes the Windows v1.0 account-management workflow after manual creation.
Watch, pairing, transfer, synchronization and networking remain future work.
No vault-format, crypto, KDF or public Vault/CLI contract changes are planned.

## Approved scope and layout

Edit service and account name independently, retaining the exact stored secret,
algorithm, digits and period. Textual Edit/Delete actions are attached to each row.
The main-area edit form requires the vault password and Save/Cancel. Deletion has
its own screen with the selected service, account name, entry number, permanent
local-removal warning, vault password and Delete account/Cancel. Password Enter
alone does not delete; keyboard users activate the explicit Delete account button.
Approved colors, spacing, five-language live translation and 50-row paging remain.
No new icons or visual system are introduced.

## Repository analysis and compatibility

`Vault.rename_entry` intentionally changes both name and issuer for CLI compatibility;
its behavior must remain unchanged. Textual uses that legacy rename contract.
The GUI needs independent fields and exact selected-row identity, including legacy
rows with duplicate labels or names. Reuse the background authenticated candidate
and encrypted-revision checks from manual account creation, then apply the selected
operation to that candidate before the existing revision-aware atomic save.

The GUI must not choose an entry by the first matching display name. Capture the
selected index and session context, reject stale row callbacks, authenticate and
compare the encrypted revision before using the index. Retain the displayed snapshot
on authentication/validation/duplicate or known pre-publication I/O failures. Clear
and require unlock on conflicts, damaged/missing data or uncertain publication.

Cancel before submission makes no write. During work, prevent duplicate submissions;
lock/close rejects late UI results, while an already-started save may finish on disk.
Retain existing close/thread ownership and credential-reference limitations.

## Dependency order

1. Editing-scope and layout decisions approved.
2. Add validated selected-entry operations within the GUI layer; preserve core and CLI
   APIs. Test collisions and exact parameter/secret preservation for the approved scope.
3. Extend the existing background worker/session with edit/delete and safe failure
   handling; authenticate every save and retain encrypted revision checks.
4. Wire approved row actions and main-area forms with explicit deletion confirmation,
   lifecycle cleanup, keyboard activation, live translations and correct paging.
5. Update all five TS/QM catalogs, user guide, security notes, changelog and roadmap.
6. Run targeted failure/lifecycle/selection regressions and full regression for write
   integration; Ruff, Black, mypy and normal scoped CI. Build a Windows preview for
   maintainer verification and record actual evidence in the single delivery PR.

## Required verification

Selected-row editing/deletion with duplicate labels, pagination/search and stale
callbacks; invalid input and occupied destination names; wrong/empty passwords;
external file changes before authentication and before publication; I/O failures and
uncertain publication; cancellation, lock/close during work and failed worker startup;
secret/TOTP parameter preservation for label-only edits; unchanged CLI rename behavior;
all five translations and a Windows-without-Python smoke test on synthetic data.

Expanded local GUI integration: 163 passed, including all 31 new selected-account
cases. Ruff, tracked-file Black (156 files), mypy (66 source files), actionlint
and diff checks passed. Full regression and final maintainer acceptance are recorded
in the delivery PR linked from #119. Only synthetic temporary vaults are used.


## Compatibility and write-safety review

The GUI applies changes to a freshly authenticated candidate with the same encrypted
revision as the unlocked snapshot. Label edits change only issuer/account_name;
secret text and TOTP settings are retained exactly, including historical records.
New names must not collide with another entry. An unchanged legacy duplicate name
may be retained when correcting only its service; deletion always targets the exact
selected index, not a name lookup. Existing CLI rename semantics remain unchanged.

Failed authentication, validation and known pre-publication I/O failures preserve
the displayed snapshot. A conflict, missing/damaged file or uncertain publication
clears the session and requires explicit unlock. An already-started write cannot be
cancelled by lock/close; late results are discarded and thread completion is awaited.
Python and Qt cannot guarantee erasure of credential copies from memory.


## Native Windows previews

Captured with the Windows Qt platform at 1100×740, using a hidden widget, temporary
GUI preferences and synthetic in-memory accounts with a public RFC key. Screenshots
were visually inspected; they do not establish native accessibility or scaling
acceptance and do not replace the standalone maintainer test.

![Account row actions](gui-account-accounts-pl.png)
![Independent label editing](gui-account-edit-pl.png)
![Explicit deletion confirmation](gui-account-delete-pl.png)


## Windows artifact evidence

Complete preview ZIP: `dist/gui-edit-account/Desktop2FA-EditAccount-win11-x64.zip`
(58,085,629 bytes), containing the application folder and Polish `TEST-PL.txt`.

- ZIP SHA-256: `9be34204bf425268f7a1d0370a1bca1d3264c1b79be37e4a67e32051e17aa63b`.
- EXE SHA-256: `1d3a90a0246930c693643949e526cf84334197a2e0e0bd031c3edab358be9a97`.
- Native frozen startup and normal close passed (exit 0).
- All ten packaged TS/QM files match this checkout; all 31 application modules
  originate in this checkout, including the selected-account operations/forms.
- The EXE startup smoke does not establish edit/delete acceptance on a clean host;
  that report is tracked in the delivery PR. This is not the final installer.
