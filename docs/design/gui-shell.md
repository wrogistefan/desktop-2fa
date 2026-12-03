# Desktop shell — #115

Integration review reproduced a language-save error disappearing after pending
Qt LanguageChange events. Error source text is now retained and retranslated;
a successful language selection clears it. Startup errors use the same path.
The focused regression processes actual queued events; two additional cases
cover startup-event persistence and clearing after success. The updated GUI
set passes 76 tests, including the hardened probe tests inherited from #129.

The maintainer approved layout A, its dark background, blue accents, Segoe UI
and spacing. Icons and missing operation states still require separate review.

This small implementation adds the native Qt sidebar, Accounts/Backups/Settings/
About navigation and live language selection. Startup is locked and does not
import or open a vault. Accounts and Backups are landing placeholders; creating
and unlocking vaults belongs to #116. About explicitly identifies this as a
development preview. This is not a v1.0 release candidate.

The optional `desktop-2fa-gui` entry point requires `.[gui]`; historical CLI
entry points and imports remain available without Qt. The Quality job installs
the optional GUI extra to type-check Qt subclasses. Runtime CLI dependencies
and the existing test matrix remain unchanged.

## Run and build

From the repository root with the approved GUI/build tools installed:

```powershell
.venv/Scripts/python.exe scripts/gui_shell.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_gui_shell.ps1
```

The execution policy option applies only to that child process. The build is
an unsigned onedir development preview under
`dist/gui-shell/Desktop2FA-Shell/`; keep the complete folder together.
It has no final application icon, installer or release metadata yet.
The application reads GUI preferences and persists language changes in the
separate GUI INI. It never uses the default vault.

## Verification

71 focused GUI/localization tests passed locally on Windows/Python 3.13,
including Tab then Enter/keypad Enter/Space navigation, all five languages,
preserved page instances and settings-write rollback. Ruff and mypy passed.
The first test invocation failed because the parent of the isolated pytest
directory did not exist; creating it and rerunning resolved the setup error.

Native Windows rendering was captured for Polish Accounts and all five Settings
languages. Minimum 800×560 logical-pixel Settings pages had no horizontal scroll;
Polish and Japanese captures were visually inspected. These are development
checks, not complete DPI or accessibility acceptance. Offscreen tests verify
behavior rather than native font rendering.

The same native layout probe passed with `QT_SCALE_FACTOR=1.5` and `2`; this
checks forced Qt scaling, not monitor switching or Windows display settings.
The final frozen EXE created a `Desktop-2FA` window and closed normally with
exit code 0 outside the sandbox. The sandboxed probe did not find its window;
its result is not counted as a successful launch.

Local EXE SHA-256:
`49D017D5EBCE5CAC55ACB7688693E41A9094C7F5367EB7F1082D1AAC7B6BAC5B`.

Still required: manual Narrator, Windows scaling/multiple monitors, clean Windows
without Python, remaining operation states and native-speaker translation review.
The full regression suite was not rerun for this isolated GUI shell change.

44 existing wheel/release-check tests also passed. Draft delivery:
[PR #136](https://github.com/wrogistefan/desktop-2fa/pull/136), stacked on #135.
GUI CI passed on Windows with Python 3.11 and 3.13 for code commit `e44ba1f`:
[run 47146604384](https://github.com/wrogistefan/desktop-2fa/actions/runs/47146604384).
This does not assert results for unrelated workflows or the full release gate.
The local folder ZIP is `dist/gui-shell/Desktop2FA-Shell-win11-x64.zip`, SHA-256
`18D32D3A903E9227B9591EA10FF5041CEB34949CC5F2D1115CC8FA93DE66D46C`.

Native development captures: [locked landing](gui-shell-locked.png) and
[Japanese Settings](gui-shell-settings.png). These show the shell; account and
vault operations are not implemented in it yet.
