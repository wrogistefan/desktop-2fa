# GUI create/unlock preview — #116, part 2

The maintainer approved native Save As/Open file selection and the existing
mockup's main-area password forms, repeat-password field, no-reset warning and
inline error area. The approved sidebar/colors/Segoe UI/spacing are retained.
New busy, error and session states remain available for visual review; final
icons and the remaining product screens are outside this increment.

## User flow

1. Start the development preview. No vault is discovered or opened automatically.
2. Select **Create vault**, choose a new file location, then enter and repeat
   the password. Existing files are always refused, including after a race.
3. Keep the password safe: there is no reset/recovery service. Weak passwords
   require explicit consent unless the existing security setting rejects them.
4. Select **Open existing vault**, choose its file, and enter its password.
   Wrong passwords, damaged files and unreadable locations never create a vault.
5. After success, the preview shows unlocked status and the account count.
   Account listing/codes belong to #117; backup/restore remain #121.
6. **Lock** releases the session. Five minutes without input also locks it.
   Closing during work waits for completion; a started create can still save
   the requested new file. Uncertain writes instruct the user to reopen/check.

GUI preferences remain separate from the vault. Changing language updates the
current form without recreating it; it does not unlock a session. Navigating away
clears password fields. CLI vault paths, format and cryptography are unchanged.
See [threat/lifetime analysis](../gui-vault-security.md).

## Build and verification

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_gui_vault.ps1
```

Run the complete unsigned onedir folder at `dist/gui-vault/Desktop2FA-Vault/`.
This is a development preview, with no installer/final icon/release metadata.

Local Windows/Python 3.13: all 107 focused GUI tests passed, including
real synthetic create/unlock, wrong password,
occupied destinations, weak-password consent, configured rejection, in-place
translation, idle lock and deferred close. All five native form languages fit
at 800×560 logical pixels without horizontal overflow. German create and Polish
unlock captures were visually inspected. Native-speaker review, Narrator and
OS DPI/multi-monitor/clean-Windows acceptance remain pending.

The part-1 full regression run at `33a6409` recorded 1684 passed, 8 skipped and
one failure in the existing dev-reset subprocess test. An isolated retry passed;
its whole module then recorded 5 passed, 1 skipped. No unrelated tooling was
changed to hide that result. A second full run after form integration is pending.

After collecting the complete suite, the dev-reset cases reproduced a sandbox
`mkdir: ... Permission denied`; both passed outside the sandbox with full
collection. A full native Windows run is now in progress. No full-suite success
is claimed until it finishes.

Native captures: [create](gui-vault-create.png), [unlock](gui-vault-unlock.png).

The frozen EXE created its window and closed normally with exit code 0 in the
native session. Actual frozen create/unlock on clean Windows remains manual
acceptance; source tests do not establish that result.

Local EXE SHA-256:
`117C9D48BBFA394B67CCA4A5BDC9637E233BC70D1F7EB74874EB7BFAC898C443`.
Whole-folder ZIP: `dist/gui-vault/Desktop2FA-Vault-win11-x64.zip`, SHA-256
`87CE54868B4DBDFFBBB4F4D39241020E71673D5E6FB1CEBAF98DAB1CFD007C88`.
