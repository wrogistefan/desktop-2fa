# Desktop-2FA 1.1 release record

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

## Planned patch 1.1.1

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
verification; diff whitespace check. The first full-test attempt used an absent
temporary parent directory and is not valid regression evidence. A corrected
full-suite run is in progress; no full-suite pass is claimed yet.

Remaining patch gates: full regression checks,
CI and Kilo disposition, clean committed build, exact artifact provenance,
installed synthetic acceptance, Store submission/certification and Store-signed
acceptance. Neither the patch nor its replacement package is published yet.
