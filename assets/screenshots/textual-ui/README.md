# Textual UI captures — pre-0.11.0 evidence

Real Textual screens captured before the 0.11.0 version bump, using the
headless driver. All accounts, passwords, provisioning secrets and codes are
synthetic. The UI uses a controlled clock. These captures supersede neither the
historical 0.10.0 assets nor the published package's feature description.

| Image | Demonstrated behavior |
| --- | --- |
| [01-locked.png](01-locked.png) | Explicit unlock, create and encrypted import choices. |
| [02-create-vault.png](02-create-vault.png) | Masked password confirmation and overwrite consent. |
| [03-accounts.png](03-accounts.png) | Searchable rows, live TOTP code, parameter display and countdown. |
| [04-add-account.png](04-add-account.png) | Manual provisioning and masked secret/URI input. |
| [05-code-expiring.png](05-code-expiring.png) | Last seconds of the selected entry's actual period. |
| [06-encrypted-backup.png](06-encrypted-backup.png) | Successful encrypted backup after password authentication. |
| [07-change-password.png](07-change-password.png) | Existing/new password fields and confirmation. |
| [08-compact.png](08-compact.png) | 80×24 terminal with scrolling. |
| [09-auto-locked.png](09-auto-locked.png) | Automatic lock after five minutes, exercised with a controlled deadline. |

Matching SVG files are included for scalable documentation/marketing use.
The window frame is Rich's SVG export decoration, not a native operating-system
window. PNGs are local browser renders of those SVGs. Marketing must identify
these as pre-release terminal UI captures. Their original titles and report are
retained as capture provenance; they do not prove a public 0.11.0 release.

Reproduce from the repository root with the project environment:

```powershell
.venv/Scripts/python.exe -m scripts.capture_textual --output assets/screenshots/textual-ui
.venv/Scripts/python.exe -m scripts.render_cli_captures --browser 'C:/Program Files/Google/Chrome/Application/chrome.exe' assets/screenshots/textual-ui
```

The campaign creates its vaults in a temporary directory, never uses the default
vault, replaces configuration loading with an empty synthetic configuration,
and stubs clipboard writes. `NO_COLOR` is removed only inside the capture tool
so the images demonstrate the dark palette. Runtime UI still respects the
terminal's no-color preference. The tool rewrites only its named capture outputs.

[report.json](report.json) records the exercised scenarios and limitations.
Headless tests and captures do not prove native clipboard behavior, native TTY
rendering or macOS/Linux behavior. See the [UI guide](../../../docs/user_manual.md#textual-terminal-ui)
and [threat analysis](../../../docs/textual-security.md).

## Experimental transfer preview checkpoint

[10-transfer-selection.svg](10-transfer-selection.svg) shows actual Textual row
selection, outgoing eligibility and escaped-name preview.
[11-transfer-temporary.svg](11-transfer-temporary.svg) shows masked temporary
provisioning input. These are separate unreleased captures; the original nine
captures/report above are preserved. [transfer-report.json](transfer-report.json)
records their limits. No Watch peer, native library, network or vault I/O is used;
these images do not demonstrate successful transmission or consent/storage.
Local browser renders are also available as [selection PNG](10-transfer-selection.png)
and [temporary-input PNG](11-transfer-temporary.png).

```powershell
.venv/Scripts/python.exe -m scripts.capture_transfer --output assets/screenshots/textual-ui
```
