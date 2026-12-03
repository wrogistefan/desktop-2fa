# GUI account list — #117

Direct v1.0 contribution: view and search accounts, read current TOTP codes and
copy a selected code without using a terminal. Based on `feat/gui-vault-forms`.
Watch, transfer, pairing and network work remain deferred.

## Approved scope and current status

The maintainer approved search above the list, service/account labels on the
left, and code, validity countdown and explicit Copy on the right. Locking
removes the codes. Existing approved palette, sidebar and typography are reused;
no new icon system is introduced.

**Draft limitation:** rendering currently has a 50-row page bound. Search covers
the entire vault. Visible page navigation awaits the maintainer's decision;
without that decision this draft is not accepted for large vaults and #117
must remain open. The internal paging method is tested but has no user-facing
controls yet.

Native [Polish preview](gui-accounts-pl.png) uses public RFC test material and
synthetic service/account names. Source captures in all five languages had no
horizontal overflow at the minimum 800 × 560 window size. This does not establish
manual visual, screen-reader or high-DPI acceptance.

## Behavior and compatibility

- Search uses service and account names, never secrets. Names are plain text;
  control characters are shown as escapes and long labels are bounded.
- Original entry indices distinguish duplicate names. No name-based lookup
  silently selects another entry; duplicate labels include the entry number.
- Codes use the unchanged generator and each entry's algorithm, digits and
  period. Every refresh uses one timestamp; Copy regenerates at click time.
  Unsupported legacy secrets show a fixed error without rewriting the entry.
- UI refresh runs every 250 ms only while unlocked. Lock, session replacement,
  search changes and shutdown invalidate pending row callbacks and copy status.
- Copy runs in a worker; only explicit activation writes to the clipboard.
  Closing waits for an active worker instead of destroying its QThread.
  Platform exceptions never appear in UI or logs.
- No changes to crypto, Argon2id, AES-GCM, vault format, storage, migration, CLI
  selection rules or existing TOTP implementation. This screen does not save.

## Clipboard and memory limits

Copying deliberately exposes a short-lived code to the system clipboard. Other
applications and Windows clipboard history may retain it. Locking clears GUI
rows, but does not erase the clipboard or its history. Cancellation can skip a
copy before its platform call starts; it cannot undo an already active call.
Late completion cannot repopulate locked rows or report success for a newer
session. The worker releases its code reference on completion; Python cannot
guarantee zeroization of strings or removal of operating-system copies.

## Verification

Local Windows/Python 3.13: 155 tests passed across the GUI CI set, including 48
new tests. The new tests use synthetic vault models, controlled time and stub
clipboard functions: public RFC 6238 vectors; SHA1/SHA256/SHA512; 6/7/8 digits;
30/45/60-second periods; boundaries; duplicate names; global search; invalid
legacy entries; copy errors; stale callbacks; lock, close and clock changes.
Return, keypad Enter and Space activate the focused Copy button.
One existing zxcvbn deprecation warning remains.

During development, repeated test windows initially caused a Windows Qt access
violation. Explicit deferred deletion in fixture cleanup fixed the repeatable
failure; the integrated GUI set subsequently passed. No change to a security
primitive was made to resolve it.

Ruff, targeted Black, mypy and `git diff --check` passed. The full baseline regression result belongs to #138
(1698 passed, 8 skipped); it is not claimed as a new run for this branch.

Build the development preview from the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_gui_vault.ps1 -Preview Accounts
```

Output: `dist/gui-accounts/Desktop2FA-Accounts/Desktop2FA-Accounts.exe`.
Keep the entire output folder together. This is a development preview, without
an installer or final icon/version metadata. The frozen EXE created its window
and closed normally with exit code 0 in a native Windows smoke check. Actual
frozen code display/copy, clean Windows, accessibility and final visual acceptance
remain manual checks; source tests do not establish them.

Local delivery: `dist/gui-accounts/Desktop2FA-Accounts-win11-x64.zip`, containing
the whole EXE folder, `synthetic-demo.bin` and Polish demo instructions. The demo
uses public RFC material and does not authenticate to any real service.
Demo password: `DEMO ONLY - not real accounts - 7391`.

SHA-256:

- EXE: `BFD34760551F20D0AB33F911A5CABAF6D43B1205CCA5D966309470C653409266`.
- ZIP: `BF7D9113830CFB507CD15650DC803C50DDCB353A1641E2BF28791FE5BC39430F`.
