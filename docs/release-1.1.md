# Desktop-2FA 1.1 release record

## Published 1.1.1 -- 2026-12-09

The maintainer confirmed Microsoft Store certification of the update and initiated
publication. [GitHub Release v1.1.1](https://github.com/wrogistefan/desktop-2fa/releases/tag/v1.1.1)
is public and marked latest. Its tag points to exact build source
`74de47ba9042e20a915662705c6543e0e1de5a39`; differences through merged PR #173
only update this evidence document. The original MSIX was not rebuilt.

- MSIX 1.1.1.0 x64 SHA256:
  `4e835e5c24ac2e8080836705e265a9f3031fbda5c84dffe91c8a3c53576e4d6b`.
- Public assets: unchanged unsigned Store-ingestion MSIX, its checksum and
  original provenance. All candidate file hashes were rechecked before release;
  GitHub's uploaded asset digest matches the local MSIX digest.
- Install from [Microsoft Store](https://apps.microsoft.com/detail/9PJ2PJ2TS8K3).
  The attached ingestion package is not a Store-signed sideload installer.
- PR #173 CI gate and platform checks passed. Kilo reported no findings, excluding
  generated legal-reference material; Sourcery skipped for review-size limits.
- Initial post-merge CI run 48334997849 had an interrupted macOS 3.13 job;
  dependent Windows artifacts were skipped and the gate failed. Failed jobs were
  rerun. Do not equate this initial result with the successful PR checks.
- The local full-suite GUI backup timeout and isolated passing rerun remain
  recorded below; no cause or universal clean regression result is asserted.
- No new Inno installer or PyPI publication. No Watch transfer or vault migration.
- The maintainer explicitly confirmed installation/update directly from Store
  and successful vault/account access on 2026-12-09. #165 and #160 are closed
  with this manual owner acceptance; it is separate from automated tests and
  does not establish a clean-host matrix, security audit or fresh clean WACK pass.

The preparation checkpoints below are historical. Their publication-pending
statements are superseded by this section; their hashes and test limitations
remain unchanged.

## Published 1.1.0 -- 2026-12-09

The maintainer confirmed Microsoft certification, initiated public Store
publication and explicitly authorized GitHub Release publication of the same
submitted candidate. This supersedes the publication hold recorded on December 8;
it does not resolve the dependency findings in
[#171](https://github.com/wrogistefan/desktop-2fa/issues/171).

- [GitHub Release](https://github.com/wrogistefan/desktop-2fa/releases/tag/v1.1.0)
  and tag point to source `af056c0e555c831a3434742cda403e01ecbd4351`.
- Store-ingestion MSIX version 1.1.0.0 x64, SHA256
  `2a3354eeda0512168a1dfbc19d953be633e8a88896d3af2ec321c62840613fed`.
- Public assets are that unchanged unsigned MSIX, its SHA256 file and original
  provenance. Install through [Microsoft Store](https://apps.microsoft.com/detail/9PJ2PJ2TS8K3);
  the uploaded unsigned package is not a Store-signed sideload installer.
- All 24 former draft assets were downloaded and checked against their GitHub
  SHA256 digests before removing historical candidates, synthetic acceptance
  bundles, SDK tools and test instructions from the public asset list. The local
  archive is `build/release-1.1.0/archive`; its inventory is
  `build/release-1.1.0/draft-before.json`. These ignored files are local evidence,
  not a remote backup or public download dependency.
- PR #170 records exact-candidate synthetic installed acceptance and the owner's
  explicit acceptance of the incomplete Kilo review as a limitation. Historical
  WACK warnings remain historical; no clean WACK pass is claimed.
- Store publication was initiated by the maintainer. Regional availability and
  acceptance of the actual Store-signed installation are not yet verified here.
- No new Inno installer, PyPI publication, Watch feature or vault migration is
  included. The 1.0.0 direct-download installer remains separately available.

## Historical preparation of patch 1.1.1

Application version 1.1.1 maps to MSIX 1.1.1.0, which is higher than 1.1.0.0.
The patch updates the Windows pins to Pydantic 2.14.4, pydantic-core 2.50.5,
typing-extensions 4.16.0 and typing-inspection 0.4.5. The general Python dependency
floor becomes Pydantic >=2.14.4,<3 so existing environments cannot silently keep
the older core through a lower accepted Pydantic version.

Pydantic-core's checksum-verified upstream source lockfile resolves PyO3 0.30.1
and jiter 0.19.0. PyO3 0.30.1 is outside both advisory ranges in
[RUSTSEC-2026-0176](https://rustsec.org/advisories/RUSTSEC-2026-0176.html) and
[RUSTSEC-2026-0177](https://rustsec.org/advisories/RUSTSEC-2026-0177.html), patched
from 0.29.0. This source evidence is not an independent reproduction of the
official prebuilt wheel. Exact wheel and frozen-payload provenance must be
recorded for the replacement candidate. The [wheel identity record](patch-1.1.1-dependencies.json)
checks all four official PyPI wheel hashes and confirms that the installed Windows
core extension matches its wheel byte-for-byte. This is not frozen-payload acceptance.

The `typemap` package is absent from the updated core lockfile. Its reference
in the historical `wyz` manifest is behind the optional `garbage` feature and
does not establish that it is shipped. Existing upstream legal-reference files
remain verbatim; new locked crate notices supplement the conservative superset.
The reference inventory is not a list of active runtime dependencies. Do not
blanket-dismiss scanner alerts against preserved historical manifests.

Compatibility and threat review: the changed dependency validates vault models
and transfer/import inputs, so regressions could reject valid data or accept
malformed data. No application validation, vault schema/API, KDF, authenticated
encryption or network behavior is intentionally changed. No data migration is
required. Existing wrong-password, tampering, malformed-input, historical-fixture
and write-failure tests must pass with the new runtime. Tests do not establish
security or complete reachability of vulnerable paths in 1.1.0.

Local checks completed: `pip check`; Ruff; Black with one worker (187 files);
`mypy src` (72 source files); 65 runtime-legal/MSIX/handoff tests; runtime notice
and corresponding Qt source checksum verification; official wheel/core identity
verification; diff whitespace check.

Full Windows regression: **2172 passed, 10 skipped, 1 failed**, one existing
zxcvbn deprecation warning, 1981.37 seconds. The failure was
`test_gui_backups.py::test_round_trip_preserves_source_data_parameters_and_password`:
the existing 15-second GUI wait expired during backup export. A separate rerun
after the build completed passed (1 test, 19.88 seconds total). The cause is not
established; concurrent build load is not proof of the cause. The full run is not
entirely green, and an isolated pass does not prove that the timeout cannot recur.
No persistence code, KDF parameters or test timeout was changed. The first
attempted full run had an absent temporary parent directory and is not valid
regression evidence. The corrected run used a fresh workspace basetemp and
disabled pytest's cache provider.

## Historical local 1.1.1 candidate checkpoint

- Exact build source: `74de47ba9042e20a915662705c6543e0e1de5a39`. Subsequent
  documentation-only commits do not relabel this candidate.
- Clean-source Windows build and verifier: 842 artifact files checked.
- Final isolated copied-payload smoke: five languages, image formats, synthetic
  vault round trip, wrong-password file preservation, locked startup and manual
  lock passed, without installed site-packages.
- Of 52 native runtime DLL/PYD files compared with published 1.1.0, 51 are
  byte-identical and only pydantic-core differs. Its frozen extension is identical
  to the checksum-verified official core 2.50.5 Windows wheel. No native file was
  added or removed. This comparison excludes the versioned EXE container.
- Store and synthetic MSIX 1.1.1.0 completed MakeAppx and provenance checks.
- Store-ingestion MSIX SHA256:
  `4e835e5c24ac2e8080836705e265a9f3031fbda5c84dffe91c8a3c53576e4d6b`.
- Synthetic MSIX SHA256:
  `03ca5bc96f6f1c96d29bafb8592ddb42929a795c3d2b7a62c13a676698d43e64`.
- Acceptance ZIP SHA256:
  `2b6249f9e989ef7667f0bdb6b81465caa486542d683fbdd837c63627fd88f498`.
  Local path: `dist/msix-handoff/handoff-krao5s77/Desktop2FA-1.1.1-msix-acceptance.zip`
  relative to the patch worktree `build/release-1.1.1`. Every HANDOFF file digest
  was checked after ZIP creation. The bundle includes test tooling, not public
  end-user release assets.

Remaining patch gates: review of the full-suite timeout limitation, hosted CI,
Kilo review and any required owner acceptance of dispositions, exact-candidate
installed synthetic acceptance, Store submission/certification and Store-signed
acceptance. No clean-host installation, physical Watch or macOS/Linux check was
performed. Neither the patch nor its replacement package is published yet.

Automatic approval review initially rejected remote branch pushes pending
explicit permission. The maintainer subsequently authorized the patch push and
PR creation; the patch is under review in
[PR #173](https://github.com/wrogistefan/desktop-2fa/pull/173). Hosted check results
must be read from that PR, not inferred from local results. The separate Watch
workflow branch remains local pending completion of its remaining stage gates.
