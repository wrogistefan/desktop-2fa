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
Native file-dialog system controls follow Windows; application titles and file
filters follow the selected app language. Remaining Qt/system strings and native
translation review are part of the unfinished localization acceptance in #131.
See [threat/lifetime analysis](../gui-vault-security.md).

## Build and verification

### Shared dialog directory (#154)

Create/Open dialogs now suggest `~/.desktop-2fa`, the CLI's default directory.
The suggestion performs no directory creation or file inspection. Create suggests
`vault.d2fa`; Open starts at the directory without choosing a vault automatically.
Both dialogs still allow any explicit location. If the home directory cannot be
resolved, the native dialog falls
back to its normal location (with `vault.d2fa` still suggested for Create).

CLI `--vault` / `DESKTOP_2FA_VAULT` precedence and legacy-name resolution are
unchanged. Desktop dialogs do not inherit that CLI-only environment override,
choose between existing default files, migrate data, or unlock anything.
If the directory is absent/inaccessible, native dialog fallback follows Windows;
the user can browse elsewhere or explicitly create a directory using the dialog.
Cancellation never creates a directory or modifies a vault in application code.
If a legacy `vault` already exists, use Open rather than creating a second default.
Explicitly creating `vault.d2fa` alongside it makes CLI defaults ambiguous; CLI
requires `--vault` and never arbitrarily selects one. This existing safety rule is
unchanged; the desktop still requires both file selection and password confirmation.
Existing-file refusal, encrypted formats and cryptographic parameters are unchanged.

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
changed to hide that result. Follow-up diagnostic and native runs are recorded below.

The second sandbox run used a temporary diagnostic runner without a `__main__`
guard. Windows spawn re-executed pytest in child processes, causing eight
concurrency timeouts in addition to the known mkdir failure (1689 passed,
8 skipped, 9 failed). That diagnostic-runner error was corrected; the affected
run is not used as evidence of product concurrency behavior. The final native
run uses the standard `python -m pytest` entry point instead.

After collecting the complete suite, the dev-reset cases reproduced a sandbox
`mkdir: ... Permission denied`; both passed outside the sandbox with full
collection. The final standard native Windows run at code commit `2208707`
passed: **1698 passed, 8 skipped**, one existing zxcvbn deprecation warning,
1098.05 seconds. Command:

```powershell
.venv/Scripts/python.exe -m pytest -q --basetemp build/gui-vault/pytest-native-full -p no:cacheprovider --tb=short
```

GUI CI also passed on Windows/Python 3.11 and 3.13:
[run 47169005164](https://github.com/wrogistefan/desktop-2fa/actions/runs/47169005164).
Ruff, targeted Black, mypy and workflow lint passed. No Linux/macOS or full
release-gate result is inferred from this local Windows run. Delivery:
[PR #138](https://github.com/wrogistefan/desktop-2fa/pull/138), stacked on #137.

Native captures: [create](gui-vault-create.png), [unlock](gui-vault-unlock.png).

The frozen EXE created its window and closed normally with exit code 0 in the
native session. Actual frozen create/unlock on clean Windows remains manual
acceptance; source tests do not establish that result.

Maintainer manual result (2026-12-03): all four requested EXE steps passed —
create a test vault, lock it, refuse an incorrect password, and unlock again.
The reply did not identify the test host or confirm Python was absent. It does
not establish clean-machine acceptance or approval of every new visual state.

Local EXE SHA-256:
`117C9D48BBFA394B67CCA4A5BDC9637E233BC70D1F7EB74874EB7BFAC898C443`.
Whole-folder ZIP: `dist/gui-vault/Desktop2FA-Vault-win11-x64.zip`, SHA-256
`87CE54868B4DBDFFBBB4F4D39241020E71673D5E6FB1CEBAF98DAB1CFD007C88`.
