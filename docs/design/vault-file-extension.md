# Vault filename extension: .d2fa

Status: compatibility policy approved and Windows preview accepted by the maintainer
on 2026-12-04. Final automated results are tracked in the delivery PR linked from #142.
Issue: [#142](https://github.com/wrogistefan/desktop-2fa/issues/142).
Branch: `feat/vault-d2fa-extension`. One issue, one implementation PR.

## Release contribution and boundaries

A consistent, recognizable encrypted-vault filename contributes directly to Windows
v1.0 onboarding, file dialogs and backups. Standardize names only. Do not change
headers, payload schemas, encryption, KDF, atomic publication or the public Vault API.
The current desktop loader accepts header version 1 and payload schema 1; this task
does not add version 2 support. An extension does not prove validity or compatibility.
Watch communication, transfer and synchronization remain out of scope.

## Repository inventory (pre-change baseline)

| Area | Current behavior | Required work |
| --- | --- | --- |
| `cli/helpers.py:resolve_vault_path` | explicit argument, environment, then `~/.desktop-2fa/vault` | shared filename constants and agreed legacy fallback |
| `cli/main.py`, `cli/commands.py` | shared resolver; explicit paths used verbatim | preserve precedence and existing user-selected paths |
| `ui_textual/app.py`, `operations.py` | CLI-selected path; operations reuse CLI commands | same policy, no second resolver |
| `cli/commands.py:_get_backup_path` | `.backup.bin`, `.backup-1.bin` | `.backup.d2fa`, `.backup-1.d2fa`, retain no-overwrite publication |
| `ui_textual/forms.py` | backup description names `.backup.bin` | update description |
| `app/vault_window.py:choose_file` | native dialogs filter `.bin`; selected path unchanged | `.d2fa` save default and open filter with legacy/all-files access |
| `app/translations/{en,pl,de,it,ja}.{ts,qm}` | localized `.bin` dialog filter | update and compile all five catalogs |
| `vault/vault.py` | authenticates content, not filename; temp/lock paths derive from actual name | no extension enforcement in storage layer |
| CLI export/import | explicit destination/source, existing overwrite guards | recommend `.d2fa`; do not silently redirect explicit paths |
| Docs, capture/build/smoke scripts | mixed extensionless and `.bin` examples | audit user-facing examples; preserve intentional legacy demonstrations |
| Tests and historical fixtures | synthetic arbitrary filenames, immutable binary fixtures | add policy/integration regressions; do not rename/regenerate historical fixtures |

## Approved compatibility policy

- New default: `~/.desktop-2fa/vault.d2fa` when no legacy default exists.
- If only the legacy default `vault` exists, continue using that exact path. No rename,
  copying, re-encryption or migration on startup.
- If both default names exist, stop with an actionable ambiguity error and request an
  explicit path; never silently choose one vault or create a replacement.
- Explicit `--vault` and `DESKTOP_2FA_VAULT` retain exact-path semantics, even for
  extensionless or `.bin` files. Existing files remain readable and writable.
- GUI creation suggests `vault.d2fa` and appends `.d2fa` when the selected filename
  has no suffix. Keep an explicitly supplied suffix unchanged. Opening never appends
  or rewrites a filename; legacy and all-files access remain available.
- Newly generated backups use `.backup.d2fa` and numbered variants. Explicit exports
  retain the supplied destination; documentation recommends `.d2fa`.
- Keep suffix changes out of the Vault loader/writer. Renaming a closed vault changes
  only its name; do not imply that it upgrades or converts the encrypted format.

Directories and broken symlinks occupy their names, even though they are not valid
vault files. Normal file validation rejects invalid targets; the resolver must not
silently pick a new default instead. If the home directory cannot be determined,
CLI reports a fixed actionable error and accepts an explicit path; it never falls
back to a temporary directory. Version/no-argument calls remain available.

## Implementation order and verification

1. Approve the compatibility policy; introduce shared filename constants and resolver
   behavior with tests for explicit/environment precedence, absent defaults, legacy-only,
   both-present and unreadable/non-regular paths. Avoid existence checks that treat an
   inaccessible legacy file as absent and authorize a fresh default unintentionally.
2. Adopt backup naming and GUI defaults/filters, preserving overwrite, revision and
   failure protections. Update Textual wording and all five translation catalogs.
3. Update current examples, onboarding, changelog and roadmap. Do not change historical
   binary fixtures or unrelated transfer implementation.
4. Test CLI/Textual/GUI paths, backup collisions, legacy access, same-byte renamed
   synthetic supported vaults, wrong passwords, malformed content and unchanged files
   after refused writes. Run full regression for shared path/storage integration, plus
   Ruff, Black, mypy and translation/package checks. Manually verify native Windows
   save/open extension behavior and standalone build before acceptance.

## Cross-repository review

Compared the shared security section of `desktop-2fa-watch/AGENTS.md` read-only on
2026-12-04: it has the same requirements to preserve authenticated data, assess
compatibility and avoid assuming identical storage formats. No shared security-rule
change is necessary. Watch's extension expectation is maintainer-provided context,
not evidence of binary format compatibility. No Watch files or protocols are changed.

## Analysis validation

Inspected source path resolution, CLI backup/export, Textual wiring, native GUI file
selection, catalogs, historical fixture policy, roadmap and documentation examples.
Runtime implementation now follows the approved policy. No cryptographic or vault-format
changes were made. Focused integration run: 286 passed (Windows/Python 3.13);
The delivery PR records full regression results, including additional
historical-extension and default-launch cases. Ruff, Black and mypy passed. The maintainer confirmed the instructed `.d2fa` save / legacy `.bin` open test
on Windows without Python on 2026-12-04.


## Windows preview evidence

The complete app folder and `TEST-PL.txt` are delivered as
`dist/vault-d2fa/Desktop2FA-D2FA-win11-x64.zip` (58,069,687 bytes).
- ZIP SHA-256: `c198ba75920bd8ee0836fdb5b7590e66b5413975f349676d9a18b384e5bfb083`.
- EXE SHA-256: `284d4aade91946c13ff4efd9ce6b7d50f58bbad60e0da2fa8c98aa18985b7bdb`.
- Native frozen startup and normal close passed (exit 0).
- All ten packaged TS/QM files match this checkout. All 30 packaged application
  modules originate in this checkout, including the shared filename-policy module.
- This is a development GUI preview, not the final installer or a bundled CLI.
