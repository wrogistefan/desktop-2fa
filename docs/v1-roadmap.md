# Desktop-2FA v1.0 — Windows release roadmap

Historical v1.0 delivery plan and acceptance checkpoints. The product now has
a published Microsoft Store update; see the [1.1 release record](release-1.1.md).
Statements about the planning baseline and runtime below retain their original scope.


Status: scope and implementation order approved by the maintainer on 2026-12-03.
Core GUI, Windows packaging, installer and artifact CI are delivered. Windows
onboarding (#127) and candidate validation (#128) are accepted. Final publication
and public-asset verification are tracked in #158. Track delivery in
[GitHub milestone #5](https://github.com/wrogistefan/desktop-2fa/milestone/5).

## Milestone

Title: **Desktop-2FA v1.0 — Windows desktop release**

Deliver an offline desktop authenticator for non-technical Windows users,
installed without Python. Priorities: GUI, Windows packaging and installer,
release readiness, documentation/onboarding, then future extensibility.
At the original planning checkpoint no release date was committed. The maintainer
authorized the 1.0.0 release on 2026-12-06; publication verification is tracked in #158.

Every task must answer: does this move Desktop-2FA closer to a usable Windows
v1.0 release? Otherwise defer it to a later milestone.

Watch communication, pairing, transfer, synchronization, mobile integration,
cross-device communication and networking are future work on separate branches.
Existing modules are not removed or developed as part of this milestone.

## Baseline and compatibility

Planning baseline: 0.11.0, commit `d625a70`. At that checkpoint CLI/Textual
provided account and vault workflows, while the desktop GUI, QR decoding,
standalone Windows packaging and installer were missing. These components and
Windows artifact CI have since been delivered; see the status table below.

Reuse the existing vault, TOTP engine and validation. Argon2id, AES-256-GCM,
cryptographic parameters, vault format and security architecture remain unchanged.
No vault migration is planned. Preserve CLI contracts, path selection, historical
fixture support, account resolution and all TOTP parameters. GUI work must retain
the existing password authentication and session protections.

Textual currently imports transfer functionality. The GUI entry point and Windows
artifact must be checked for unwanted transfer dependencies and network behavior;
this is packaging scope, not authorization to redesign transfer.

## Delivery order

Each row is a tracked task with a proposed branch. New work uses one cohesive
PR per issue, including tests and documentation. PRs close issues only after
their acceptance criteria are met.
Rows include historical implementation evidence. Current acceptance updates
supersede earlier preview-only notes; final exact-artifact checks belong to #128.

| Stage | Branch | Deliverable / acceptance evidence | Status |
| --- | --- | --- | --- |
| M0 | `docs/v1-release-plan` | Approved scope, roadmap, decision register and milestone definition | PR #112 merged |
| M0 | `spike/windows-gui` | GUI technology comparison and minimal EXE tested on Windows without Python | PR #129 merged; #113 closed after maintainer confirmed Narrator acceptance on 2026-12-05 |
| M1 | `design/gui-foundation` | Product-site-inspired screen mockups approved by the maintainer | Layout/forms and final icon approved; #114 closed by maintainer decision on 2026-12-05; scaling evaluation confirmed |
| M1 | `feat/gui-localization` | Pure language-selection policy | Implemented; PR #132; 26 policy tests |
| M1 | `feat/windows-ui-language` | Read ordered Windows display-language preferences | Implemented; PR #134; 7 synthetic adapter tests and native read-only probe |
| M1 | `feat/gui-localization-qt` | Offline TS/QM catalogs, persistent preference and live retranslation | PR #135 merged; integrated five-language Settings accepted; #131 closed after maintainer confirmed translation evaluation on 2026-12-05 |
| M1 | `feat/gui-shell` | Window, navigation, locked screen and keyboard accessibility | PR #136 merged; #115 closed after maintainer confirmed Narrator/scaling evaluation on 2026-12-05; final RC confirmation in #128 |
| M1 | `feat/gui-vault-worker` | #116, part 1: background create/unlock and result/session ownership | PR #137; 23 local regressions and Windows GUI CI passed; integrated full regression passed in #138 |
| M1 | `feat/gui-vault-forms` | #116, part 2: approved file dialogs, create/unlock forms and session controls | PR #138 merged; 107 historical GUI tests, full suite 1698 passed/8 skipped; integrated Windows-without-Python acceptance recorded under closed #116 |
| M1 | `feat/gui-vault` | Create, select and unlock vault; KDF/I/O do not block the window | PRs #137/#138 merged; #116 closed after 2026-12-05 evidence audit and later integrated Windows-without-Python acceptance; release-wide checks in #128 |
| M1 | `feat/gui-accounts` | Account list/search, live codes/countdowns and explicit copy | PR #139 merged; #117 closed; approved 50-account pagination and accepted preview; final artifact confirmation in #128; see design/gui-accounts.md |
| M1 | `feat/gui-add-account` | Validated manual account creation | PR #141; approved form and authenticated add implemented; 201 GUI tests, full regression 1824 passed/8 skipped, Windows CI and frozen startup passed; maintainer accepted frozen add flow on Windows without Python; PR merged |
| M1 | `feat/vault-d2fa-extension` | #142: consistent `.d2fa` names across CLI, Textual, GUI and backups; unchanged encrypted formats | Implemented; #142 closed; policy and Windows-without-Python preview accepted 2026-12-04 |
| M1 | `fix/gui-vault-directory` | #154: shared CLI/desktop suggested directory, retaining explicit selection and existing files | PR #155 merged as 75eb804 after maintainer approval and green CI; #154 closed; directory suggestions perform no filesystem I/O; no migration or discovery |
| M1 | `feat/gui-edit-account` | #119: independent service/account label edits and confirmed selected-row deletion; preserve exact secret/TOTP parameters | Implemented and accepted; #119 closed; final artifact confirmation in #128 |
| M1 | `feat/gui-qr-import` | Offline QR decoding, preview and explicit account-add confirmation | Implemented and accepted; #120 closed; final artifact confirmation in #128 |
| M1 | `feat/gui-backup-restore` | Encrypted backup/export and restore with overwrite/data-loss protection | Approved create-only policy and layout 2026-12-05; implemented and accepted; #121 closed |
| M1 | `feat/gui-settings-about` | Agreed settings and About screens | PR #147 merged; r2 accepted 2026-12-05; #122 closed |
| M1 | `fix/gui-session-errors` | Session locking, safe errors, I/O failures and stale-write handling verified | PR #148 merged; #123 closed, Windows-without-Python preview accepted; 343 GUI tests per Windows Python 3.11/3.13; see design/gui-session-errors.md |
| M2 | `build/windows-executable` | Repeatable EXE, approved icon and consistent version metadata | #124 / PR #149 merged; final icon and r3 accepted by maintainer on Windows without Python; see windows-executable.md |
| M2 | `build/windows-installer` | Install, upgrade and uninstall verified; vault preserved | #125 / PR #150 merged; installer/wizard and lifecycle tests accepted on Windows 11 without Python, including explicit 0.11.0 → 0.11.1 About/language/same-vault checks. Patched-dependency installer also accepted in #151 / PR #152; final release checks in #128; see windows-installer.md |
| M2 | `ci/windows-release` | Build pipeline validates and retains Windows release artifacts | #126 / PR #153 merged as 8a2ece0; final run 47570216239 passed, including Windows artifacts and CI gate. Earlier candidate independently verified; see windows-installer.md#ci-candidates-126 |
| M3 | `docs/windows-onboarding` | End-user install/first-run/recovery guides and synthetic screenshots | #127 / PR #156 merged as 0ce4723; guide and 11 captures accepted, About has no development-preview wording; final CI 47576807860 passed |
| M3 | `release/v1-rc` | Clean-Windows acceptance, changelog, release checklist and blocker closure | #128 accepted: PR #157 merged as b3b3dd4; full CI and clean-Windows-without-Python campaign passed. Maintainer authorized release/tag/PyPI and the tested unsigned installer on 2026-12-06. Final publication/docs verification in #158; see release-v1.0.md |

The early packaging spike precedes full GUI implementation to expose distribution
risks. Final EXE/installer work follows stable user workflows. Error handling,
security checks and documentation are required in each feature PR; their later
rows consolidate and verify them rather than postponing them.

## GitHub task tracking

Technology research and the proposed prototype procedure are recorded in
[Windows GUI spike](windows-gui-spike.md). Recommendations await maintainer
approval of product visuals at that historical checkpoint; technical choices
were approved separately. Issue #113 is now closed following maintainer-reported
acceptance on 2026-12-05.

GUI proposals are available in [the design review](design/README.md).
Sidebar A, dark palette, blue accents, Segoe UI and spacing are approved;
icons and subsequent operation states were reviewed during the feature previews.
English, Polish, German, Italian and Japanese with automatic Windows UI-language
selection and manual override are required for v1.0. See
[localization requirements](design/localization.md). Build this infrastructure
before production screen text; Settings exposes the same preference later.

Planning is tracked by [PR #112](https://github.com/wrogistefan/desktop-2fa/pull/112).
Implementation issues belong to milestone #5; dependency links are recorded in
each issue. All implementation tasks are initially open and unverified.

| Proposed branch | Issue |
| --- | --- |
| `spike/windows-gui` | [#113](https://github.com/wrogistefan/desktop-2fa/issues/113) |
| `design/gui-foundation` | [#114](https://github.com/wrogistefan/desktop-2fa/issues/114) |
| `feat/gui-localization` | [#131](https://github.com/wrogistefan/desktop-2fa/issues/131) |
| `feat/windows-ui-language` | [#131](https://github.com/wrogistefan/desktop-2fa/issues/131) |
| `feat/gui-localization-qt` | [#131](https://github.com/wrogistefan/desktop-2fa/issues/131) |
| `feat/gui-shell` | [#115](https://github.com/wrogistefan/desktop-2fa/issues/115) |
| `feat/gui-vault` | [#116](https://github.com/wrogistefan/desktop-2fa/issues/116) |
| `feat/gui-accounts` | [#117](https://github.com/wrogistefan/desktop-2fa/issues/117) |
| `feat/gui-add-account` | [#118](https://github.com/wrogistefan/desktop-2fa/issues/118) |
| `feat/gui-edit-account` | [#119](https://github.com/wrogistefan/desktop-2fa/issues/119) |
| `feat/gui-qr-import` | [#120](https://github.com/wrogistefan/desktop-2fa/issues/120) |
| `feat/gui-backup-restore` | [#121](https://github.com/wrogistefan/desktop-2fa/issues/121) |
| `feat/gui-settings-about` | [#122](https://github.com/wrogistefan/desktop-2fa/issues/122) |
| `fix/gui-session-errors` | [#123](https://github.com/wrogistefan/desktop-2fa/issues/123) |
| `build/windows-executable` | [#124](https://github.com/wrogistefan/desktop-2fa/issues/124) |
| `build/windows-installer` | [#125](https://github.com/wrogistefan/desktop-2fa/issues/125) |
| `ci/windows-release` | [#126](https://github.com/wrogistefan/desktop-2fa/issues/126) |
| `docs/windows-onboarding` | [#127](https://github.com/wrogistefan/desktop-2fa/issues/127) |
| `release/v1-rc` | [#128](https://github.com/wrogistefan/desktop-2fa/issues/128) |

Existing transfer issues remain outside v1.0; this plan does not close or
reclassify their technical acceptance criteria.

## Decisions requiring maintainer consultation

Important technical decisions require consultation before implementation.
All GUI visual decisions belong to the maintainer. Routine work within an
approved decision can proceed without repeated approval.

| Decision | Status / next action |
| --- | --- |
| v1.0 scope and small-PR delivery order | Approved 2026-12-03 |
| GUI framework and packaging tools | PySide6 Widgets + PyInstaller onedir approved 2026-12-03 for the spike |
| GUI appearance, layout, typography, colors and icons | Approved through individual feature previews and final logo; #114 closed by maintainer decision on 2026-12-05 |
| Supported Windows versions and CPU architectures | Windows 11 x64 approved 2026-12-03; Windows 10 and ARM64 outside v1.0 declared support |
| UI language(s) and onboarding copy | EN/PL/DE/IT/JA, automatic Windows UI-language mode, manual override and English fallback approved; translation evaluation confirmed 2026-12-05; onboarding copy in #127 |
| Localization implementation | Qt TS/QM, QTranslator, separate QSettings INI and live language changes approved; no restart/re-unlock |
| Editable account fields | Separate service/account label edits approved and delivered in #119; preserve key and code settings |
| QR input sources | Approved: PNG/JPEG files and explicitly pasted clipboard images, zxing-cpp; one TOTP QR per import. Camera and automatic screen capture deferred |
| GUI settings and vault location behavior | Five-language Settings and explicit file choice approved; shared suggested directory approved in #154; no implicit migration |
| Installer scope, upgrade behavior and code signing | Inno Setup per-user, offline manual upgrades, preserve vaults/preferences, Start menu and optional desktop shortcut approved; tested unsigned installer approved for public release on 2026-12-06. MSIX/Store are separate future work from the same verified payload |
| Merge, tagging and public release | Separate maintainer authorization required; plan approval is not release approval |

## Risks and verification

- Restore or failed writes must not silently replace existing user data. Test
  wrong passwords, corrupted inputs, occupied destinations and I/O failures in
  temporary directories with synthetic data.
- Argon2 and file operations must run outside the GUI event loop. Verify busy,
  cancellation, lock and close behavior, including late worker results.
- GUI/clipboard/QR processing adds secret-handling surfaces. Review threats and
  update the relevant security documentation without changing cryptography or
  claiming guaranteed memory erasure.
- Frozen dependencies may behave differently from source execution. Test the
  installed artifact on a clean Windows environment without Python, including
  native dependencies, non-ASCII paths and offline operation.
- Installer upgrades/uninstall must preserve vaults. Signing and SmartScreen
  behavior require explicit evaluation, not promises based on local tests.

For code changes run appropriate tests, Ruff, Black and source mypy in the existing
virtual environment. Run the full regression suite for vault, crypto or TOTP
changes; the final release must pass existing tests and GUI tests. Do not modify
historical binary fixtures to suppress failures. Record exact commands, artifact
versions, results and platform limitations. Tests do not establish security.

## Release acceptance checklist

- [x] Install on supported Windows without Python; launch from normal shortcuts.
- [x] Create and unlock a vault; wrong passwords and damaged files fail safely.
- [x] Add manually and import TOTP from the agreed QR sources.
- [x] View/search accounts, generate codes, edit and delete accounts.
- [x] Export encrypted backup and restore it with clear replacement warnings.
- [x] Consistent GUI navigation, onboarding, errors, Settings and About.
- [x] Existing crypto/security architecture and vault compatibility preserved.
- [x] Existing regression tests and relevant quality/GUI checks pass.
- [x] Standalone EXE, installer, icon and version metadata verified.
- [x] Install/upgrade/uninstall preserve user vaults; offline operation verified.
- [x] Windows release pipeline validates the exact distributed artifacts.
- [ ] Documentation, installation guide, screenshots and changelog updated.
- [ ] Release checklist contains evidence and no unresolved release blockers.
- [x] Maintainer explicitly authorizes publication.

## Progress updates

Historical GUI foundation checkpoint: the maintainer approved sidebar A, dark palette, blue accents,
Segoe UI and spacing. #115 now has a native Qt shell on `feat/gui-shell`, with
locked startup, four navigation sections and the five-language Settings control.
See [scope and evidence](design/gui-shell.md). #116 supplies vault operations;
icons, remaining states and manual accessibility/DPI acceptance were pending at
that checkpoint. Later feature previews and the 2026-12-05 maintainer acceptance
supersede those pending notes; #113/#114/#115/#131 are now closed.

Update this roadmap in each milestone PR with completed rows, decision outcomes,
validation evidence and remaining blockers. Link the GitHub milestone and PRs
when available. Do not mark planned or unexecuted checks as passed.

2026-12-03: repository review completed; scope/order approved; roadmap recorded.
No application changes or baseline test campaign performed in this planning step.

2026-12-03, #113: maintainer approved PySide6 Widgets, PyInstaller onedir and
Windows 11 x64. Technical probe built; source/frozen and Unicode-path smoke
checks passed locally. Clean-Windows evidence and manual accessibility/DPI checks
remain pending; see [build evidence](windows-gui-spike.md#local-build-evidence).

2026-12-05: #126 / PR #153 merged with passing Windows artifact CI. The
maintainer confirmed Narrator, scaling and translation evaluation and requested
closure of #113/#114/#115/#131. Final confirmation on the exact RC stays in #128.
#154 separately aligns desktop directory suggestions with CLI defaults. #127
adds Windows onboarding, recovery guidance and current synthetic GUI captures,
and removes the About preview label without changing the package version.

2026-12-06: #128 candidate accepted by the maintainer, including installer checks
on clean Windows without Python. PR #157 merged; current runtime is 1.0.0.
Release/tag/PyPI and unchanged unsigned Windows installer publication authorized.
#158 finishes release-facing documentation, inline PyPI GUI screenshots and public
artifact/rendering verification before milestone closure. Website work remains
in its separate repository.
