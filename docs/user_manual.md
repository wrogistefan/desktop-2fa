# Desktop-2FA User Manual

For the Windows desktop application, use the
[Windows user guide](windows-user-guide.md). It covers installation from Microsoft Store without
Python and the current desktop workflows. The CLI/Textual instructions below
retain their existing command contracts; historical preview links record the
development process, not the current Windows onboarding path.

Unreleased repository builds contain an [experimental Textual configurator](transfer/textual.md)
under **Watch transfer / Ctrl+T**. The Qt Windows application also has
**Send accounts to Watch** after unlocking a vault and **Temporary Watch transfer**
on the locked landing screen. There is no transfer CLI. Transfer requires the private installed native component
and a compatible Watch receiver; physical paired acceptance remains pending.
This does not claim that the published Store or Python package can transfer accounts.

1. Unlock your vault, open Watch transfer (Textual) or Send accounts to Watch
   (Qt), and select the accounts to
   add. Alternatively, build a temporary memory-only list without a vault.
2. Select your LAN IPv4 adapter and preview the selection. Each transfer accepts
   1?50 eligible accounts; split larger vaults into separate selections. Empty
   selections, duplicate names/secrets and unsupported settings are refused.
3. Start the session. Open receiving on Watch; in manual mode enter the Desktop
   address shown. Enter the eight-digit Watch code in Desktop when prompted.
4. Review and approve the accounts on Watch. Wait for **Confirmed saved** on
   Desktop. Review alone does not confirm saving. If the result is unknown,
   accounts may already have been added; check status before an explicit retry.
5. End the session when finished. Desktop accounts remain intact. Keep service
   recovery codes. Lock/quit or five minutes without input clears temporary data,
   including at the root screen without a vault.

Both devices need a local network, without Internet or cloud services. This
exports selected accounts in memory over the authenticated connection; it does
not produce a Watch import file. Ordinary `d2fa export` creates a Desktop backup,
not a Watch transfer payload. Error messages explain invalid selections,
incompatible transfer versions and Watch refusals; the displayed outcome remains
authoritative. There is no synchronization, whole-vault replacement or restart
recovery. See the [Desktop review](transfer-desktop-review.md) for limitations.

For experimental Watch transfer builds, an orderly authenticated TLS close can
use the existing reconnect/status flow within the original session limits.
It does not confirm saving or undo it. Do not start a new transfer merely because
the result is unknown; follow the existing status/explicit-retry guidance. This
requires rebuilt native components from the coordinated lifecycle pin; see the
[developer checkpoint](transfer/native-lifecycle-update.md).

## Overview

Desktop-2FA is an offline desktop authenticator with a Windows graphical
application, an encrypted local vault and no required cloud account. The separate
Python package provides CLI and Textual workflows documented below.

## Quick Start

### Windows desktop application

The Windows 1.x application supports creating/opening vaults, password unlock,
manual/idle lock and five interface languages. The Microsoft Store application
requires no Python; the Python package retains the CLI/Textual interface.
The desktop includes account search, live codes, explicit Copy, manual account
creation, editing/deletion, QR import and encrypted backup/restore. Follow the
[Windows guide](windows-user-guide.md) for installation and first use.
Create/open uses an explicitly selected file and never replaces an existing
destination during creation. Keep your password safe: it cannot be reset.

Create/Open dialogs suggest `~/.desktop-2fa`, also used by the CLI when no
explicit path or `DESKTOP_2FA_VAULT` override is supplied. On Windows this is
normally `C:\Users\<username>\.desktop-2fa`. Create suggests `vault.d2fa`;
you can choose another name or directory. The suggestion creates no directory
and never selects or opens a vault automatically. If that directory
is unavailable, choose another location in the file dialog. For legacy files
without `.d2fa`, select **All files**. No existing vault is moved or renamed.
If you already use CLI's legacy `vault`, open that file. Creating `vault.d2fa`
alongside it makes the CLI require an explicit `--vault` selection.

Unlock a vault to view codes. Search by
service or account name and activate **Copy** beside the intended account.
Check the validity countdown before pasting. Locking removes the codes from the
window; it does not clear Windows clipboard history. Keep a separate encrypted
backup and the services' recovery codes.

Lists show up to 50 accounts per page. Use **Previous** and **Next** above the
rows for larger lists. Search always covers every account, including other pages;
changing the search returns to the first result page.

### Add an account manually

Unlock your vault and choose **Add account** above the list. Enter the service,
account name and the Base32 setup key provided by the service. In **Advanced
options**, use the algorithm, digits and period specified by that service; the
defaults are SHA1, six digits and 30 seconds. Enter your vault password to confirm
saving, then choose **Add account**. The saved account appears on its list page.

**Cancel** discards the form before saving. During a save, wait for the result;
locking or closing cannot stop a file operation already in progress. If the file
changed elsewhere or a message says it may have been saved, reopen the vault to
check its state before trying again. An occupied account name is refused.

### Edit or delete an account

Choose **Edit** beside the intended account. Service and account name are separate
fields; changing them preserves the exact TOTP key, algorithm, digits and period.
Enter the vault password and choose **Save changes**. A new account name already
used by another row is refused. Historical duplicate names may be retained when
only their service label is corrected; the displayed entry number identifies the
selected row. CLI rename behavior remains unchanged.

Choose **Delete** beside the intended row to open its confirmation screen. Check
the service, account name and entry number, enter your vault password, then
activate **Delete account**. Enter in the password field alone does not delete;
keyboard users focus the explicit button and press Enter or Space. This removes
only the local vault entry and does not disable 2FA at the service. Keep service
recovery codes and an encrypted backup before removing important entries.

**Cancel** makes no write before submission. Each edit/deletion authenticates the
password again and checks the encrypted file revision. A failed password or known
I/O failure keeps the old list available. A conflict or uncertain save locks the
session: reopen it and inspect the file before retrying. Lock/close clears forms
but cannot cancel a save already in progress. See [scope, safety review and preview
screenshots](design/gui-edit-account.md).

### Import an account from QR

Unlock your vault, choose **Import QR**, then **Choose image** for a PNG/JPEG file
or **Paste image** after copying a screenshot (for example with **Win+Shift+S**).
The app reads the image locally. It supports one TOTP setup QR per import; crop
images containing several codes. HOTP and batch/migration QR codes are unsupported.

Review the service, account name, algorithm, digits and period. You can correct the
two names; code settings are retained from the QR. Enter your vault password and
choose **Add account** to save. Reading a QR alone never saves it. **Cancel** clears
the preview without writing. Lock/navigation also clears pending import data.

Use images up to 16 MB, 16 million pixels and 8192 pixels per side. The preview
does not display the QR image or secret. Source images and Windows clipboard/history
can still contain your setup key; protect them as you would the original setup key.
The app does not automatically erase source images or clipboard history. See the
[QR import scope and safety review](design/gui-qr-import.md).

### Export or restore an encrypted backup

Open **Backups** in the sidebar. To export, first unlock your vault, choose
**Export backup**, select a **new file**, enter the vault password and confirm.
The entire authenticated vault is saved as an encrypted copy with the same password.
Keep the backup separately from your working vault and retain your password.

To recover accounts, choose **Restore backup**, select the backup and a **new
destination file**, enter the backup's password and confirm. This also works while
the app is locked. The restored file keeps the backup password; it does not merge
accounts or replace an existing file. After success, choose **Open restored vault**
and unlock it with that password. An existing open vault remains intact on disk.

Suffixless new names receive `.d2fa`. Open older backup filenames using **All files**.
Occupied destinations are refused: choose another name. **Cancel** before submission
makes no write. Lock/close clears forms but cannot cancel a save already in progress.
If the app says a file may have been saved, inspect that destination before retrying;
do not assume it was rolled back. A forgotten backup password cannot be recovered.
See the [backup/restore scope and safety review](design/gui-backup-restore.md).

### Settings and About

Both screens are available before unlocking a vault. In **Settings**, choose
**Automatic (Windows)** or English, Polski, Deutsch, Italiano or 日本語. The change
applies immediately and is remembered for the next start. Automatic mode follows
supported Windows language preferences and falls back to English.

The screen also explains the existing five-minute idle lock and selecting a vault
file during creation/opening. The timeout remains fixed; settings do not move
vaults or remember a vault path. Keep encrypted backups separately.

**About** shows the actual package version, author and
Apache License 2.0. **License** opens the included LICENSE and NOTICE locally as
read-only text; no internet connection is needed. The legal text stays in English.
Close it with **Close** or Escape. See the [scope and native previews](design/gui-settings-about.md).

### Installation

Use a virtual environment with Python 3.11 or later. Published package versions
may differ from the repository; check the installed version. For captured output
on Windows legacy code pages, use UTF-8 mode (`PYTHONUTF8=1`).

```bash
pip install desktop-2fa
```

The CLI requires Typer >=0.18.0 and Click >=8.0.0; pip resolves these requirements
automatically. See the [dependency validation policy](ci.md#cli-dependency-bounds).

This manual covers the Windows 1.x workflows and retained CLI/Textual contracts.
The published Store update is 1.1.1; PyPI currently provides 1.0.0. These are
separate publication channels. Check **About** or `d2fa --version` for the installed
version. Python installation provides the CLI/Textual interface by default.
The public Python `Vault.save()` and
`Vault.load()` methods require an explicit, non-empty password. If you created
a passwordless vault through the Python API in an earlier version, open and
re-save it with a non-empty password using that previous version before
upgrading.

### First Use

1. Initialize your vault:
```bash
d2fa init-vault
```

2. Add your first TOTP token:
```bash
d2fa add GitHub GitHub JBSWY3DPEHPK3PXP
```

3. Generate a code:
```bash
d2fa code GitHub
```

## Commands

### Global Options

Place global options before the command:

- `--vault PATH`: Select the vault file (place this global option before the command)
- `--password PASSWORD`: Provide password directly
- `--password-file FILE`: Read password from file
- `--allow-weak-passwords`: Allow weak passwords (bypasses strength checks)
- `--help`: Show help for the command

### Selecting the Vault File

The default vault is `~/.desktop-2fa/vault.d2fa`. Select another vault for an
individual command by placing the global `--vault` option before the command:

```bash
# List entries in a separate vault
d2fa --vault ./development-vault list

# Initialize the selected vault
d2fa --vault ./development-vault vault init

# Show the selected path in a terminal-safe quoted form
d2fa --vault ./development-vault vault path

# Launch the Textual interface with the selected vault
d2fa --vault ./development-vault ui
```

Alternatively, set `DESKTOP_2FA_VAULT` to choose the path by default:

```bash
DESKTOP_2FA_VAULT=./development-vault d2fa list
```

An explicit `--vault` takes precedence over `DESKTOP_2FA_VAULT`. If neither is
set, the existing default path is used.

Vault files must be regular files no larger than 10 MiB.
The save limit includes the UTF-8 JSON payload and 49 bytes of encryption and
format overhead. Invalid data or an oversized save leaves the previous vault
unchanged. CLI commands report save-validation errors with status 6. If adding
or renaming an entry exceeds the limit, reduce the stored data before trying again.
Python `Vault.save()` raises `VaultValidationError` (a `ValueError` subclass)
for invalid data or oversized output. Supported legacy entries and D2FA v1
remain compatible; no migration is required.

### Vault filename compatibility

New default vaults use `~/.desktop-2fa/vault.d2fa`. If the older default
`~/.desktop-2fa/vault` exists alone, Desktop-2FA continues using it without
renaming or copying it. If both names exist, select one explicitly with `--vault`
or `DESKTOP_2FA_VAULT`; the application refuses to choose silently. Explicit
paths retain their original names, including `.bin` and extensionless files.

The `.d2fa` suffix identifies a vault file; it does not change the encrypted
format, upgrade its version or establish compatibility with another product.
Existing supported vaults remain readable under their old filenames. To rename
a vault manually, close all application instances first; no content conversion
is needed. Opening always authenticates and validates the file contents.

The GUI suggests `vault.d2fa` for creation, appends `.d2fa` only when no suffix
was entered, and keeps explicit suffixes. Use All files to open older names.
Generated backups use `.backup.d2fa`, `.backup-1.d2fa`, etc. Explicit export
paths are used exactly as supplied; `.d2fa` is recommended.
If the home directory cannot be determined, select an explicit path with `--vault`
or `DESKTOP_2FA_VAULT`. No temporary-directory vault is selected.

### `vault init` - Initialize New Vault

Creates a new encrypted vault file.

```bash
d2fa vault init [--force]
```

**Options:**
- `--force`: Overwrite existing vault

**Examples:**
```bash
# Create new vault (interactive password prompt)
d2fa vault init

# Overwrite existing vault
d2fa vault init --force

# Create vault with password from file
d2fa --password-file ~/.vault_pass vault init
```

**Password Strength:** Interactive creation/change evaluates the password using
zxcvbn unless bypassed. Supplied password options skip this enforcement. If weak:
- In default mode: A warning is shown, and you can confirm to continue
- In strict mode (with `reject_weak_passwords = true`): The weak password is rejected immediately

Diagnostics use fixed messages; evaluator scores and feedback are not printed.
Example of a password strength warning:
```
Password too weak. Use a longer, less predictable password.
Continue with weak password? [y/N]:
```

### `list` - List All Entries

Displays all stored TOTP entries.

```bash
d2fa list
```

**Examples:**
```bash
d2fa list
# Output:
# - GitHub (GitHub)
# - AWS (Amazon)
# - Google (personal)
```

### `add` - Add New TOTP Entry

Adds a new TOTP token to the vault.

```bash
d2fa add [NAME] [ISSUER] [SECRET]
```

**Parameters:**
- `NAME`: Unique identifier for the entry (optional in interactive mode)
- `ISSUER`: Name of the service/provider (optional in interactive mode)
- `SECRET`: Base32-encoded secret key (optional in interactive mode)

Manual and URI secrets use the same Base32 rules: ASCII uppercase/lowercase
letters and digits 2–7, with ASCII spaces ignored. Correct trailing `=` padding
is optional; incorrect or interior padding is rejected. Tabs, line breaks,
Unicode whitespace and Unicode letter folding are not accepted. An empty
decoded key is invalid. `MY`, `my======` and `m y` are equivalent synthetic
examples that decode to the byte `f`; never use example keys for real accounts.

New entries are stored as uppercase Base32 with correct padding, preserving
the decoded key bytes. Existing stored secret text is retained on load/save.
Invalid manual or URI input exits with status 6 before password prompts or
vault access. Python `Vault.add_entry()` and the add helper apply the same
non-empty rule; `InvalidSecret`, a `ValueError` subclass from
`desktop_2fa.utils.base32`, identifies invalid new keys or generation failures.

**Interactive Mode:**
When run in a terminal without arguments, prompts for name, issuer and secret:
```bash
d2fa add
Name (unique identifier): GitHub
Issuer: GitHub
Secret:
# Secret input is hidden; no characters are echoed.
```

The dedicated `Secret` prompt does not echo the entered Base32 key. The name
and issuer prompts remain visible. Success and validation diagnostics omit the
secret and the complete provisioning URI. URI validation failures use a generic
message rather than parser exception text, which can contain input. The stored
key and TOTP parameters are unchanged.

`SECRET` and `otpauth://` positional arguments remain supported, but putting a
credential in a command can expose it in shell history, process arguments or
recordings. Quoting an argument does not hide it. Pasting a provisioning URI
into the visible issuer prompt can likewise echo the entire URI, including its
secret. To avoid normal terminal echo and secret-bearing command arguments,
use a plain issuer name and supply the key at the dedicated hidden `Secret`
prompt. Hidden input does not protect against keyloggers, compromised hosts or
software that observes process memory.

**Examples:**
```bash
# Add entry interactively (prompts for missing values)
d2fa add

# Add with arguments
d2fa add GitHub GitHub JBSWY3DPEHPK3PXP

# Add using otpauth URL
d2fa add "otpauth://totp/GitHub:user?secret=JBSWY3DPEHPK3PXP&issuer=GitHub"

# Add with password from command line
d2fa --password mypassword add GitHub GitHub JBSWY3DPEHPK3PXP
```

Provisioning URIs retain `algorithm`, `digits` and `period` after saving and
loading. Defaults are SHA1, 6 digits and 30 seconds. Algorithms SHA1/SHA256/SHA512
are accepted case-insensitively; periods must be positive integers. Desktop-2FA
supports 6, 7 or 8 digits (7 is an extension to the linked Key URI format).
Percent-encoded labels are decoded, including an encoded issuer/account colon.
The issuer query parameter takes precedence when no prefix exists; if both are
present they must agree. A label without a prefix or issuer query retains its
legacy behavior of using the label for both issuer and account name.

Both the single-URI syntax above and `d2fa add NAME "otpauth://..."` are
supported. The URI label supplies the account name in either case. Do not
combine a URI with a separate secret. At the interactive issuer prompt, paste
the URI and no separate secret is requested. Base32 URI secrets are normalized
to uppercase with padding as needed, preserving decoded secret bytes.

Invalid algorithms, digit counts, periods, missing/invalid secrets, conflicting
issuers, duplicate recognized parameters, HOTP/counter data, fragments and
malformed label encodings are rejected before vault creation or modification.
These provisioning errors exit with status 6. Unknown extension query parameters
are ignored. See [Key URI Format](https://github.com/google/google-authenticator/wiki/Key-Uri-Format).

**Notes:**
- `name` is the unique identifier used in CLI commands (e.g., `d2fa code GitHub`)
- `issuer` is a display label and may repeat across entries
- Names must be unique within the vault
- Older versions allowed duplicate names; you may see warnings about this when loading existing vaults
- Use `d2fa list --indices` and `d2fa rename OLD NEW --index N` to repair duplicates
- Secrets must be valid Base32
- otpauth URLs are automatically parsed
- If vault doesn't exist, it will be created automatically
- The dedicated interactive `Secret` prompt hides input; name and issuer remain visible

### `vault unlock` - Unlock and Verify Vault

Unlocks an existing vault and checks if the password is weak (if configured).

```bash
d2fa vault unlock
```

**Examples:**
```bash
# Unlock vault with interactive password prompt
d2fa vault unlock
# Output: Vault unlocked successfully.

# Unlock with password provided
d2fa --password mypassword vault unlock
# Output: Vault unlocked successfully.
# (If vault password is weak and warn_on_weak_existing_passwords is true)
# Warning: Your vault password is weak. Consider changing it.
```

**Notes:**
- This command verifies vault access and checks password strength
- If `warn_on_weak_existing_passwords = true` in config and the password is weak, a non-blocking warning is displayed

### `vault change-password` - Change Vault Password

Changes the vault password. The new password is validated for strength.

```bash
d2fa vault change-password
```

**Examples:**
```bash
# Change vault password (interactive)
d2fa vault change-password
# Output: 
# Old vault password:
# New vault password:
# Confirm new vault password:
# Vault password changed successfully.

# Change with old password provided
d2fa --password oldpassword vault change-password
# (Will prompt for new password interactively)
```

**Notes:**
- Requires both old and new passwords
- New password strength is validated
- If new password is weak and `reject_weak_passwords = true`, operation is rejected
- Requires interactive mode

### `code` - Generate TOTP Code

Generates and displays the current TOTP code for an entry.

`NAME` is matched case-sensitively: an exact account name takes precedence over
issuer matches. If there is no exact account name, a unique issuer is accepted.
Multiple exact account names or multiple fallback issuers produce an
`Ambiguous entry` error (exit status 6). No code is generated or copied in that
case. For example, a different account whose issuer is `GitHub` cannot shadow
an account named `GitHub`.

```bash
d2fa code [OPTIONS] NAME
```

**Parameters:**
- `NAME`: Issuer or account name

**Options:**
- `--copy`, `-c`: Copy code to clipboard and print
- `--copy-only`: Copy code to clipboard without printing
- `--json`: Output in JSON format
- `--raw`: Output only the TOTP code
- `--quiet`: Suppress stdout and stderr, retaining the exit status

**Notes:**
- Clipboard is always opt-in; default behavior prints to terminal only
- `--copy` and `--copy-only` are mutually exclusive
- `--json` conflicts with `--raw`, `--quiet`, `--copy`, and `--copy-only`
- `--raw` conflicts with `--json`, `--quiet`, `--copy`, and `--copy-only`
- `--quiet` conflicts with `--json` and `--raw`
- Clipboard is shared system-wide; Desktop-2FA never clears it automatically

### Clipboard Requirements

Desktop-2FA uses the pyperclip library for clipboard operations. On Linux, pyperclip requires one of the following tools to be installed:

- xclip
- xsel
- wl-clipboard (for Wayland)

macOS and Windows work out of the box without additional dependencies.

If none of these tools are installed on Linux, clipboard operations will fail and desktop-2fa will fall back to printing the code normally.

### Textual Terminal UI

The 0.11.0 UI supports the CLI's vault and account operations
through forms. Version 0.10.0 contained the earlier prototype.
Launch with `d2fa ui`, optionally selecting a vault:

```bash
d2fa --vault ./development-vault ui
```

Without password options, the UI opens a locked screen: choose **Unlock**,
**Create vault**, or **Import**. No file is created automatically. Supplied
`--password` or `--password-file` credentials authenticate before the UI starts;
startup failures retain CLI exit statuses. These options authenticate startup
only: later operations ask for a password again. `--allow-weak-passwords` and
`D2FA_ALLOW_WEAK_PASSWORDS=1` also apply to UI creation and password changes.

| Control | Behavior |
| --- | --- |
| Accounts / search | Filter by account or issuer; row numbers identify original vault positions, including duplicate-name repair. |
| Selected account / Generate | Show a code immediately and refresh automatically each period, with seconds remaining and a progress bar. Parameters come from the selected entry, including non-default periods. |
| Copy | Generate and copy a current code, with success or failure feedback. |
| Copy only | Copy a current code and hide it from the code panel. Selecting another account or Generate displays codes again. |
| Add account | Enter name, issuer and a hidden Base32 secret, OR a hidden `otpauth://` URI. Clear manual fields when using a URI; its label, algorithm, digits and period are preserved. |
| Rename | Rename the explicitly selected row. As in CLI rename, this changes both account name and issuer and preserves the secret and TOTP parameters. |
| Remove | Permanently delete the explicitly selected row after password authentication and a confirmation checkbox. |
| Create vault | Confirm a new non-empty password. Existing destinations require the explicit overwrite checkbox. |
| Import | Load an encrypted D2FA binary using its source password. This replaces the entire destination vault; it does **not** merge entries or import foreign-provider exports. Existing destinations require explicit overwrite consent. |
| Export | Save a separately encrypted D2FA copy with the same password. Existing distinct targets require overwrite consent; source aliases and destination symlinks are refused. |
| Backup | Create the next available `.backup.d2fa`, `.backup-1.d2fa`, etc. beside the vault, without overwriting another file. |
| Password | Authenticate the current password and confirm a new one. Weak passwords require explicit acceptance unless configuration rejects them; evaluator details are never displayed. |
| Lock / Ctrl+L | Clear accounts and codes from the view, clear/cancel open forms and release the decrypted session. Unlock again to continue. |

The selected vault path is always visible. To select another path, quit and
restart with `--vault`; the environment/default precedence is unchanged. Use
Tab/Shift+Tab and Enter to navigate, Escape to cancel a form, Ctrl+N to add,
Ctrl+B to back up and Ctrl+Q to quit. Scroll in smaller terminals; 110×38 gives
the full dashboard room. Long forms also scroll to focused controls.

The UI also locks automatically after five minutes without keyboard, paste or
mouse activity (checked once per second using monotonic time). Timer refreshes
do not count as activity. It clears/cancels open forms; an active write finishes
before the pending inactivity lock is applied. Manual Ctrl+L also closes forms.

Every write, backup and export asks for the password again. Heavy file and KDF
work runs in a worker rather than blocking the interface. Writes work on a copy
of the displayed snapshot and retain its revision guard. If another CLI/UI
session changes the file, lock and unlock to reload before retrying. A failed
write does not mutate the displayed snapshot; a post-publication durability
warning means the file may already have changed, so reload it before proceeding.

Names, issuers, paths and errors render literally. Secrets, provisioning URIs
and passwords use masked input and are cleared on submit/cancel. The unlocked
session holds decrypted entries in memory for code generation. Locking releases
references; Python does not guarantee memory erasure. The UI does not clear or
refresh the clipboard: copied codes can expire and clipboard history may retain
them. If copying finishes after expiry, copy again for a fresh value.

Raw/JSON/quiet output and exit-status automation remain CLI presentation modes;
they are not visual UI controls. The UI exposes their user-facing equivalents
(code display and copy-only). Foreign import adapters remain Python helpers.
No vault format or cryptographic parameter changes, migrations, network requests
or QR scanner are introduced by this UI.

See the [synthetic screenshots and reproduction instructions](../assets/screenshots/textual-ui/README.md)
and [UI threat analysis](textual-security.md).

**Examples:**
```bash
# Default: print to terminal
d2fa code GitHub
# Output: 123456 (valid 25s)

# Copy and print
d2fa code --copy GitHub
# Output: Copied to clipboard: 123456 (valid 25s)

# Copy only (no output)
d2fa code --copy-only GitHub
# Output: Code copied to clipboard (valid 25s)

# JSON output
d2fa code --json GitHub
# Output: {"account": "GitHub", "issuer": "GitHub", "code": "123456", "valid_for": 25}

# Raw output (code only)
d2fa code --raw GitHub
# Output: 123456

# Quiet mode (no output on success)
d2fa code --quiet GitHub
# Output: (none)
```

### Exit Codes

All commands use the following application exit codes (`ExitCode`):

| Status | Meaning |
| --- | --- |
| `0` | Requested operation completed successfully |
| `1` | I/O or permission failure, corrupted vault, unsupported format, unexpected operation failure, or cancellation |
| `2` | Vault authentication failed (wrong password or failed authentication tag) |
| `3` | Requested account/issuer was not found |
| `4` | Required vault or import source does not exist |
| `5` | Required clipboard operation failed |
| `6` | Validation/refusal: invalid input/options/password input, ambiguity, occupied name, invalid selector, rejected save or overwrite without `--force` |

Typer's argument parser also uses status 2 for usage errors (such as a
non-integer `--index` or an unknown option). Successful `--help`, version,
`vault path`, empty listings and completed operations remain status 0.
Plain `code --copy` retains its best-effort fallback: if copying fails but
the code is printed successfully, it warns and returns 0. `--copy-only`
requires clipboard success and returns 5 on failure.

`add`, `list` and `init` may create an initially missing vault. Other commands
requiring an existing vault return 4 if it is absent. If a vault was detected
but then cannot be loaded, the operation fails; no empty vault is created as
recovery. UI startup failures with supplied credentials report the same statuses
before starting the Textual event loop. Without supplied credentials the UI
starts locked; authentication and operation errors remain visible in its forms.

**Compatibility note:** Earlier versions sometimes printed errors and returned
0 (including export/backup/mutation, non-interactive list, unlock and password
change). Automation must now handle these non-zero statuses. The documented
`code` status numbers are preserved, but generic validation errors are no longer
misreported as a wrong password based on message text. Invalid/missing password
input, conflicting password options, mismatched confirmation, rejected weak
passwords and refused init/import overwrites now use 6. Password-file I/O
failures use 1. These are intentional error-status corrections; passwords,
vault format and successful command output are unchanged.

Python `EntryNotFound` and `EntryAlreadyExists` are `ValueError` subclasses;
existing `except ValueError` callers remain compatible. CLI-oriented helpers
`ensure_existing_vault`, `load_vault_or_print_error` and `prompt_new_password`
now raise `typer.Exit` on failure instead of returning failure sentinels. Low-level
Vault and persistence helpers continue to raise domain exceptions to callers.

### JSON Error Format

The `code` output contract applies to option validation, password acquisition,
loading and generation, including unexpected failures:

| Mode | stdout | stderr |
| --- | --- | --- |
| Default | Human-readable success | Errors, warnings and password prompts |
| `--json` | Exactly one success or error JSON object | Warnings and password prompts |
| `--raw` | Only the code plus newline on success; empty on failure | Errors, warnings and password prompts |
| `--quiet` | Empty | Empty |

Failures retain their non-zero status in every mode. A conflicting `--json` flag
still selects JSON error rendering, including `--json --quiet`. Success fields
remain `account`, `issuer`, `code` and `valid_for`; failures contain `error` and
`message`. Early failures use `invalid_options` (status 6), `password_error`
(status 6 for missing/empty/conflicting password input, 1 for unreadable files),
`input_aborted` (6) or `usage_error` (Typer syntax status 2). Parser errors use a
generic message so rejected argument values are not echoed. Explicit `--help`
and `--version` remain informational actions rather than code results.

Errors and warnings for other CLI commands also use stderr. Scripts that
previously read diagnostics from stdout should read stderr separately. Quiet
applies to `code`; it requires `--password` or `--password-file` instead of
interactive prompting (missing credentials fail silently with status 6). It does
not change password-file whitespace or encoding rules.

When using `--json` mode, errors are returned as JSON objects:

```json
{
  "error": "<error_code>",
  "message": "<human-readable message>"
}
```

**Error codes:**
- `invalid_password`: Invalid vault password
- `entry_not_found`: Entry not found
- `entry_ambiguous`: Multiple entries match at the selected lookup tier
- `vault_missing`: No vault found
- `vault_io_error`: Failed to access vault file
- `permission_denied`: Cannot access vault directory
- `corrupted_vault`: Vault file is corrupted
- `unsupported_format`: Vault file format is unsupported
- `clipboard_unavailable`: Clipboard not available on this system
- `invalid_secret`: A legacy secret cannot safely generate a code
- `validation_error`: Other validation failures

### `remove` - Remove Entry

Deletes a TOTP entry from the vault.

Selection uses the same exact-account-name priority and unique-issuer fallback
as `code`. Ambiguous selection exits with status 6 and leaves the vault file
unchanged. Existing duplicate names are not automatically repaired.

```bash
d2fa remove NAME
```

**Parameters:**
- `NAME`: Issuer or account name to remove

**Examples:**
```bash
d2fa remove GitHub
# Output: Removed entry: GitHub

d2fa remove "AWS:root"
```

### `rename` - Rename Entry

Changes the name and issuer of an existing entry. Both the unique identifier (account name) and display label (issuer) are updated to the new name.

```bash
d2fa rename OLD_NAME NEW_NAME [--index N]
```

**Parameters:**
- `OLD_NAME`: Current issuer/account name
- `NEW_NAME`: New name (will update both account name and issuer)
- `--index N`: Select the one-based entry number displayed by `d2fa list --indices`

**Examples:**
```bash
d2fa rename GitHub GitHub-work
# Output: Renamed 'GitHub' → 'GitHub-work'
```

Rename first matches the exact account name, then falls back to the issuer if
no account name matches. Ambiguity without `--index` refuses the change.
With `--index`, the selected entry must match `OLD_NAME` at that same lookup
tier; an unrelated entry number is rejected. Matching is case-sensitive.

The new account name must not belong to any other entry, even when an index
is supplied. A name that only matches another entry's issuer is allowed:
subsequent lookups still prefer the exact account name. Renaming a uniquely
named entry to its own name is allowed and updates its issuer to that name;
a self-rename that retains a duplicated account name is rejected.

Occupied destinations, ambiguity and out-of-range or mismatched indices exit
with status 6 and leave the vault file unchanged. Non-integer CLI arguments
are usage errors (status 2). `Vault.rename_entry(old, new, index=N)` and
the public rename helper apply the same rules. Python callers receive
`EntryRenameError` for invalid indices or occupied destinations, and
`AmbiguousEntry` for unresolved ambiguity (both are `ValueError` subclasses).
The previously unimplemented `Vault.rename_entry()` now performs the rename.

### Payload compatibility

The binary D2FA v1 header and encrypted JSON payload version are separate.
Only integer payload version 1 is supported. Unknown versions and unknown
vault/entry fields are refused (CLI status 1) before operations can rewrite the
vault and discard metadata. Missing optional names remain supported.

Keep the original file and use a compatible producing application if a vault
contains unsupported schema data or extensions. There is no automatic downgrade
or metadata removal. Supported historical fixtures cover v0.7.3 and v0.8.3;
compatibility with arbitrary untested extensions is not promised.

### Concurrent operations

When another process changes a vault after it was loaded, a mutation can exit
with status 6 and ask you to reload and retry. This also protects a successful
password change from an older writer. Run the command again using the current
password and reapply the intended change. A busy publication lock also returns
status 6 immediately; there is no automatic retry with an old password.

Writes create an empty `.NAME.lock` file beside the vault. Leave it in place;
its presence does not mean a process still holds the lock. The OS releases
the lock when its descriptor closes or the process exits. Do not delete lock
files while any desktop-2fa process may be using the directory. Keep the vault
directory writable and controlled by you. Updates through file symlinks and
multiply linked files are refused; use an independent regular copy. Directory
aliases are supported. Read-only commands can still load linked vaults.

### `export` - Export Vault

Exports an encrypted D2FA v1 binary vault for backup or transfer, using the
same password and retaining all entries and TOTP parameters. This is not a
plaintext JSON export, regardless of the filename extension.

```bash
d2fa export FILENAME [--force]
```

**Parameters:**
- `FILENAME`: Path where to save the exported vault
- `--force`: Explicitly allow replacing a distinct existing destination.

By default, an existing destination is preserved and the command exits with
status 6. This also applies if another process creates the destination just
before publication. Source-equals-destination, aliases identifying the source
(including hard links), and destination symbolic links (including dangling
links) are refused even with `--force`. A symbolic link in a parent directory
is allowed; source identity is still checked. I/O failures return status 1.
On filesystems without hard-link support, create-only export fails without
falling back to overwriting. Use a supported filesystem for a new export.

**Examples:**
```bash
d2fa export backup.d2fa
# Output: Exported vault to: backup.d2fa

d2fa export ~/vault_backup.d2fa

# Replace a distinct existing export deliberately:
d2fa export backup.d2fa --force
```

### `import` - Import Vault

Imports an encrypted D2FA vault from a file. Foreign Aegis/Bitwarden exports
and provisioning URIs are not accepted by this command. Experimental Python
helpers have a separate [adapter contract](import_adapters.md).

```bash
d2fa import SOURCE_FILE [--force]
```

**Parameters:**
- `SOURCE_FILE`: Path to the vault file to import

**Options:**
- `--force`: Overwrite existing vault

**Examples:**
```bash
d2fa import backup.d2fa
# Output: Vault imported from backup.d2fa

# Overwrite existing vault
d2fa import new_vault.d2fa --force
```

### `backup` - Create Backup

Creates an automatic backup of the current vault.

```bash
d2fa backup
```

**Examples:**
```bash
d2fa backup
# Output: Backup created: /home/user/.desktop-2fa/vault.backup.d2fa

# If backup already exists:
# Output: Backup created: /home/user/.desktop-2fa/vault.backup-1.d2fa
```

## Password Management

### Password Sources

Desktop-2FA supports multiple ways to provide passwords:

1. **Interactive Prompt** (default in terminal):
   ```bash
   d2fa list
   # Enter vault password:
   ```

2. **Command Line Option**:
   ```bash
   d2fa --password mypassword list
   ```

3. **Password File**:
   ```bash
   echo "mypassword" > ~/.vault_pass
   d2fa --password-file ~/.vault_pass list
   ```

### Password-file format and compatibility

`--password-file` reads **strict UTF-8 without a byte-order mark (BOM)**,
independently of the operating system's locale. It accepts one non-empty line
with either no terminator, one final LF (`\n`) or one final CRLF (`\r\n`).
Only that one terminator is removed. Leading/trailing spaces, tabs and Unicode
characters are preserved exactly, without case folding or Unicode normalization.
For example, the file bytes `b"  synthetic passphrase  \r\n"` supply the
password `"  synthetic passphrase  "`, including both leading and trailing spaces.
Save the file with an editor configured for UTF-8 without BOM; UTF-16 and files
saved in another legacy encoding are not supported.

An empty file or a file containing only LF/CRLF is rejected. Additional lines
(including a second trailing newline), embedded CR/LF, a standalone CR, a BOM
and malformed UTF-8 are rejected with status 6 and `password_error` in JSON.
Unreadable or missing files use status 1. Diagnostics never include the password
or file contents, and invalid input is rejected before vault decryption or writes.
A non-empty whitespace-only password remains non-empty; supplied passwords still
bypass interactive creation/change strength checks. This does not make such a
password strong or suitable for use.

**Transition from older releases:** both password-file readers previously used
`.strip()` with the platform's default encoding. For example, an old file
containing `b"  synthetic passphrase  \n"` could have encrypted the vault using
`"synthetic passphrase"`, without the surrounding spaces. The new reader supplies
those spaces and will fail authentication against that vault. Keep a backup and
explicitly prepare a UTF-8 file containing the **actual old password** (without
those spaces in this example), or enter that password through the prompt. For an
old file in a locale-specific encoding, explicitly re-encode the intended
password as UTF-8; merely changing an editor's encoding label is not sufficient.
Do not change the vault or reset the password to address an input-format error.

There is no automatic second attempt with a stripped, differently decoded or
normalized password. A failed unlock does not create, replace or re-encrypt the
vault. No compatibility flag or vault-format migration is needed. API and prompt
input still use their exact strings, and Argon2id receives the same UTF-8 bytes
for the same intended password. Password files are plaintext credentials: protect
their access permissions and do not include them in logs, exports or reports.

### Password Strength Enforcement

Desktop-2FA uses **zxcvbn** to evaluate password strength when creating or changing vault passwords. Configure via `~/.config/d2fa/config.toml`:

```toml
[security]
# Reject weak passwords (password score < 3)
reject_weak_passwords = false

# Warn when unlocking vault if password is weak
warn_on_weak_existing_passwords = false

# Legacy option (recognized but uses zxcvbn scoring)
min_password_entropy = 60
```

**zxcvbn Scoring:**
- **Score 0-2 (Weak)**: Easily guessable passwords like "password", "123456", "qwerty"
- **Score 3-4 (Strong)**: Resilient passwords like "Battery-Horse-Staple", "Mountain@River2024"

**Configuration Options:**
- **reject_weak_passwords**: If true, weak passwords are rejected immediately; if false (default), user is warned and can confirm
- **warn_on_weak_existing_passwords**: If true, warns when unlocking vault with weak password (non-blocking)
- **min_password_entropy**: Legacy option - presence of the option selects the existing score-3 threshold; its numeric value is not measured entropy

**Bypass:** Use `--allow-weak-passwords` or set `D2FA_ALLOW_WEAK_PASSWORDS=1` to skip strength checks.

### Password Validation Rules

Desktop-2FA enforces the following password validation rules:

1. **Empty Passwords**: Empty passwords are immediately rejected with error: `Password cannot be empty.`
   - This applies to all password input methods (interactive, `--password`, `--password-file`)
   - No entropy calculation is performed on empty passwords
   - No confirmation prompt is shown for empty passwords
   - Vault creation is blocked

2. **Password Confirmation**: Interactive creation and password change ask for confirmation; supplied password options are not confirmed
   - If passwords do not match, the command fails with status 6; run it again

3. **Password Strength**: Interactive creation/change checks weak passwords according to configuration; supplied password options bypass that enforcement

### Security Notes

- The application keeps passwords in process memory and avoids password-derived diagnostics. Python does not guarantee erasure; command arguments and external tooling can expose them.
- Use strong, unique passwords
- Consider using password managers for vault passwords
- The vault is encrypted with AES-256-GCM + Argon2
- The vault always requires the real master password for decryption
- Password authentication is mandated for every vault access

## Configuration

Desktop-2FA can be configured via `~/.config/d2fa/config.toml`:

```toml
[security]
# Reject weak passwords (zxcvbn score < 3)
reject_weak_passwords = false

# Warn when unlocking vault with weak password
warn_on_weak_existing_passwords = false

# Legacy entropy option (mapped to zxcvbn score)
min_password_entropy = 60
```

### Configuration Options

- **reject_weak_passwords** (default: false): Whether to reject weak passwords (true) or warn and allow (false)
- **warn_on_weak_existing_passwords** (default: false): Whether to warn when unlocking vault with weak password
- **min_password_entropy** (default: 60): Legacy option - recognized for compatibility; the active score threshold remains 3

The config file is optional - defaults are used if the file doesn't exist.

## Vault File Location

By default, the vault is stored at:
- Linux/macOS: `~/.desktop-2fa/vault.d2fa`
- Windows: `C:\Users\<username>\.desktop-2fa\vault.d2fa`

Only `vault init`, `list` and `add` create a missing vault. Other commands
return an error. See [Selecting the Vault
File](#selecting-the-vault-file) for custom paths and environment overrides.
For safety, vault files must be regular files no larger than 10 MiB.

## Error Handling

### Common Errors

**"Invalid vault password"**
- The provided password is incorrect
- Check for typos or use the correct password source

**"Vault file format is unsupported"**
- The file lacks the supported D2FA v1 header or uses an unsupported version
- Preserve the original; recover from a supported backup or the original providers. Initialize a separate vault only when intentionally starting over.

**"Invalid secret: not valid Base32"**
- The TOTP secret contains invalid characters
- Verify the secret from your service provider
- Example of valid Base32: ABCDEFGHIJKL2345

**"Entry 'NAME' not found"**
- The specified entry doesn't exist
- Use `d2fa list` to see available entries

**"Password too weak."**
- The vault password doesn't meet strength requirements (zxcvbn score is weak)
- Examples of weak passwords: "password", "123456", "admin2024"
- Either strengthen the password or use `--allow-weak-passwords`
- Configure requirements in `~/.config/d2fa/config.toml`

**"Password cannot be empty."**
- Empty passwords are not allowed
- Provide a non-empty password

**"Passwords do not match"**
- Confirmation password doesn't match the initial password
- Re-run the command and ensure both passwords are identical

**"Error: Cannot specify both --password and --password-file"**
- You provided both password options simultaneously
- Use only one: either `--password` or `--password-file`

**"Error: Password not provided and not running in interactive mode"**
- No password source available in non-interactive environment
- Provide `--password` or `--password-file`, or run in a terminal

**"Error: Cannot access vault directory (permission denied)"**
- You do not have permission to read/write the vault location
- Check file permissions for `~/.desktop-2fa/`
- On Linux/macOS: `chmod 700 ~/.desktop-2fa`
- On Windows: Check folder properties → Security → Permissions

## Advanced Usage

### Batch Operations

```bash
# Add multiple entries
d2fa add GitHub GitHub JBSWY3DPEHPK3PXP
d2fa add AWS Amazon ABCDEFGHIJKLMNOP
d2fa add Google Google MZXW6YTBOI======

# List all
d2fa list

# Generate codes for multiple services
d2fa code GitHub
d2fa code AWS
d2fa code Google
```

### Backup Strategy

```bash
# Regular backup
d2fa backup

# Export to external location
d2fa export ~/Documents/vault-$(date +%Y%m%d).d2fa

# Import from backup
d2fa import ~/Documents/vault-20231201.d2fa --force
```

### Migration Between Machines

```bash
# On source machine
d2fa export transfer.bin

# Transfer transfer.bin to new machine

# On destination machine
d2fa import transfer.bin
```

## Troubleshooting

### Desktop clipboard or QR operation failed

If copying a code or reading a QR image fails, you can retry the operation.
For QR import, you can also select a PNG/JPEG file instead of pasting an image.
These errors do not save an account or change the vault. If closing the window
while an operation is running, allow it to finish before the application exits.
Locking clears the displayed codes, but cannot undo a clipboard call already in
progress or remove a code from Windows clipboard history.

### Vault Not Found

If you get "No vault found" errors:

```bash
# Initialize new vault
d2fa vault init

# Or check vault location
ls -la ~/.desktop-2fa/
```

### Permission Issues

Ensure you have read/write permissions for `~/.desktop-2fa/`

```bash
mkdir -p ~/.desktop-2fa
chmod 700 ~/.desktop-2fa
```

### Forgotten Password

The application has no password-recovery service. A backup encrypted with the
same forgotten password cannot bypass that password. Weak passwords may still
be guessed offline; encryption is not a guarantee against guessing.

If you forget your password:
1. Use a backup only if you know the password that protects it.
2. Recover/reset 2FA through the original providers and their recovery codes.
3. Preserve the original vault, then intentionally create a separate vault for recovered entries.

### Version Compatibility

The current loader supports the D2FA v1 header and integer payload schema 1.
Regression fixtures pin non-empty-password vaults from v0.7.3 and v0.8.3;
this is not a promise covering every release from v0.6.0 onward. Unknown
payload fields/versions are refused without rewriting the encrypted original.

Pre-header vaults are unsupported. Preserve them and recover from a supported
backup or re-enroll with the original providers. For historical empty-password
Python API vaults, use the previous API release (the v0.8.3 case is represented
in the fixture inventory) in a separate trusted environment to open the vault
and save a copy with a non-empty password before upgrading. The current API
will not load or silently migrate such a file. Do not overwrite the original
until the recovered copy is verified. See the [fixture support table](../tests/fixtures/vaults/README.md).

Create an encrypted backup before upgrading; compatibility cannot protect
against interrupted writes or filesystem/device failure.
Create a backup with:

```bash
d2fa backup
```

### Legacy Invalid TOTP Secrets

Older versions allowed empty secrets, and their model validator admitted some
Unicode strings after converting them with `str.upper()` even though generation
could not decode the original text. These entries remain loadable and listable
without rewriting their secrets, so other valid entries remain usable. The
stored `TotpEntry` model deliberately permits these compatibility cases;
creating new records must go through `Vault.add_entry()` or the CLI/helper.

Generation refuses both cases instead of computing a code from an empty or
folded key. `code` exits with status 6 (`invalid_secret` in JSON mode); the
Textual interface shows an error and copies no code. This is a secret-validation
error, not a wrong-password error. Other malformed payloads still fail explicitly;
this is not general recovery for corrupted vaults.

To repair an entry, keep an encrypted backup, obtain valid provisioning data
from its original provider, and add a replacement under a unique name before
removing the invalid record. For example, using **synthetic provisioning data**:

```bash
d2fa --vault ./legacy-vault.bin backup
d2fa --vault ./legacy-vault.bin list --indices
d2fa --vault ./legacy-vault.bin add "otpauth://totp/Example:replacement?secret=MY&algorithm=SHA256&digits=8&period=45"
d2fa --vault ./legacy-vault.bin code replacement
# Verify the replacement against the provider before removing the invalid entry.
d2fa --vault ./legacy-vault.bin remove legacy-empty
```

Use the provider's actual algorithm, digits and period when replacing a real
entry. If the old name is ambiguous, first assign that specific record a unique
name with the indexed rename procedure below. No key is guessed, truncated,
silently substituted or automatically migrated. A malformed/empty key alone
cannot reconstruct the provider's original key.

### Duplicate Names in Vault

If you have a vault created with an older version of desktop-2fa that allowed duplicate names, you may see a warning when loading the vault:

```
Warning: Your vault contains multiple entries with the same name. Run 'd2fa list --indices', then 'd2fa rename OLD NEW --index N' to select one entry.
```

The CLI warning goes to stderr and omits record names; `code --quiet` suppresses
it. Python `Vault.load(path, password)` is silent and still returns a `Vault`.
Callers can inspect `vault.duplicate_account_names`, a sorted tuple computed from
current entries (empty after repair). The API remains compatible; only the
unsolicited printing is removed. No stored data or TOTP parameters change.

**Resolution:**
Back up the selected vault and display its current entry numbers. For example,
if `./legacy-vault.bin` contains three entries named `GitHub` at indices 1–3:

```bash
d2fa --vault ./legacy-vault.bin backup
d2fa --vault ./legacy-vault.bin list --indices
# [1] 'GitHub' ('personal')
# [2] 'GitHub' ('work')
# [3] 'GitHub' ('test')

d2fa --vault ./legacy-vault.bin rename GitHub GitHub-personal --index 1
d2fa --vault ./legacy-vault.bin rename GitHub GitHub-work --index 2
d2fa --vault ./legacy-vault.bin rename GitHub GitHub-test --index 3
d2fa --vault ./legacy-vault.bin list --indices
```

Rename keeps list order, secret bytes, algorithm, digits and period; only the
selected entry's account name and issuer change. After all duplicate names
are repaired, the warning disappears. Loading and listing do not migrate data.

Indices refer to the current full list and are not stored identifiers. List
again after additions or removals, check `OLD_NAME` and the selected number,
and avoid concurrent edits during repair. An index is range-checked and must
match the old name, but it cannot detect another process reordering identical
duplicates between commands. The default `list` output is unchanged; the
optional numbered view escapes line breaks in labels and shows no secrets.

## Contact

For questions or support, contact us at contact@desktop-2fa.org

## Command Reference

```bash
d2fa --help                    # Show general help
d2fa COMMAND --help           # Show help for specific command
d2fa --version                # Show version
d2fa                         # Show version (no args)
d2fa vault path               # Show the selected vault path
d2fa ui                       # Launch the Textual terminal UI
```

## Security Best Practices

If a command reports that the vault was written but durable completion is
uncertain, the destination may already contain the new data/password. Reload
it with the password just used before retrying; do not assume rollback or delete
it. Keep independent backups. See [platform persistence limits](persistence.md).

1. **Use strong passwords** for your vault (zxcvbn score 3-4 recommended)
   - Examples of strong passwords: "Battery-Horse-Staple", "Mountain@River2024"
   - Avoid common words, sequential numbers, keyboard patterns
2. **Keep backups** in secure locations
3. **Regularly update** desktop-2fa
4. **Verify secrets** when adding entries
5. **Use password files** for automation (with proper file permissions)
6. **Keep vault file secure** - don't share or store in insecure locations
7. **Stateless design** - every command requires explicit password authentication
8. **Use `--allow-weak-passwords`** only when necessary (testing, legacy systems)
9. **Configure password policies** in `~/.config/d2fa/config.toml`:
   - Set `reject_weak_passwords = true` for strict enforcement
   - Set `warn_on_weak_existing_passwords = true` to check existing vault passwords
10. **Test password strength** - run `d2fa vault unlock` to verify your password strength

## Support

For issues and questions:
- Check this manual first
- Review error messages carefully
- Ensure you're using the latest version
- File issues on GitHub if needed

---

*For current Windows release and channel-specific evidence, see the
[1.1 release record](release-1.1.md). Historical CLI/Textual introduction versions
do not identify the installed Windows build.*

## Documentation and verification

See the [documentation index](README.md) and [release checklist](release_checklist.md)
for current contracts and evidence. Historical reports are [archived](archive/README.md)
and do not certify current security. Examples use synthetic keys and passwords;
use a temporary selected vault when trying them. Windows redirected help output
on legacy code pages requires UTF-8 mode (`PYTHONUTF8=1`).

## Programmatic entry helpers

The existing `desktop_2fa.cli.helpers` signatures remain supported.
`add_entry(path, issuer, account, secret, password)` accepts a Base32 key,
or an otpauth URI as `issuer` with an empty `secret`; the URI label and TOTP
parameters take precedence. Helpers require an existing vault and propagate
domain exceptions. CLI prompting, output and exit-status handling remain at
the CLI boundary. Both paths share entry preparation, code generation and
rename persistence through `desktop_2fa.entry_service`, while `Vault` owns
account resolution and collision checks. No format migration is required.
