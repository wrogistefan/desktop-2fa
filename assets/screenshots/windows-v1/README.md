# Windows desktop screenshots for the v1.0 guide

These are captures of the actual Qt GUI widgets, using source execution on
Windows with the native `windows` Qt platform and Segoe UI. They are not
mockups, terminal/Textual images, or proof of installation on a clean computer.
The build version is **1.0.0**, as shown in About. The maintainer accepted
the handed-off installer on clean Windows without Python and authorized release
on 2026-12-06; exact artifact evidence is in [PR #157](https://github.com/wrogistefan/desktop-2fa/pull/157).
These source captures themselves do not establish installed-artifact acceptance. The development-preview label is absent in all
five languages. The earlier 0.11.0 captures remain in Git history under #127.

All accounts are explicitly synthetic (`mail@example.invalid`, `code@example.invalid`). The keys are
public test data, unrelated to any real service. Password/secret fields are
empty in captures. The account clock is fixed at Unix second 59, so displayed
codes/countdowns are examples, not current credentials. No system clipboard,
real vault, personal preferences or desktop screenshot was read.

## First use

![Locked Desktop-2FA with Create/Open actions](01-locked-en.png)

![Create vault form with an illustrative synthetic filename and empty passwords](02-create-en.png)

The create-form path is an illustrative relative filename; normal file selection
uses the native dialog and the directory policy in the [user guide](../../../docs/windows-user-guide.md).
File dialogs and installer wizard are not captured by this script.

## Accounts and import

![Two synthetic accounts, live-code examples and explicit Copy/Edit/Delete actions](03-accounts-en.png)

![Manual account creation with empty key and password fields](04-add-en.png)

![QR import image selection and explicit clipboard-image action](05-qr-en.png)

The QR capture shows the source-selection state, not evidence that a specific
QR image was decoded or an account saved. No source QR image is included.

## Backups and recovery

![Encrypted export and restore actions](06-backups-en.png)

![Restore-to-new-file form before source and destination selection](07-restore-en.png)

These show the real forms before submission, not a completed backup/restore test.

## Settings and About

![Language settings, idle-lock and vault-file guidance](08-settings-en.png)

![About with the actual version, author and license, without a preview label](09-about-en.png)

![Polish About screen without the demonstration label](10-about-pl.png)

![Polish account list containing synthetic entries only](11-accounts-pl.png)

## Reproduce and inspect

From the repository root with the existing GUI-enabled virtual environment:

```powershell
.venv/Scripts/python.exe scripts/capture_windows_onboarding.py --output build/windows-onboarding-captures
```

The script requires Windows and explicitly selects Qt's native Windows platform.
It renders a synthetic in-memory vault fixture and temporary INI preferences;
no vault file is written and no unlock/KDF/I/O worker starts. The unlocked state
is fixture setup, not evidence that authentication succeeded. Copy is stubbed;
no secrets or codes are printed to diagnostics.

A run stages all PNGs and the report, then renames that complete set into a new
output directory under `build/`. An existing output is refused, so competing
runs cannot interleave or replace a completed set. Failed captures leave the
published repository screenshots untouched. Inspect a successful result before
explicitly copying its PNGs and report into this repository directory for review.
Use a fresh `--output` name on subsequent runs. The script never writes directly
to the published screenshots directory.

[capture-report.json](capture-report.json) records image hashes and hashes of
all Git-tracked runtime package files, including widget implementations, About
metadata, catalogs, icons and legal text, plus the capture script. Source hashes
are checked before/after capture and must remain unchanged. The report also
records Qt binding version, platform, controlled clock and the distinction from
installed-artifact acceptance. A fresh capture can vary
with system fonts, focus and Qt version; it is not a pixel-comparison test.

The sandbox's offscreen rendering initially produced missing-font boxes. Those
images were replaced with native-font captures and are not the published images.
Final clean-Windows installed testing remains #128.
