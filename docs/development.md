# Development tools

The [Windows executable build](windows-executable.md) defines the product onedir
build, pinned inputs, Windows version resources and packaged-payload checks.
It is separate from the historical feature-preview scripts. The
[per-user Windows installer](windows-installer.md) packages that verified payload
with Inno Setup and documents clean-host lifecycle checks.

The experimental [shared transfer native boundary](../native/README.md) has
separate developer source/ABI/build gates. Ordinary vault/TOTP use does not
load this library or require a compiler/source checkout.

The [Desktop-to-Watch transfer roadmap](transfer/README.md) defines the future
UI-independent layer and Textual-only integration. Implement it only after its
documentation PR merges; use the pinned contract and synthetic data throughout.

Use Python 3.11 or later and a repository-local virtual environment. On Windows,
the maintained commands are run from the repository root:

```powershell
.venv/Scripts/python.exe -m pip install --editable ".[dev]"
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m ruff check .
.venv/Scripts/python.exe -m black --check .
.venv/Scripts/python.exe -m mypy src
```

`dev-reset.sh` retains its historical name for callers, but now only creates or
reuses the repository `.venv` and installs development dependencies there. It
requires Bash and a Python interpreter with `venv`/pip (`python3` by default;
override the bootstrap executable with `PYTHON`). It supports POSIX Bash and
Git Bash on Windows, including Windows `.venv/Scripts/python.exe`. It does not
delete personal vault/config files, global entry points/packages, or existing
environments. Invalid environments are preserved and reported as errors. It
does not change the current shell's activation or command cache. There is no
destructive cleanup option and no data recovery step is needed.

GNU make is optional. `make check-all` runs lint, format verification, source
type checking and tests without auto-formatting or fixing files. It selects
the repository environment when available; override with `make PYTHON=python`.
`make lint-fix` and `make format` explicitly modify source files. Use `make -n`
to inspect recipes. Coverage is available through `make test-cov` and
`make test-cov-html`. Dependencies and tool pins come from `pyproject.toml`.

Tooling regression tests run the reset script only in a temporary synthetic
home/project with stubbed Python/pip commands and sentinel data. Do not run
historical reset scripts against your actual home directory.

For workflow changes, also run `python scripts/check_workflows.py` with the
project interpreter (on Windows, `.venv/Scripts/python.exe`). This downloads
the pinned upstream actionlint binary, verifies its checksum and validates
workflow syntax. See the [CI contract](ci.md) for the full graph and supported
OS/Python matrix. Application runtime remains offline; this development check
requires network access.

## README links in package descriptions

The README is also rendered on PyPI. Repository documentation and image links
must be absolute HTTPS URLs pinned to a full commit SHA, as required by
`tests/test_readme_links.py`. A pin identifies a reviewed documentation snapshot;
it does not have to equal the commit containing the README edit.

When updating linked guidance:

1. Commit and review the target documentation first. Choose that existing commit's
   full SHA; never substitute a guessed future merge SHA.
2. Update the affected README pins in a later documentation commit. Verify every
   target exists in the pinned commit, and check relevant fragment anchors.
3. Run `.venv/Scripts/python.exe -m pytest -q tests/test_readme_links.py` and
   `git diff --check`. Confirm only the intended documentation changed.
4. Check branch protection before choosing the merge method. `main` requires
   linear history. Prefer pins to reviewed snapshots already on `main`; rebase
   or squash can replace the original PR commit IDs.
5. If an approved pin references an original PR commit, retain a remote branch
   containing it after merge. Do not delete, rebase or force-push that branch
   while published README copies depend on those pins. A later documentation
   change can repin to a verified snapshot on `main`; account for previously
   published package descriptions before removing the retained branch.

For PR #175, retain `docs/product-consistency-audit` containing the README target
`60857b9cbde54cc1dad9573002027cc7cc3b9139`. The approved rebase merge preserves
linear history on `main`; it does not promise that the original pin is an
ancestor of `main`. The retained branch keeps that reviewed snapshot reachable.

Pins do not automatically follow future changes. Recheck affected pins during
documentation updates and release preparation; do not rewrite historical
provenance links merely to make every URL use the same SHA.

## Contributor instructions

The repository's [AGENTS.md](../AGENTS.md) defines the active contribution and
security requirements. The retained [global instruction reference](codex/global-AGENTS.md)
and [Watch instruction reference](codex/watch-AGENTS.md) provide context; they do
not automatically synchronize with local settings or the separate Watch repository.

## Synthetic Textual captures

Run `.venv/Scripts/python.exe -m scripts.capture_textual --output assets/screenshots/textual-ui`
to exercise the 0.11.0 Textual UI with temporary synthetic data and save SVG screens
plus a JSON report. PNG rendering uses the existing local-browser renderer.
See [capture instructions and limits](../assets/screenshots/textual-ui/README.md).
This tool never accesses the default vault or system clipboard.

## GUI language foundation (v1.0 development)

Install the optional GUI development dependencies with
`.venv/Scripts/python.exe -m pip install ".[dev,gui]"`. Run
`.venv/Scripts/python.exe scripts/compile_gui_translations.py` after editing the
five TS catalogs; commit matching QM resources. Run the GUI language tests with
Qt installed so optional tests execute rather than skip. No GUI dependency is
required for ordinary CLI use.

`scripts/gui_language_preview.py` is a neutral technical preview with temporary
non-secret settings by default, not the production GUI. The Windows build script
`scripts/build_gui_language_preview.ps1` also needs the pinned PyInstaller tools
from `scripts/gui-spike-requirements.txt`. See
[localization requirements and evidence](design/localization.md) for behavior,
synthetic test paths and current limits.

## Current GUI source run

With `.[dev,gui]` installed, launch the Windows GUI from source using
`.venv/Scripts/python.exe scripts/gui_shell.py` or the separate installed
`desktop-2fa-gui` entry point. It supports explicit file selection, create/unlock,
accounts/live codes, QR image import, encrypted backups, language selection and
session locking. It never opens the default CLI vault automatically. Source
execution is not acceptance of an installed Store package.

For the product build, follow the [Windows executable instructions](windows-executable.md)
and [MSIX release process](msix-release.md). The older `scripts/build_gui_vault.ps1`
creates a historical feature-preview onedir. See [flow, screenshots and acceptance limits](design/gui-vault.md)
and [security/lifetime analysis](gui-vault-security.md). Tests must use temporary
paths and synthetic credentials; do not test against a user's vault.

## Transfer adapter development

See the [experimental CFFI owner](../native/adapter.md) for explicit trusted-binary
loading and synthetic host tests. No compiler is required for normal vault/TOTP
use; transfer binaries are not yet distributed to end users.

### Manual-account desktop preview

Use `./scripts/build_gui_vault.ps1 -Preview AddAccount` from the checkout root
with the existing approved GUI/PyInstaller environment. Its TS/QM resources are
collected from that checkout explicitly, so a shared editable environment cannot
substitute catalogs from another worktree. See [the complete issue #118
interaction and verification](design/gui-add-account.md).


For the edit/delete preview, run `./scripts/build_gui_vault.ps1 -Preview EditAccount`.

The complete application folder is created in
`dist/gui-edit-account/Desktop2FA-EditAccount/`; keep its `_internal` directory beside
the executable. This builds the same GUI with account editing/deletion and does not
alter earlier preview folders or create a final installer.

For offline QR import, install `.[gui]` and run
`./scripts/build_gui_vault.ps1 -Preview QrImport`. The standalone directory is
`dist/gui-qr-import/Desktop2FA-QrImport/`. Include its `_internal` directory and
bundled zxing-cpp license metadata when distributing the preview.

For encrypted backup/restore, run
`./scripts/build_gui_vault.ps1 -Preview Backups`. Keep the entire
`dist/gui-backups/Desktop2FA-Backups/` folder together. These previews share the
same GUI; the preview name identifies the milestone being tested.

For Settings/About and offline license resources, run
`./scripts/build_gui_vault.ps1 -Preview Settings`. Distribute the complete
`dist/gui-settings/Desktop2FA-Settings/` folder, including the bundled LICENSE and
NOTICE. Keep `src/desktop_2fa/app/legal/` byte-identical to the root legal files.

### Windows release candidates in CI

The CI workflow builds Windows candidates after the selected Python/GUI checks
pass. See [candidate contents, checks and limits](windows-installer.md#ci-candidates-126).
The protected `CI gate` also requires this build for GUI/full changes and tags;
docs-only changes skip it. Manual workflow dispatch runs full validation and
never publishes to PyPI. Existing push-tag publishing remains gated by the full
validation result, including Windows packaging.
