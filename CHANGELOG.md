# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

- Import the already committed Watch native lifecycle correction at `4b0d132`
  without altering shared source bytes; preserve bounded pending JNI writes
  and permit authenticated close_notify to follow Desktop's existing reconnect
  policy only after native credential retention succeeds. Fatal native errors
  still close the owner. No algorithm, wire/vault format, KDF or lifetime change;
  rebuilt native artifacts and remaining paired-device acceptance are required.

- Extend the local synthetic Qt transfer gate with authenticated cancellation,
  zero-commit checks for non-save outcomes and 50-account temporary-source
  reconnect/retry/cancellation scenarios. Record stabilization gates and a
  separate PQ transition assessment; no product cryptography or wire change,
  Watch/device acceptance, publication or PQ-readiness claim is introduced.
- Keep expected Windows TCP resets during replay-test cleanup from masking the
  independent Desktop authentication-rejection assertions; no product transport
  behavior or shared native source changes.

Experimental transfer work below remains outside Windows desktop v1.0 support.
It is not a claim that the ordinary wheel or Windows installer can transfer to Watch.

### Added

- Synthetic hostile loopback authentication gate covering participant/context
  mixing, wrong role/code, point substitution, malformed TLS and disconnects;
  wired into three-host native CI. Full adversarial and paired acceptance remain open.
- Opt-in experimental host wheels with private native components, source/export/
  license checks and isolated installed Textual/OpenSSL coexistence gates.
  Ordinary wheels stay pure Python; portable Linux, publication and paired Watch
  acceptance remain separate requirements.
- Experimental Textual Watch configurator with stable multi-selection, eligibility
  reasons, escaped name previews, temporary memory-only accounts, explicit LAN/
  manual mode, masked post-PAKE code and receipt/uncertainty controls. Lock/quit
  and five-minute input inactivity clear temporary sources, including without a
  vault. Transfer remains unavailable without its private installed native
  component; compiler-free packaging and paired Watch acceptance remain pending.
- Explicit LAN transfer owner composing listener, optional discovery, initial
  authentication, serialized conversation and bound incoming RESUME. Cancellation
  registers late resources before cleanup; local lock withdraws discovery without
  waiting for native workers. Packaging and paired acceptance remain pending.
- Serialized authenticated transfer conversation connecting session policy to
  bounded frame I/O, local controls, heartbeat and receipt outcomes. Textual
  input-idle lifecycle is enforced by the configurator.
- Incoming RESUME authentication with exact participant binding, explicit native
  ownership transfer and fresh full TLS without another PAKE. Session attempt/
  lifetime and HELLO/STATUS/retry orchestration remain controller responsibilities.
- Experimental authenticated native frame stream with bounded read/write
  backpressure, exact payload preservation and stable pending-write retries.
  Session/controller ownership, RESUME and Textual integration remain pending.
- Initial incoming transfer authentication owner with bound START/PAKE ordering,
  post-PAKE_A code prompt, absolute budgets and sequential native workers through
  full TLS; no account frames, automatic retry or Textual activation.
- Opt-in OS IPv4 candidate enumeration and session-only DNS-SD advertisement
  on an explicitly selected interface, with bounded cancellation cleanup.
  Native orchestration, Textual integration and paired acceptance remain open.
- Opt-in IPv4 TCP transfer foundation with one reserved participant, bounded
  preflight/raw I/O, absolute deadlines, lossless handoff and cancellation cleanup.
  This foundation alone does not enable end-user transfer; T05 stays open.
- Pure transfer-session event/effect policy with monotonic deadlines, stale
  callback identities, matching receipt outcomes, STATUS before identical retry
  and cancellation uncertainty. No networking, UI or vault writes are enabled.
- Experimental opt-in CFFI Desktop owner with authenticated-I/O state gates,
  bounded native buffers, stable pending-write retries and synthetic host checks.
  End-user UI, binary distribution and completed T03 acceptance remain pending.
- Pinned unchanged shared Watch transfer native sources with SHA-256 provenance,
  clean-source and exact C ABI/export guards, license notices and separate host
  build/sanitizer CI. This source/build boundary adds no end-user binary package.
- Experimental UI-independent transfer v1 codecs, bounded framing and immutable
  selected-account OFFER preparation, with pinned synthetic Watch vectors.
  No listener, transfer UI/CLI or vault format change is enabled.

### Documentation

- Update transfer T07 evidence with verified PR #109/#110 and post-merge CI
  results, platform limits and deferred acceptance work. No runtime change.
- Record the unmodified Watch transfer v0.3 contract with pinned provenance,
  controlled updates, Desktop architecture/threat model, Textual integration,
  compatibility, test gates and implementation roadmap. No transfer runtime,
  CLI command or vault migration is introduced.

## [1.1.1] — 2026-12-09

Microsoft Store dependency update. The maintainer confirmed certification and
initiated Store publication; GitHub Release v1.1.1 is public. The maintainer also confirmed
Store installation/update and successful vault/account access. This is manual
owner acceptance, separate from certification and automated tests.

### Changed

- Update Windows Pydantic to 2.14.4, pydantic-core to 2.50.5 and required typing
  dependencies; raise the Python Pydantic floor to >=2.14.4,<3.
- Refresh third-party legal references and record official wheel/core identity.
  The updated core source lockfile selects PyO3 0.30.1, outside the two advisory
  ranges tracked in #171. This is not an independent Rust build reproduction or
  blanket dismissal of findings in preserved historical references.
- No vault-format, password, KDF or TOTP-parameter migration. No new Inno installer,
  PyPI publication or Watch feature is included.

Exact source, immutable package checksum, CI results and local test limitations:
[1.1 release record](docs/release-1.1.md).

## [1.1.0] ? 2026-12-09

- Windows builds retain reviewed third-party license/notice materials and
  version-matched Qt/PySide corresponding sources; packaging rejects missing or
  changed reviewed materials. Existing acceptance artifacts remain immutable.

- Microsoft Store MSIX distribution with pinned Microsoft SDK tools, validated
  Partner Center identity, verified PyInstaller payload and generated approved
  artwork. Packaged GUI launches preserve the Windows-assigned taskbar identity.
  Synthetic installed acceptance is recorded; Store-signed acceptance remains separate.
- Windows GUI builds explicitly declare PerMonitorV2 DPI awareness and verify
  the embedded executable manifest. MSIX acceptance reports inspect WACK XML
  results instead of relying on its exit code alone; new handoffs use English
  instructions.

- Microsoft Store certification completed and the maintainer initiated Store
  publication. GitHub Release 1.1.0 preserves the accepted MSIX source and bytes.
  Dependency findings remain open for the next patch; see the
  [release record](docs/release-1.1.md). No new Inno installer or PyPI release.

## [1.0.0] — 2026-12-06

Windows desktop release, accepted on clean Windows without Python.
The maintainer authorized publication on 2026-12-06, including the tested
unsigned installer. Exact artifact evidence and publication results are tracked
in #128/#158 and [the release checklist](docs/release-v1.0.md).

### Added

- Windows 11 x64 desktop authenticator with an offline per-user installer and
  standalone EXE requiring no Python. Use the approved application/window/taskbar
  icon and installer wizard artwork; include Start and optional desktop shortcuts.
- Native desktop create/open/unlock, background vault operations, password policy,
  manual/five-minute idle lock and deferred close. Startup remains locked and
  never discovers or unlocks a vault automatically.
- Searchable account lists, 50-account pagination, live TOTP codes/countdowns,
  explicit Copy, authenticated manual creation, independent service/account label
  edits and explicitly confirmed selected-row deletion. Preserve exact TOTP settings.
- Offline TOTP QR import from PNG/JPEG and explicitly pasted images, with bounded
  decoding, non-secret preview and authenticated confirmation before saving.
- Encrypted backup export and restore to new files, preserving source passwords,
  refusing occupied destinations and requiring explicit unlock after restore.
- English, Polish, German, Italian and Japanese GUI catalogs, Windows language
  detection, remembered manual override, live retranslation and English fallback.
- Settings/About with the actual application version, author, license and offline
  read-only LICENSE/NOTICE viewer; no development-preview label.
- Windows installation, first-use, account/QR and recovery guidance with synthetic
  GUI screenshots, reproducible captures and recorded source/image hashes.

### Changed

- Standardize new default vaults and generated backups on `.d2fa` across CLI,
  Textual and desktop, retaining explicit/legacy filenames without migration.
  CLI refuses ambiguous default names; desktop Create/Open suggests the shared
  `~/.desktop-2fa` directory without pre-dialog file inspection or directory creation.
- Install into per-user, version-separated payload directories. Preserve vaults
  and preferences on upgrade/uninstall, allow same-version repair and reject
  downgrade. Native Windows markers coordinate GUI startup and installer activity.
- Gate CI on verified Windows EXE/installer candidates, isolated packaged smoke,
  native guard interoperability, actual install/launch/repair/uninstall and immutable
  versioned candidate/checksum pairs. Verify pinned build inputs and Inno Setup.
- Separate tag validation from PyPI publication. Uploading requires an explicit
  manual CI run for a matching version tag with publication enabled, after full
  validation; ordinary tag pushes and manual validation runs do not publish.
- Scope documentation and GUI CI while retaining full shared-code, main and tag
  validation; incomplete or inconsistent results fail the required gate.

### Fixed

- Recover GUI worker-start, clipboard and QR image-read failures with fixed
  localized errors and retry; release operation-local password references.
- Preserve language/startup errors through queued retranslation and use source
  English when catalogs cannot be loaded.
- Preserve session/revision ownership across late results, stale writes and
  uncertain I/O outcomes; prompt for a fresh read rather than claiming rollback.
- Retain focused Return/keypad Enter/Space activation and window-close safeguards
  established by the GUI packaging and keyboard regressions.

### Security and compatibility

- Require cryptography >=51.0.1 and pin Windows builds to 51.0.1, addressing the
  seven earlier dependency advisories. This does not change Argon2id,
  AES-256-GCM parameters, vault format or historical fixture support.
- Keep CLI/Textual command and authentication contracts. The major product version
  introduces Windows desktop delivery, not a vault migration or password reset.
- The Windows installer is unsigned and accompanied by SHA256 checksums.
  Microsoft Store distribution is outside this release; SmartScreen warnings
  can vary between computers.

## [0.11.0] - 2026-11-11

### Added

- Complete Textual account/vault forms: create, unlock, add manually or from a
  masked provisioning URI, rename, remove, encrypted import/export/backup and
  password changes, with per-operation password authentication and explicit
  overwrite/removal consent.
- Searchable account rows, original row indices for duplicate repair, copy-only,
  manual/five-minute inactivity locking and keyboard navigation, with a landing-page-inspired
  dark palette and synthetic SVG/PNG documentation captures.
- Headless end-to-end UI regressions and a repeatable synthetic capture campaign.

### Changed

- Selected TOTP codes refresh automatically at period boundaries, showing an
  entry-specific countdown/progress bar without automatic clipboard writes.
- `d2fa ui` without supplied credentials starts locked and authenticates in the
  UI. Supplied password options retain pre-startup CLI failure statuses.
- UI file/KDF and clipboard operations run in workers; mutations preserve the
  displayed revision and leave session data unchanged after failed writes.
- UI secrets are masked and cleared on submit/cancel. Unexpected UI diagnostics
  exclude traceback locals. D2FA v1, cryptography and CLI command behavior are
  unchanged; no migration is needed.

### Fixed

- Raise the CLI floor to Typer 0.18.0 and explicitly require Click >=8.0.0;
  test installed wheels with minimum Typer and minimum/current Click on all
  three supported Python versions, and require these checks in the CI gate.
- Make README repository/image links absolute and pinned for PyPI, and clarify
  decrypted Textual session lifetime versus independently authenticated CLI
  commands.
- Require GitHub Actions `CI gate` on main, including administrators, while
  preserving signature/linear-history protections (repository setting).

### Maintenance

- Align package/runtime metadata and current documentation with 0.11.0; preserve
  historical release evidence and identify outstanding publication conditions.
- Derive CLI capture versions and output directories from package metadata, and
  wait for Textual startup before capturing its screen.

## [0.10.0] - 2026-10-30

### Added

- Add a repeatable synthetic CLI release campaign and English dark-terminal
  captures, with machine-readable results and explicit headless/clipboard limits.

### Changed

- Added a current documentation index and archived superseded completion/UX
  reports with original-path/hash provenance. Corrected option placement,
  password confirmation/policy descriptions and synthetic Base32 examples;
  removed stale coverage/test-count claims and the proposed unlock-window UX.

- Removed stale generated egg-info from version control and retired an unused
  duplicate requirements list and one-off README image rewrite script.
  `pyproject.toml` remains authoritative; importable skeleton modules and
  historical fixtures remain available. See `docs/repository_inventory.md`.

- CI now gates tags on quality/workflow validation, a 3-OS x Python 3.11/3.12/3.13
  test matrix, and isolated installed-wheel checks. The stable CI gate rejects
  failed/skipped jobs. Publication checks tag/version agreement and reuses
  validated artifacts. Duplicate macOS/lint workflows and unused write
  permissions were removed; pip caching, timeouts and PR cancellation added.

- CLI add flows and public helpers now share entry preparation, code generation
  and rename persistence through a small entry service. Helper signatures and
  exceptions remain compatible; `helpers.add_entry` additionally accepts an
  otpauth URI in the issuer argument with an empty secret, preserving parameters.
  Account resolution/collision rules remain in Vault; no storage format change.

### Fixed

- Development reset now creates/reuses only the repository `.venv` and never
  deletes user data or user-wide packages. Make recipes use one selected Python,
  correct tab indentation, source-only mypy and a non-mutating format check.


- Password-strength diagnostics now use fixed messages instead of rendering
  evaluator scores or feedback, preventing evaluator data from reaching CLI
  output (CodeQL alert #9). Strength thresholds and rejection rules are unchanged.

- Textual validity ticks now tolerate screen teardown while a code is active,
  avoiding a shutdown-time missing-widget exception.

- POSIX vault writes now synchronize the parent directory after publication.
  A failure after publication raises `VaultDurabilityError` (CLI status 1,
  `vault_durability_uncertain`) and explicitly reports that the destination
  was written. Windows behavior and format/KDF are unchanged. Platform and
  power-loss limitations are documented in `docs/persistence.md`.

- Textual generated/copied codes now show validity for the selected entry's
  actual period, using the same timestamp as generation. Expired codes are
  removed, selection changes clear the previous result, and copy feedback
  shows the current copied value and its remaining validity.

- Textual account labels and runtime messages now render as literal text.
  Markup-looking names such as `[/bold]` no longer crash the account list;
  selection and TOTP parameters remain unchanged.

- External adapter helpers now read Aegis `db.entries` / `info.algo` and
  Bitwarden CSV `login_totp`, sharing URI/Base32 validation and preserving TOTP
  parameters. Unsupported/encrypted inputs, malformed records and zero-token
  exports fail explicitly instead of returning misleading empty/partial data.
  CSV quoting and multiline values are preserved. Existing custom 1Password
  and FreeOTP variants are documented without claiming broad native support.
  Encrypted D2FA CLI import, storage format and cryptography are unchanged.

- Vault payload schemas now accept only integer version 1, independently of
  the D2FA binary header version. Unsupported integer versions cannot be loaded
  and rewritten. Unknown vault/entry fields are rejected rather than silently
  dropped; unsupported metadata is left intact in the original encrypted file.
  Existing optional names and supported TOTP fields remain unchanged. No format
  migration or cryptographic change is introduced.

- Vault updates now compare the loaded encrypted revision under a short OS
  publication lock. A stale writer or busy lock returns an explicit conflict
  (CLI status 6) instead of silently losing another update or restoring an old
  password. New CLI vaults and backups use create-only publication. Updates
  through file symlinks or multiply linked files are refused; directory aliases
  share the publication lock. Empty `.NAME.lock` files remain beside vaults
  intentionally. D2FA v1 and cryptographic parameters are unchanged.

- Encrypted `export` now preserves existing destinations unless `--force` is
  supplied. Create-only publication also refuses a target created concurrently.
  Source aliases and destination symbolic links are refused even with force
  (status 6); write failures return status 1. Filesystems without hard-link
  support fail safely without an overwrite fallback. CLI help now correctly
  describes binary D2FA v1 rather than JSON. `Vault.save` gains keyword-only
  `overwrite=True`, preserving normal mutation saves; the export helper gains
  keyword-only `force=False`. Format, cryptography and TOTP parameters remain
  unchanged; no migration is needed.

- Interactive `add` now hides input at the dedicated `Secret` prompt. Name and
  issuer prompts remain visible, and add success/validation messages do not
  echo the secret or complete provisioning URI. URI parse failures use a fixed
  validation message because parser exceptions can embed input. Positional secret/URI arguments
  remain supported and can appear in shell history or process inspection; a URI
  pasted into the visible issuer prompt is also echoed by the terminal. The
  manual documents these limits. Vault format, cryptography and TOTP parameters
  are unchanged.

- Password files now use a single strict UTF-8 reader without BOM. Exactly one
  optional final LF or CRLF is removed; spaces, tabs and Unicode remain part of
  the password. Empty, multiline, bare-CR, BOM and invalid-encoding files fail
  with validation status 6; read failures use status 1, without file contents in
  diagnostics. The old locale-dependent `.strip()` behavior is no longer used:
  existing files may need explicit conversion to the actual password previously
  used. There is no automatic trim/normalization fallback, password reset or
  vault migration. API/prompt password handling, strength-check scope, UTF-8 KDF
  input, D2FA v1 and cryptographic parameters are unchanged.

- `code --json` now writes exactly one success/error object to stdout, including
  option, parser, password acquisition and unexpected failures. Existing success
  fields and error statuses are preserved; new early errors use `invalid_options`,
  `usage_error`, `password_error` or `input_aborted`. Raw success prints only the
  code. Errors, warnings and password prompts go to stderr; quiet suppresses both
  streams while retaining status and requires a supplied password/password file
  instead of interactive prompting. JSON takes precedence for conflicting modes.
  `Vault.load()` no longer prints legacy duplicate warnings; the additive
  `duplicate_account_names` property exposes sorted names without changing its
  signature or return type. CLI warnings omit record names. No format migration
  or cryptographic changes are involved. Parser handling follows Typer's bundled
  or external Click types, preserving this contract across Typer versions.

- CLI failures now return consistent non-zero `ExitCode` values across add,
  list, code, remove, rename, import/export, backup, initialization, unlock,
  password change and UI startup. Authentication remains 2, missing entries 3,
  missing vaults 4, clipboard failures 5 and validation failures 6; filesystem,
  corrupted-data and unsupported-format failures use 1. Typed entry exceptions
  replace message-substring classification while remaining `ValueError`
  subclasses. CLI helpers raise failures instead of returning `False`/`None`.
  Previously silent or success-status failures now produce an error status;
  refused overwrites and invalid password input use 6. An initial missing vault
  may still be created by add/list/init; a failed load never triggers creation.
- Base32 decoding is shared by add, URI parsing, stored-model validation and
  TOTP generation. ASCII case, spaces, correct padding and omitted padding
  now work consistently; new entries store canonical uppercase padded text.
  Empty decoded keys are rejected before new-entry mutation or vault access.
  Invalid add input exits with status 6; generation from legacy invalid keys
  reports `invalid_secret` with status 6 instead of a password error. The
  Textual prototype reports this failure without generating/copying a code.
  Legacy empty and historically admitted Unicode-folded records remain
  listable with unchanged secret text for explicit repair; neither is used
  to generate a code. Valid decoded keys, RFC outputs and D2FA v1 are unchanged.
- Rename now checks destination account-name uniqueness before mutation and
  uses the same exact-name/unique-issuer resolution in the CLI, helper and
  `Vault.rename_entry()` API. `list --indices` and `rename OLD NEW --index N`
  provide explicit repair of legacy duplicates. Invalid selectors, occupied
  destinations and unresolved ambiguity exit with status 6 in the CLI.
  Renames still update both account name and issuer; a unique self-rename is
  allowed and updates the issuer. The optional one-based selector does not
  change vault format or TOTP data.
- Vault saves now reject invalid mutated data and output larger than 10 MiB
  before filesystem changes, preserving the existing file. The exact limit
  includes UTF-8 JSON and 49 bytes of D2FA v1 overhead. Python callers receive
  `VaultValidationError` (a `ValueError` and `VaultError` subclass); CLI commands
  report save-validation errors with status 6. Supported legacy entries,
  the binary format and cryptographic parameters remain unchanged.
- URI-based add now preserves algorithm, digits and period in both interactive
  and non-interactive flows. Single-URI add syntax is supported; decoded labels,
  issuer consistency and provisioning parameters are validated before vault
  access. Invalid provisioning data exits with status 6. `Vault.add_entry()`
  accepts optional keyword-only TOTP parameters with backward-compatible defaults.
- Code generation and removal now prefer an exact account name over issuer
  matches and reject ambiguous names or fallback issuers instead of selecting
  the first entry. Ambiguous CLI selections exit with status 6; Python callers
  receive `AmbiguousEntry`, a `ValueError` subclass. Matching remains
  case-sensitive and unambiguous issuer lookups remain supported.

## [0.9.0] — Vault API Password Hardening (2026-10-26)

### 🛡️ Security

- Vault API `save()` and `load()` now require an explicit, non-empty password.
  Vaults created by older API versions without a password must be re-saved with
  a non-empty password using the previous release before upgrading.
- AES-GCM authentication failures now have explicit regression coverage,
  separate from decrypted vault data validation failures.
- Security documentation now clarifies CLI password-strength warnings,
  passwordless API compatibility, and security reporting contacts.

## [0.8.3] — Early Textual UI Prototype

### 🆕 Added

- **Early Textual UI prototype**: Added `d2fa ui`, a terminal interface for
  listing vault entries, generating TOTP codes, and copying codes to the
  clipboard. The UI is at an early prototype stage and does not support entry
  management or creating a missing vault.

### 🔄 Changed

- The Textual UI uses the same selected vault path and password options as the
  CLI.

### 🐛 Fixed

- UI load failures and empty vaults now display clear messages instead of
  crashing.
- TOTP generation is shared by the UI's generate and copy actions.
- Clipboard import and runtime errors are shown in the UI.
- Corrected Textual UI imports and account-name attribute usage.
- UI button handling distinguishes load errors, empty vaults, and missing
  selections.
- Added Textual generic typing required by strict mypy checks.

## [0.8.2] — Selectable Vault Paths & Reliability

### 🆕 Added

- **Selectable vault paths**: Added global `--vault <path>` selection and the
  `DESKTOP_2FA_VAULT` environment override while retaining
  `~/.desktop-2fa/vault` as the default.
- **Vault path command**: Added `d2fa vault path` to display the selected path.

### 🔄 Changed

- Vault saves now use unique temporary files and atomically replace the destination.
- Vault loading rejects non-regular files and limits input size to 10 MiB.
- Vault-path resolution handles empty values and unknown-user `~` prefixes safely.

### 📚 Documentation

- Updated the README and user manual with the current command syntax, vault path
  selection, and the vault file-size limit.
- Refreshed CLI UX and security documentation.

## [0.8.1] — zxcvbn Password Strength Integration

### 🆕 Added

- **zxcvbn-based password strength evaluation**: Added a new module `password_strength.py` with zxcvbn integration for detecting common patterns, dictionary words, keyboard walks, dates, and repeated sequences.
- **New CLI commands**: Introduced `vault unlock` and `vault change-password` commands for vault management.
- **Typer vault command group**: Organized vault operations under a dedicated `vault` command group with subcommands.

### 🔄 Changed

- **Backward compatibility**: Mapped legacy `min_password_entropy` configuration to zxcvbn score thresholds.
- **Error handling**: Improved messaging for vault access, permission issues, and password validation.
- **CLI structure**: Reorganized command reference and updated security descriptions.

### 📦 Build

- **Dependencies**: Added `zxcvbn-python` as a project dependency.
- **Version bump**: Updated package version to 0.8.1dev.

### 📚 Documentation

- **SECURITY.md**: Added comprehensive security model documentation, threat analysis, and password strength policy.
- **README updates**: Extended with zxcvbn password strength documentation, updated CLI command tables, and links to security model.
- **Issue documentation**: Added summary and completion documents for Issue #21.
- **DOCUMENTATION_UPDATES.md**: Documented recent documentation work and scope.

### 🧪 Testing

- **Password strength tests**: Added dedicated test suite covering zxcvbn evaluation, configuration mapping, enforcement modes, vault flows, CLI behavior, and edge cases.
- **Test adjustments**: Updated existing tests with typing annotations where needed.

### 🧹 Chores

- **Issue tracking**: Introduced internal issue summary and completion reports for Issue #21.

## [0.8.0] — Modular Architecture & Clipboard Support

### 🆕 Added

#### Modular Architecture Refactor

- **Restructured into modular architecture**: The codebase has been restructured into distinct modules for better maintainability and extensibility.
- **New `app/` module**: Contains application entry points and related components.
- **New `ui/` module**: Houses UI-specific code, including main window and dialog implementations.
- **Enhanced modularity**: Core components (crypto, totp, vault) remain shared, while application layers are now properly separated.

#### Clipboard Support in CLI

- **New clipboard options for `code` command**: Added `--copy` and `--copy-only` flags to automatically copy generated TOTP codes to the system clipboard.
- **Cross-platform clipboard handling**: Implemented robust clipboard support using `pyperclip` with proper error handling for systems without clipboard access.
- **User-friendly feedback**: Clipboard operations provide clear success/failure messages without disrupting normal command flow.
### 🔄 Changed
- **Project structure**: Reorganized source code into more logical modules (`app/`, `cli/`, `ui/`, etc.) for improved code organization.
- **Dependencies**: Added `pyperclip==1.8.2` for clipboard functionality.
### 📚 Documentation

- Updated README.md with new modular architecture details and clipboard support.

- Updated project structure diagram to reflect new module organization.
- Added Kilo OSS Sponsorship acknowledgment.

---

## [0.7.3] — DEF-02 PermissionDenied Fix

### 🐛 Fixed

#### DEF-02: PermissionDenied Not Caught During Vault Creation (HIGH)

When creating a new vault (when vault file doesn't exist), the CLI would attempt to save the vault file. If the directory was not writable, `vault.save()` raised `PermissionDenied`, but this exception was NOT caught in the "create new vault" paths, resulting in a full Python traceback.

- Added `try/except PermissionDenied` blocks around all `vault.save()` calls in vault creation paths
- Functions fixed:
  - `add_entry_interactive()`
  - `list_entries()` (both vault creation paths)
  - `add_entry()` (both vault creation paths)
  - `init_vault()` (already had the fix)
- Users now see: `Cannot access vault directory (permission denied).` instead of a traceback

### 📚 Documentation
- Updated CHANGELOG with DEF-02 fix details
- Updated version to 0.7.3

---

## [0.7.2] — Security & Reliability Patch

### 🛡️ Security Fixes

#### DEF-01: Empty Password Hard-Rejection (CRITICAL)

Empty passwords are now immediately rejected with a clear error message. Previously, empty passwords could be accepted during vault creation, bypassing entropy calculations and confirmation prompts.

- Added immediate validation for empty passwords in `get_password_for_vault()` function
- Empty passwords are rejected before any entropy calculation
- Error message: `Password cannot be empty.`
- Applies to all password input methods: interactive prompts, `--password` flag, and `--password-file`

#### DEF-02: PermissionError Handling (HIGH)

Permission errors are now properly distinguished from vault-not-found errors. The application no longer treats permission denied errors as missing vault files, preventing unnecessary password prompts and vault creation attempts.

- Added `PermissionDenied` and `VaultNotFound` exception classes for precise error handling
- `Vault.load()` now distinguishes between `FileNotFoundError` and `PermissionError`
- `Vault.save()` properly handles `PermissionError` with user-friendly messages
- On permission errors, the CLI:
  - Does NOT prompt for password
  - Does NOT attempt to create a vault
  - Shows: `Error: Cannot access vault directory (permission denied).`
  - No Python stack traces are shown to users

### 📚 Documentation
- Updated RELEASE_NOTES.md with detailed security fix documentation
- Updated README.md for version 0.7.2
- Added password validation rules section to user manual
- Added permission denied error handling documentation

### 🧪 Testing
- Updated `test_vault_load_file_not_found` to expect new error message
- All 187 tests pass

---

## [0.7.1] — Security Patch

### 🛡️ Security Hardening
- Fixed a CodeQL-reported issue where sensitive information could be exposed through printed output.
- Improved output sanitization to ensure no secrets or password-related data appear in logs or CLI messages.
- No functional changes.

---

## [0.7.0] — Vault Semantics & Deterministic UX

### ✨ New Features
- **Explicit Vault Initialization**: Introduced clear separation between vault creation and loading
- **Deterministic Vault Creation Messages**: Vault creation now always prints `Vault created at <path>` regardless of interactive mode
- **Rename Safety**: Added duplicate detection to `rename` command to prevent ambiguous operations

### 🛡️ Security & UX Improvements
- Removed silent vault creation in all modes
- Vault creation is now explicitly announced with the vault path
- Rename command aborts when multiple entries match the target name, ensuring deterministic behavior
- Missing or invalid password now exits cleanly with `typer.Exit(1)`

### 🐛 Fixed
- **#9**: Rename semantics now abort when duplicate entries exist
- **#5**: Explicit vault initialization with clear user feedback

### 🧪 Testing
- Added regression tests for rename with duplicates (abort)
- Added regression tests for rename with no duplicates (success)
- Added regression tests for vault lifecycle (creation, loading, password handling)

### 📚 Documentation
- Added "Vault Lifecycle" section to README
- Documented vault creation and loading behavior
- Documented duplicate entry handling
- Updated CHANGELOG with 0.7.0 release notes

---

## [0.6.6.2] — Security Fix

### 🛡️ Security Hardening
- Fixed a CodeQL-reported issue where an exception message could leak sensitive information when reading a password file failed.
- Removed password file path from error messages to prevent information disclosure.

---

## [0.6.6.1] — 2026-01-05

## [0.6.6] - 2026-01-05

### 🐛 Fixed
- **UX-001 Critical**: Non-interactive `d2fa list --password` no longer creates vault silently
- **UX-008 Medium**: "Vault created." message is now always printed regardless of interactive mode
- **UX Contract Update**: Added new principle: "All state-mutating operations MUST emit confirmation messages regardless of interactive mode."

### 🧪 Testing
- Added regression test `test_list_entries_noninteractive_creates_vault_with_messages`
- Added regression test `test_add_entry_noninteractive_creates_vault_with_messages`

### 📚 Documentation
- Updated docs/ux.md with new UX contract principle
- Updated version to 0.6.6 in all documentation

## [0.6.5] - 2026-01-04

### 🔄 Vault Entry Identification
- **Unique Identifier**: Established `account_name` as the unique identifier for TOTP entries
- **Rename Command**: Implemented `d2fa rename <old> <new>` to rename entries, updating both account name and issuer
- **Migration Warning**: Added detection and warning for vaults with duplicate names from older versions
- **Double Naming Resolution**: Users can now resolve naming conflicts using the rename command

### 🛡️ Security Cleanup
- **Removed Unlock Timeout**: Eliminated misleading unlock timeout feature that had no effect in stateless CLI
- **Stateless Design**: Enforced that every command requires explicit password authentication
- **Codebase Cleanup**: Removed all unlock-related logic, variables, and dead code
- **Test Cleanup**: Removed tests referencing unlock timeout behavior

###  Documentation
- Updated user manual to reflect current vault logic and entry identification
- Documented the rename command and its usage
- Explained migration implications for vaults with duplicate names
- Removed all references to unlock timeout and session-based behavior
- Updated manual version to 0.6.5

### 🛠️ CI Improvements
- Added full matrix CI workflow for Linux, macOS, and Windows with Python 3.12
- Streamlined CI steps for faster, deterministic builds

## [0.6.4] - 2026-01-04

### 🎨 CLI Output Standardization
- **Fixed Rich markup in Typer prompts**: Eliminated literal "[cyan]..." output by separating Rich rendering from Typer input prompts
- **Standardized colored output**: Enforced single Rich-first pattern for all CLI output using `rprint(Text(message, style="color"))`
- **Color palette normalization**: Consistent use of cyan (prompts), green (success), yellow (warnings), red (errors), white (info), bold white (headers)
- **Regression test added**: `test_no_rich_markup_in_prompts()` prevents future introduction of markup in prompts
- **Preserved all existing logic**: No changes to password validation, vault behavior, or command semantics


## [0.6.3.1] - 2026-01-04

### 📚 Documentation
- Updated documentation for password handling fix to clarify security requirements.

---

## [0.6.3] - 2026-01-04

### 🛡️ Security Hardening
- **Vault Unlock Security**: Ensured `.vault-unlocked` file contains only timestamp (mtime) with no sensitive data storage.
- **Password Requirement Enforcement**: Vault unlock timeout requires explicit password provision via `--password` or `--password-file` options.
- **Regression Test Added**: `test_unlock_timeout_does_not_bypass_password()` ensures unlock status never bypasses password requirements.

### ✨ New Features
- **Interactive `d2fa add` improvements**: Secret input is now visible (not hidden) for better user experience. Issuer prompts use Rich formatting for cyan color rendering.
- **Password strength enforcement**: Configurable password policy via `~/.config/d2fa/config.toml` with entropy checking and warnings/rejection.
- **CLI bypass flags**: `--allow-weak-passwords` flag and `D2FA_ALLOW_WEAK_PASSWORDS=1` environment variable to skip password checks for testing/legacy scenarios.

### 📚 Documentation
- **User manual updates**: Comprehensive documentation of unlock timeout behavior, password strength configuration, new CLI options, and error messages.
- **Security clarifications**: Clear explanations that vault always requires the real master password for decryption.

### 🐛 Fixed
- **Type annotations**: Fixed MyPy errors for generic dict types.
- **Code formatting**: Applied Black formatting to maintain code style consistency.

### 🧪 Testing
- **All tests pass**: 163 tests passing with full coverage maintained.
- **CI compliance**: Ruff, Black, MyPy, and pytest all pass successfully.

---

## [0.6.2] - 2026-01-03

### 🐛 Fixed
- **CI workflow issues**: Fixed Ruff linting errors, Black formatting issues, and MyPy type checking errors to ensure all CI checks pass
- **Test failures**: Corrected test cases for malformed JSON validation and added proper password handling in vault load tests

### 📚 Documentation
- Added prominent vault format incompatibility warning to README.md, CHANGELOG.md, docs/crypto.md, and docs/ux.md
- Clarified that vaults created prior to 0.6.0 are not compatible with 0.6.0+

---

## [0.6.1] - 2026-01-03

### 📚 Documentation
- Added prominent vault format incompatibility warning to README.md, CHANGELOG.md, docs/crypto.md, and docs/ux.md
- Clarified that vaults created prior to 0.6.0 are not compatible with 0.6.0+

---

## [0.6.0] - 2026-01-03

### 🛡️ Security Audit Completion
- Completed Phase 5: Cryptography Parameter Audit
- Updated Argon2id parameters: time_cost=4, memory_cost=128 MiB, parallelism=2
- Documented cryptographic contracts and parameters
- Validated AES-GCM usage and nonce handling
- Added comprehensive test matrix for vault security phases

### ⚠️ Vault Format Breaking Change
Starting with desktop‑2fa 0.6.0, the vault file format has been fully audited and stabilized as part of the Vault Security Audit (Phases 1–5).

This audit introduced a strict, versioned vault header and hardened cryptographic parameters.

As a result:

Vaults created with versions prior to 0.6.0 are not compatible with 0.6.0+.

Older vaults did not include:

- a version field in the header,
- the finalized magic header (D2FA),
- the audited Argon2id parameters,
- the stable ciphertext layout introduced after the audit.

Because these fields are now required for safe parsing and forward compatibility, vaults created before the audit cannot be imported by current versions of the application.

This is intentional and was required to guarantee:

- deterministic parsing rules,
- safe rejection of malformed or ambiguous vaults,
- future‑proofing for format evolution,
- cryptographic correctness validated in the audit.

#### What this means for users
If your vault was created with 0.5.6 or earlier, it will be rejected as "unsupported format".

You will need to initialize a new vault using `d2fa init-vault`.

All vaults created with 0.6.0 and later include a versioned header and will remain compatible with future releases.

#### Why no automatic migration?
The pre‑audit vaults lacked the metadata required to safely migrate them:

- no version field → impossible to reliably detect layout,
- inconsistent Argon2id parameters → unsafe to reinterpret,
- no stable header → cannot distinguish valid vaults from corrupted files,
- ciphertext structure changed during the audit.

Attempting to "guess" the format would introduce ambiguity and weaken the security guarantees established by the audit.

#### Going forward
From 0.6.0 onward:

- every vault includes a versioned header,
- the format is stable and forward‑compatible,
- future changes will be handled through explicit version bumps,
- no further breaking changes are expected.

This ensures that vaults created today will remain readable in all future versions.

### 🐛 Fixed
- **CI workflow issues**: Fixed import sorting and code formatting to pass Ruff and Black checks
- **Test failure**: Corrected `test_cli_import` to use `--force` flag when importing into existing vault

### 📊 Quality Improvements
- Created tests/vault_matrix.md with complete security test coverage
- All CI checks now pass: Ruff linting, Black formatting, MyPy type checking, and full test suite
- Codebase fully compliant with project's code quality standards

---

## [0.5.6] - 2026-01-01

### 📦 Maintenance
- Sync version with PyPI release.

---

## [0.5.5.2] - 2026-01-01

### 📊 Quality Improvements
- Clarified test coverage: Remaining uncovered lines are standard success-path print statements already exercised by tests but not detected by the coverage tool. No complex mocking or artificial test cases were introduced to inflate coverage.

---

## [0.5.5.1] - 2026-01-01

### 🐛 Fixed
- **Vault initialization**: `Vault.load()` now creates and saves an empty vault file if none exists
- Resolves issue where CLI commands like `list` and `add` failed silently due to missing vault file
- Method now requires a password to persist the vault

### ⚠️ Notes
- This introduces a side-effect in `load()` — consider separating creation logic in future
- TODO: Refactor `load()` → `ensure_vault()` to separate concerns

---

## [0.5.5] - 2025-12-31

### 🛡️ Security Enhancements
- Implemented secure vault password system with mandatory user passphrase
- Added CLI flags --password and --password-file for password input
- Interactive prompt for password entry

### Added
- Importers for popular TOTP formats: Aegis JSON, Bitwarden CSV, 1Password CSV, otpauth URI, FreeOTP XML

---

## [0.5.4] - 2025-12-30

### 📊 Quality Improvements
- Achieved 100% test coverage across all modules
- Removed duplicate Python version badge from README
- Added comprehensive tests for CLI interactive features and error handling

---

## [0.5.3] - 2025-12-30

### 🛡️ Security & Validation Improvements
- Added input validation for `add` command to prevent adding entries with invalid Base32 secrets or empty issuer names
- Improved user experience by providing clear error messages for invalid inputs

### Added
- Official support for Python 3.13
- PyPI monthly downloads badge in README

---

## [0.5.1] - 2025-12-30

### 💻 CLI Enhancements
- Added `--version` option to display app version
- Running the app without arguments now prints the version
- Made `add` command interactive: prompts for issuer and secret if not provided as arguments

---

## [0.5.0] - 2025-12-30
### 🔄 Major Changes
- Migrated vault system to Pydantic v2 for data validation and type safety

### 🏦 Vault Improvements
- Introduced `TotpEntry` and `VaultData` Pydantic models
- Automatic validation of Base32 secrets and positive periods
- Enhanced data integrity with structured models

### ⏱️ TOTP Generator Updates
- No changes, remains RFC 6238 compliant

### 💻 CLI Updates
- Changed `generate` command to `code` for consistency
- Updated entry identification to use `account_name`
- Improved error handling and validation

### 🧪 Testing Improvements
- Achieved 100% test coverage across all modules
- Added tests for new Pydantic models and validation

### 🧹 Internal Cleanup
- Refactored vault implementation to use Pydantic models
- Updated dependencies to include Pydantic v2

### 💥 Breaking Changes
- Vault format changed from custom dict to Pydantic models
- CLI command `generate` renamed to `code`
- JSON export/import format updated to match new models
- `entry.name` replaced with `entry.account_name`

## [0.4.1] - 2025-12-29
### Improved
- Added missing docstrings across the entire codebase.
- Standardized all docstrings to Google-style format.
- Ensured consistent English-language documentation throughout the project.
- Improved clarity and maintainability of crypto, vault, TOTP, and CLI modules.
- Translated remaining non-English comments to English.
- Enhanced developer experience and future documentation generation readiness.

### Notes
This release contains no functional changes. It focuses entirely on documentation quality, readability, and internal consistency.


## [0.4.0] — 2025-12-28

### 🔐 Vault encryption overhaul
- Migrated vault storage to AES-GCM encryption with Argon2 key derivation
- Removed legacy plaintext `storage.py` module
- Vault now saves as binary `.bin` file in `~/.desktop-2fa/vault`
- Backup created automatically as `vault.backup.bin`

### 🧪 Full CLI test coverage
- Added complete test suite for CLI commands: add, list, remove, rename, export, import, backup
- All edge cases and error paths covered
- CLI now fully deterministic and testable

### 🔢 RFC-compliant TOTP generator
- Supports SHA1, SHA256, SHA512
- Configurable digits and period
- Fully tested with deterministic outputs

### 🧼 Codebase cleanup
- Applied `ruff`, `black`, and `mypy` across all modules
- Removed dead code and unused imports
- CI now runs on Python 3.11 and 3.12

### 📊 Coverage milestone
- Achieved 99% test coverage across all modules
- Vault, CLI, crypto, and TOTP fully covered


## [0.3.0] – 2025‑12‑28

### Added
- Full CLI command set: `list`, `add`, `code`, `remove`, `rename`, `export`, `import`, `backup`.
- Encrypted vault implementation using AES‑256‑GCM and Argon2.
- RFC 6238‑compliant TOTP generator.
- Comprehensive test suite covering CLI, crypto, storage, and models.
- New CI workflow with pytest, mypy, ruff, and black.
- Development installation via `pip install -e .`.

### Fixed
- Mypy configuration detection in CI.
- CLI inconsistencies after project restructuring.
- Removed outdated entry point `desktop_2fa.app.main:main`.

### Changed
- Unified CLI entry point: `desktop-2fa = desktop_2fa.cli.main:app`.
- Cleaned up project structure and module layout.
- Updated documentation and usage examples.

### Removed
- Deprecated modules and unused entry points.

## [0.2.1] – 2025-12-27
### Added
- Fully automated PyPI publishing workflow (GitHub Actions).
- Signed Git tag for secure release distribution.
- Synchronized versioning across pyproject.toml, desktop_2fa.__version__, and Git tag.

### Changed
- Updated internal version to match the published package.
- Improved consistency between package metadata and runtime version.

### Fixed
- Resolved version mismatch where Python imported an older module copy.
- Eliminated stale Windows Store Python site-packages conflicts.
- Ensured clean installation from PyPI (pip install desktop-2fa now reports correct version).

---

## [0.2.0] – 2025-12-27
### Added
- First official release prepared for publication on PyPI.
- Stable package build (sdist + wheel) passing all local tests.
- GPG‑signed release tag for distribution integrity.
- GitHub Actions workflow for automated PyPI publishing.

### Changed
- Cleaned and unified project structure and build configuration.
- Updated and aligned project metadata in `pyproject.toml`.

### Fixed
- Removed all TestPyPI‑related issues and 403 errors caused by sandbox limitations.

---

## [0.1.1] – 2025-12-27
### Added
- Complete project layout under `src/`.
- TOTP generator compliant with RFC 6238.
- Argon2 key derivation and AES‑GCM encryption pipeline.
- Vault model, serialization logic, and secure storage layer.
- Full test suite (crypto, TOTP, storage, vault).
- Tooling configuration: Ruff, Black, mypy (strict mode).
- Initial GitHub Actions workflow for packaging and testing.

### Changed
- Refactored codebase for clarity, maintainability, and CI compatibility.

---

## [0.1.0] – 2025-12-26
### Added
- Initial project scaffold and directory structure.
- Minimal TOTP and storage prototype.
