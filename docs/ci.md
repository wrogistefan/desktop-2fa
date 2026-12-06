# CI and release gates

One workflow owns Quality, Tests, Package, the aggregate **CI gate**, and manually
requested PyPI publication. Pull requests/main pushes select validation by changed paths; `v*`
tags always use the full graph. CodeQL remains GitHub default setup, outside this workflow.

A separate `GUI localization` workflow installs the optional GUI extra on Windows
runners/Python 3.11 and 3.13, checks TS/QM regeneration and runs focused language,
settings/catalog and keyboard regressions. It also triggers for matching paths on
stacked PRs. The main CI graph separately requires GUI tests and verified Windows
artifacts for GUI/full changes; these jobs are dependencies of its aggregate gate.
These runner checks do not replace clean Windows 11 acceptance without Python.

- Quality runs Ruff, Black, source mypy and pinned upstream actionlint. Python
  3.11 is the common minimum for runtime, Black, Ruff and mypy configuration.
  Run `python scripts/check_workflows.py` locally with network access to fetch
  the pinned actionlint binary and verify its upstream checksum. The version
  has one source: `.github/actionlint-version`.
- Tests cover Windows, macOS and Linux with Python 3.11, 3.12 and 3.13 (nine
  combinations on main pushes and release tags), without fail-fast cancellation.
  PRs use seven combinations: all Python versions on Windows/Linux and Python
  3.11 on macOS. These are the declared tested
  versions. Metadata remains `>=3.11`; newer Python versions may install but
  are best effort until added to the matrix. The formerly duplicate macOS job
  is removed. Shared-code PRs use the seven-combination matrix; main pushes and
  release tags retain all nine combinations.
- Coverage is collected once on Linux/3.11 and uploaded as evidence. There is
  no arbitrary percentage gate; record the measured baseline for the exact run.
- Package builds wheel/sdist, checks metadata, rejects tag/version mismatch and
  installs the wheel into a fresh environment outside the checkout. The smoke
  script checks import origin, both entry points, versions, retained module
  paths, a synthetic password change, backup/export/recovery, supported immutable
  historical fixtures and a headless Textual mount with packaged CSS. Fixture
  inputs are copied separately; the installed package cannot import checkout src.
- CLI minimum checks install the built wheel with Typer 0.18.0 and either Click
  8.0.0 or the current Click release on Python 3.11/3.12/3.13. `pip check` and
  `scripts/smoke_cli.py` verify both entry points, subcommand help and synthetic
  CLI create/add/list/code operations outside the checkout without logging codes.
- `CI gate` rejects missing, failed, cancelled or unexpectedly skipped results
  according to the selected scope below. Publication requires the successful gate and Package job, downloads
  the already checked distributions, and does not rebuild. Publishing still
  uses the existing `PYPI_TOKEN` secret; no credential migration is included.
  A `v*` tag push validates only. Uploading requires a manual workflow run for
  that exact version tag with `publish_to_pypi=true` (default: false); the full
  graph must pass in the same run. A publication request for a branch or
  mismatched tag fails validation. See the [1.0 release procedure](release-v1.0.md#publication-gate).
- Permissions are read-only for repository contents; unused global
  `security-events: write` is removed. Publishing credentials exist only in the
  upload step. Jobs have timeouts, pip download caching, and superseded PR runs
  are cancelled. Main/tag runs are not cancelled by that PR policy.

`tests/test_release_checks.py` tests tag mismatch and failed/skipped/incomplete
graph rejection. Actionlint checks workflow structure and expression syntax.
The package/tag checks themselves do not create a tag or publish a release.

## Repository policy is separate

On 2026-11-11, main protection was updated for #83: `CI gate` is required,
bound to the GitHub Actions app (ID 15368), with strict up-to-date checking.
`enforce_admins=true` applies protection to administrators too. Signatures,
linear history, zero required approvals and the prohibitions on force pushes
and deletion were preserved. No additional branch rules were returned by the
rules endpoint at inspection. Administrators can still edit repository settings;
this is not a claim that policy is impossible to change or bypass by other means.

The release PR records the controlled failing-gate and repaired-gate runs and
API mergeability evidence; no failing code was merged. An administrator's API
view is not an impersonated non-administrator test. Required-check configuration
and blocked mergeability establish enforcement without attempting a merge.
Reinspect effective settings before promotion; they are not versioned by YAML.
CodeQL/dependency graph are not a dedicated dependency-CVE audit.

## CLI dependency bounds

The application supports Typer >=0.18.0 and Click >=8.0.0. Typer 0.12.4 fixed
PEP 604 union annotations, but that alone does not address later Click API
changes: 0.16.0 added Click 8.2 support and 0.18.0 fixed Click 8.3 compatibility.
See the [upstream release notes](https://typer.tiangolo.com/release-notes/#0180).
The selected minimum includes those fixes rather than permitting intermediate
Typer versions with known Click incompatibilities. Click is explicit because the
CLI parser imports it when using Typer versions before vendoring. No speculative
upper bound or unrelated dependency pins are added. Newer Typer versions vendor
Click; separate normal-installation CI covers that parser path.

The boundary jobs force the minimum Typer, rather than letting the resolver
upgrade it. Other dependencies resolve normally: this is a CLI boundary check,
not a claim to test every dependency at its historical minimum. Exact resolved
versions are printed by the smoke script. Current Click testing is deliberately
unbounded to detect future incompatibilities before release.


## Validation scopes for Desktop-2FA v1.0

The required `CI gate` runs for every PR targeting main; the workflow itself has
no path filter. A dependency-free selector compares both sides of the change
(with rename detection disabled, so moves include the old and new paths).

- Documentation only: diff whitespace checks. Markdown/reStructuredText qualify
  at repository root, under `docs/`, or as conventional README files outside
  the GUI and `.github/`. GUI Markdown assets select GUI tests; other unknown
  Markdown resources select full validation. No Python dependency installation,
  OS matrix, wheel build, or CLI boundary matrix.
- GUI only, optionally with documentation: quality checks and focused Qt tests
  on Windows with Python 3.11 and 3.13. No macOS GUI testing.
- Shared code, dependencies, CI configuration, unknown paths, empty/unavailable
  diffs, and all release tags: core/CLI OS and Python matrix (seven combinations
  for PRs; all nine for main pushes and release tags),
  package validation, CLI dependency boundaries, plus Windows GUI checks.

The gate requires exactly the expected successes and skips for the selected
plan. Failed selection, cancellations, missing jobs and unexpected skips block
merging. Release tags cannot use a reduced plan. Release tag/version validation
and publication of the previously validated package are unchanged.

GUI localization checks are integrated into the main workflow; there is no
separate automatic GUI workflow. Translation compilation and catalog consistency
are checked by the Windows GUI jobs.
Native transfer checks retain their separate existing path filters; no transfer
implementation is part of this milestone.
