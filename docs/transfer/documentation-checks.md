# Documentation checkpoint — 2026-11-28

Scope: first Desktop transfer documentation PR on `docs/watch-transfer-roadmap`.
No application, Watch, cryptography or storage code changes.

Executed checks:

- GitHub API read of the raw specification at Watch commit
  `ff387fb6aaf3fa4316d4f10de3d0b6a24a7521d7`, compared as bytes with the imported
  file using the repository Python: PASS. SHA-256 is recorded in
  [the source manifest](contract-source.md). The source Git blob and GitHub raw
  content match; no CRLF normalization was used.
- Repository-Python inline check of that SHA-256 and relative Markdown link
  targets in the new design and linked existing documentation: PASS, 54 local
  targets at the first check. The imported document's historical upstream links
  are preserved unchanged, rather than rewritten or assumed all live.
- `.venv/Scripts/python.exe -m pytest -q tests/test_readme_links.py`: PASS,
  1 test. Pytest warned that sandbox permissions prevented cache-file creation;
  this did not fail the test. This existing test covers README links, not every
  new design assertion or imported upstream URL.
- `git diff --check`: PASS at the initial documentation checkpoint. Repeat on
  the staged complete change before commit.

Source review covered the v0.3 specification in full, transfer handoff and
historical/accepted decisions, security/crypto/compatibility/session policy,
native C ABI/profile checks, Watch wire/protocol/owner, Desktop models/Base32/UI
and CI configuration. Current #80 documentation was read through GitHub without
altering the older dirty Watch checkout. Historical Watch report results are
identified in [the baseline](baseline.md); they were not rerun here.

NOT RUN locally: full pytest, Ruff/Black/mypy (no Python source change), native
builds/interoperability, Watch Gradle tests/builds, real networking, device or
paired-app acceptance. PR CI results must be reviewed separately for its exact
head; this report does not claim those future results. No user vault was opened,
no personal Watch was used and no release was published.

## Pre-merge review follow-up

Reviewed CI for PR #96 head `407eee4050b23bb50d2acb80be846d17feedbe6f`:
[CI run 46106200577](https://github.com/wrogistefan/desktop-2fa/actions/runs/46106200577)
passed Quality, all nine OS/Python test jobs, Package, all six CLI-minimum jobs
and CI gate. Publication was correctly skipped for a PR. CodeQL and Kilo passed;
Sourcery completed with two documentation findings. These are CI results for
that head, not local full-suite execution or transfer acceptance.

The current `_check_inactivity` guard in `ui_textual/app.py` confirms that the
future temporary-source flow needs an explicit sensitive-session guard even
without an unlocked vault on the root screen. Architecture and T06 now require
that implementation and its exact-boundary regression; no such flow exists yet
to repair in this documentation PR. Final follow-up-head CI/review must be
checked on the PR before merging; record the exact result there to avoid a
self-invalidating commit that changes merely to describe its own CI.
