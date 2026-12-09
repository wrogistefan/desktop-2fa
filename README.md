# 🛡️ Desktop-2FA

An offline desktop authenticator for Windows 11 x64. Manage TOTP accounts in a
graphical application, import QR images and keep encrypted backups under your
control, with no cloud account required.

**[Get Desktop-2FA from Microsoft Store](https://apps.microsoft.com/detail/9PJ2PJ2TS8K3)**
— no Python installation required. See the [Windows user guide](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/windows-user-guide.md)
and [current 1.1 release record](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/release-1.1.md).

🌐 **Landing Page**: [desktop-2fa.org](https://desktop-2fa.org/)

![PyPI - Downloads](https://img.shields.io/pypi/dm/desktop-2fa)
[![PyPI version](https://img.shields.io/pypi/v/desktop-2fa.svg)](https://pypi.org/project/desktop-2fa/)
![Python versions](https://img.shields.io/pypi/pyversions/desktop-2fa.svg)
![License](https://img.shields.io/github/license/wrogistefan/desktop-2fa)
![Build](https://github.com/wrogistefan/desktop-2fa/actions/workflows/ci.yml/badge.svg)

---

## ✨ Features

Desktop-2FA is available on Microsoft Store. The Windows application includes
account search, live codes and countdowns, explicit Copy, QR image import and
encrypted backup/restore. English, Polish, German, Italian and Japanese are
supported. **About** reports your installed build version.

The Python package additionally provides CLI and Textual interfaces on Windows,
macOS and Linux. It is distributed separately from the Windows Store application.
Selected-account Watch transfer remains experimental and is not a supported
feature of the Store release; see the [transfer status](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/transfer/README.md).

| Feature | Description |
|---------|-------------|
| 🔐 **Vault Security** | AES-256-GCM encryption with Argon2id key derivation |
| ⏱️ **TOTP Generation** | RFC 6238 compliant code generation |
| 💻 **Windows GUI** | Account management, search, QR image import and encrypted backups |
| 📋 **Clipboard Support** | Explicit Copy actions for selected TOTP codes |
| 🔓 **Session Control** | CLI authenticates each command; UI reauthenticates writes and locks after five minutes without input |
| 🛡️ **Password Policy** | Configurable password strength enforcement with zxcvbn |
| 🧪 **Well Tested** | Regression tests include RFC 6238 vectors and historical vault fixtures |
| 📖 **Security Model** | Detailed threat analysis and cryptographic design documentation |
| 🖥️ **Additional interfaces** | CLI commands and Textual forms through the separate Python package |

---

## 📸 Screenshots

The Windows GUI captures below use synthetic accounts and a controlled clock.
They were captured from 1.1.0 source for the Store listing; they are illustrative,
not installed-package acceptance or a claim that every screenshot is from 1.1.1.
See the [capture method and provenance](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/assets/screenshots/store-1.1.0/README.md).

![Windows GUI account list with synthetic accounts](https://raw.githubusercontent.com/wrogistefan/desktop-2fa/60857b9cbde54cc1dad9573002027cc7cc3b9139/assets/screenshots/store-1.1.0/03-accounts-en.png)
*Search accounts, read live codes and choose Copy.*

![Windows GUI QR import with synthetic account data](https://raw.githubusercontent.com/wrogistefan/desktop-2fa/60857b9cbde54cc1dad9573002027cc7cc3b9139/assets/screenshots/store-1.1.0/05-qr-en.png)
*Import a QR image offline and review the account before saving.*

Historical [Windows 1.0 captures](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/assets/screenshots/windows-v1/README.md),
[CLI 0.10.0 captures](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/assets/screenshots/release-0.10.0/README.md) and
[Textual captures](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/assets/screenshots/textual-ui/README.md) remain available with
capture notes. They are separate from the current Windows onboarding path.

---

## 🚀 Quick Start

### Windows application

1. Install [Desktop-2FA from Microsoft Store](https://apps.microsoft.com/detail/9PJ2PJ2TS8K3).
2. Start **Desktop-2FA** from the Start menu and create or open a local vault.
3. Add an account using its setup key or a QR image, then keep an encrypted backup
   and the service's recovery codes in safe, separate places.

The app works offline after installation and account setup. Store installation
and updates need network access. Store-delivered MSIX packages are signed;
GitHub's unsigned Store-ingestion `.msix` is not a signed sideload installer.
The older [1.0.0 direct-download installer](https://github.com/wrogistefan/desktop-2fa/releases/tag/v1.0.0)
is a separate unsigned Inno package. See the [Windows guide](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/windows-user-guide.md)
for installation, recovery and channel differences.

### Python package: CLI and Textual

Requires Python >=3.11. Install the latest published Python package:

```bash
pip install desktop-2fa
d2fa --version
d2fa ui
```

Python and Store publication are separate: PyPI currently provides 1.0.0, while
the published Store update is 1.1.1. The command above does not pin an old release
or guarantee that both channels have the same version. See the
[CLI/Textual manual](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md) for command and password-file details.

### Basic Usage

```bash
# Initialize a new vault
d2fa vault init

# Add an account using the hidden Secret prompt
d2fa add

# List all entries
d2fa list

# Generate a code
d2fa code GitHub
```

The vault is stored by default at `~/.desktop-2fa/vault.d2fa`. Select a different
file for any command with the global `--vault` option, or set
`DESKTOP_2FA_VAULT` to choose one by default. An explicit `--vault` takes
precedence over the environment variable; without either, the default remains
`~/.desktop-2fa/vault.d2fa`.

```bash
# Use a separate vault for this command
d2fa --vault ./development-vault list

# Show the currently selected vault path
d2fa --vault ./development-vault vault path

# Launch the Textual terminal UI with that vault
d2fa --vault ./development-vault ui
```

URI-based add preserves algorithm, digits and period; omitted parameters default
to SHA1, 6 digits and 30 seconds. Labels are percent-decoded, and an issuer query
parameter must agree with any issuer prefix. Unsupported or contradictory
provisioning data exits with status 6 before vault access. Interactive add also
accepts a URI at the issuer prompt and skips the separate secret prompt. The URI
label supplies the account name.

Interactive `add` hides input at the dedicated `Secret` prompt; name and issuer
remain visible. Secrets/URIs passed as arguments can appear in shell history or
process inspection, and a URI pasted into the visible issuer prompt can be
echoed. Prefer a plain issuer name plus the hidden secret prompt to avoid those
exposures. See [interactive add](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md#add---add-new-totp-entry).

The additional **Textual UI** supports account management, vault
creation/unlocking, encrypted import/export/backup and password changes. Codes
refresh automatically with a countdown and validity bar. Start with `d2fa ui`;
without supplied credentials it opens a locked screen. Writes ask for a password
again; Ctrl+L or five minutes of inactivity locks the session. See the [UI guide](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md#textual-terminal-ui).

### Non-Interactive Usage

```bash
# Read a password file for a synthetic, explicitly selected test vault
d2fa --vault ./development-vault --password-file /path/to/passphrase.txt list
```

---

## 📁 Vault Lifecycle

The vault is an encrypted storage file located by default at
`~/.desktop-2fa/vault.d2fa`; use `--vault` or `DESKTOP_2FA_VAULT` to select another
path. Vault files must be regular files no larger than 10 MiB.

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

### Before Upgrading

The current loader supports vault format version 1. Future releases are not
guaranteed to support every older format. Before upgrading, create an encrypted
backup and store it securely.

Desktop-2FA 0.9.0 changes the public Python API: `Vault.save()` and
`Vault.load()` require an explicit, non-empty password. Vaults created by
earlier Python API versions with no password must be opened and re-saved with a
non-empty password using the previous release before upgrading. CLI and
Textual UI flows already require a non-empty password.

```bash
d2fa backup
```

### Vault Creation

New TOTP secrets use shared Base32 rules: ASCII case and spaces are accepted,
correct trailing padding is optional, and empty decoded keys are refused before
vault access. New records use canonical uppercase padded text with identical
decoded bytes. Existing secret text is preserved on load/save. Legacy empty or
historically admitted Unicode-folded secrets remain listable but cannot generate
codes; `code` reports `invalid_secret` with status 6. See the
[explicit repair procedure](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md#legacy-invalid-totp-secrets).

In the CLI, only `vault init`, `list` and `add` create missing vaults. Other content commands
report a missing-vault error. For creation:

1. The CLI prompts for a new password (interactive mode) or requires `--password`/`--password-file` (non-interactive mode)
2. `list` creates an empty encrypted vault; `add` creates one with the validated entry
3. Successful creation prints: `Vault created at <path>`

The Textual UI can explicitly create a vault through **Create vault**,
with password confirmation and an overwrite checkbox for existing destinations.

### Vault Loading

When a command requires a vault and it exists:

1. The CLI prompts for the existing password (interactive mode) or requires credentials (non-interactive mode)
2. The vault is decrypted and loaded
3. Authentication failure exits with status 2; other failures use the shared
   [exit-status contract](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md#exit-codes) and never report success.

### Duplicate Entry Handling

The `code` and `remove` commands resolve names case-sensitively. An exact
`account_name` match takes precedence over another entry's issuer. Without an
exact account match, a unique issuer match is accepted for compatibility.
Multiple exact account matches or multiple fallback issuer matches are rejected
with an `Ambiguous entry` error (exit status 6); the vault is left unchanged.
`code --json` reports `entry_ambiguous`. Python `Vault.get_entry()` and
`Vault.remove_entry()`, and the public code/removal helpers, use the same rule;
ambiguous lookups raise `desktop_2fa.vault.AmbiguousEntry`, a `ValueError` subclass.

The `rename` command uses the same exact-account-name/unique-issuer rule and
rejects an occupied destination account name before mutation. Ambiguity without
an explicit selector, invalid selectors and occupied destinations exit with
status 6. Both account name and issuer are updated; renaming a uniquely named
entry to itself is allowed and still updates its issuer.

For legacy duplicates, run `d2fa list --indices`, then
`d2fa rename OLD NEW --index N` using a displayed one-based entry number.
The selected entry must match `OLD` at the account-name/issuer tier that ordinary
lookup would use. Indices describe the current list order, not permanent IDs;
list again after adding/removing entries and avoid concurrent vault edits.
See [duplicate recovery](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md#duplicate-names-in-vault).

---

## 📖 CLI Commands

### Core Commands

| Command | Description |
|---------|-------------|
| `d2fa add <name> <issuer> <secret>` | Add a new TOTP entry |
| `d2fa list` | List all stored TOTP entries |
| `d2fa rename <old> <new>` | Rename an entry |
| `d2fa remove <name>` | Remove an entry |
| `d2fa code <name> [--copy\|--copy-only]` | Generate TOTP code with clipboard copy options |

### Vault Management

| Command | Description |
|---------|-------------|
| `d2fa vault init [--force]` | Initialize a new vault (`d2fa init-vault` is an alias) |
| `d2fa vault unlock` | Open vault with weak password warning (if configured) |
| `d2fa vault change-password` | Change the vault password |
| `d2fa vault path` | Show the currently selected vault path |
| `d2fa backup` | Create an encrypted backup of the vault |
| `d2fa export <path> [--force]` | Export encrypted D2FA v1; existing files require `--force` |
| `d2fa import <path> [--force]` | Import vault from file |
| `d2fa ui` | Launch the Textual terminal UI |

External-format Python helpers are described in the
[adapter contract](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/import_adapters.md); they are not CLI import modes.

### Global Options

| Option | Description |
|--------|-------------|
| `--version` | Show the installed version |
| `--password <pwd>` | Provide vault password directly |
| `--password-file <path>` | Read one UTF-8 password line without BOM; preserve spaces |
| `--vault <path>` | Select the vault file; place before the command |
| `--allow-weak-passwords` | Allow weak passwords |
| `--help` | Show command help |

Password files remove only one optional final LF or CRLF. Spaces, tabs and
Unicode remain significant. Older files read with `.strip()` may require an
explicit update to contain the actual previously used password; no alternate
password is tried automatically. See [password-file compatibility](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md#password-file-format-and-compatibility).

The `--vault` option takes precedence over `DESKTOP_2FA_VAULT`. When neither
is provided, Desktop-2FA uses `~/.desktop-2fa/vault.d2fa`. The `code` command also
supports `--json`, `--raw`, `--quiet`, `--copy`, and `--copy-only`; `--force`
is available on vault initialization and import commands.

`code --json` writes one JSON success/error object to stdout, including early
option and password errors. `code --raw` prints only the code on success.
Diagnostics and password prompts use stderr; `code --quiet` suppresses both
streams but retains the exit status. See the [output contract](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md#json-error-format).

---

## 🔒 Security

The vault uses:
- **AES-256-GCM** for authenticated encryption
- **Argon2id** for key derivation (time_cost=4, memory_cost=128MiB, parallelism=2)
- **zxcvbn** for password strength evaluation
- **Versioned header** to identify the vault format

Each CLI command that accesses vault contents authenticates separately; path
and version queries do not access vault contents. CLI `vault unlock` checks the
password without authorizing later commands. Textual keeps a decrypted `Vault`
in its application object during the unlocked session, until manual locking,
five minutes of inactivity, or exit. Writes, backup and export authenticate
again. Releasing the session does not guarantee erasure of copies in Python or
system memory. See the [security model](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/SECURITY.md#textual-session-0110).

### Password Strength Evaluation

Desktop-2FA uses **zxcvbn** to evaluate password strength when creating or changing vault passwords:

- **Score 0-2 (Weak)**: Easily guessable passwords (e.g., "password123")
- **Score 3-4 (Strong)**: Resistant to common attacks (recommended)

**Examples:**
- ❌ Weak: `password`, `123456`, `qwerty`, `admin2024`
- ✅ Strong: `Battery-Horse-Staple-Correct`, `Mountain@River*2024`, `MySecureVault#42`

**Configuration** (`~/.config/d2fa/config.toml`):

```toml
[security]
# Require strong passwords (score >= 3)
reject_weak_passwords = false  # warn but allow | true: reject weak passwords
```

When `reject_weak_passwords = false`:
- Weak passwords trigger a diagnostic warning
- User is prompted to confirm continuation
- Password acceptance is non-blocking

When `reject_weak_passwords = true`:
- Weak passwords are rejected immediately
- Command exits with error
- User must choose a stronger password

**Backward Compatibility:**
If you have `min_password_entropy` set in your config (legacy option), it is recognized and treated as equivalent to requiring zxcvbn score >= 3.

### Security Hardening
Version 0.8.2 added bounded vault loading and atomic saves; version 0.8.3 added
the early Textual UI prototype; version 0.9.0 requires explicit, non-empty
passwords in the public Python vault API:
- Empty passwords are immediately rejected with a clear error message
- Permission errors are distinguished from missing vault files
- Vault loading accepts only regular files and reads at most 10 MiB
- Vault saves use unique temporary files and atomic replacement
- Only payload schema 1 is supported; unknown versions and fields are refused
  before a vault can be rewritten and lose metadata.
- Concurrent mutations reject stale revisions under a short OS publication lock;
  status 6 asks you to reload and retry. Empty `.NAME.lock` sidecars remain beside
  vaults. File symlinks and multiply linked files are read-only.
- The CLI boundary maps failures to documented statuses and messages without exception details
- User-friendly error messages for filesystem permission issues
- CLI and cryptographic components are separate modules; this is not a process-isolation guarantee
- zxcvbn-based password strength evaluation

---

## 📚 Documentation

Start at the [documentation index](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/README.md). Historical audits and
completion reports are archived and are not current verification evidence.

| Document | Description |
|----------|-------------|
| [Current release record](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/release-1.1.md) | Store publication, exact-artifact evidence and limitations |
| [User Manual](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/user_manual.md) | Complete usage guide |
| [Security Model](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/SECURITY.md) | Detailed threat analysis and cryptographic design |
| [CLI UX Specification](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/ux.md) | UX contract and behavior |
| [Cryptography](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/crypto.md) | Security implementation details |

---

## 🧪 Testing

See [development commands](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/docs/development.md) for the project environment,
quality checks and optional coverage measurement. Test counts and coverage
change; use CI results for the exact commit rather than historical totals.

---

## 🏗️ Project Structure

```
src/desktop_2fa/
├── app/           # Windows Qt graphical application
├── cli/           # Command-line interface
├── crypto/        # Encryption utilities
├── totp/          # TOTP generation
├── ui_textual/    # Textual terminal UI
├── vault/         # Vault management
└── utils/         # Utilities
```

---

## 📄 License

Apache License 2.0. See [LICENSE](https://github.com/wrogistefan/desktop-2fa/blob/60857b9cbde54cc1dad9573002027cc7cc3b9139/LICENSE).

---

## 👤 Author

Łukasz Perek

---

## 🏆 Sponsorship

desktop‑2fa is supported through the Kilo OSS Sponsorship Program.

---

## 📧 Contact

For questions or support, contact us at contact@desktop-2fa.org

---

## 💖 Support the Project

Desktop‑2FA is an independent open‑source tool built with a focus on autonomy, transparency, and offline security.
If you find it useful and want to support ongoing development, you can do so through the platforms below:

- **Ko‑fi**: https://ko-fi.com/lukaszperek
- **Buy Me a Coffee**: https://buymeacoffee.com/lukaszperek
- **AirTM**: https://airtm.me/lukper
