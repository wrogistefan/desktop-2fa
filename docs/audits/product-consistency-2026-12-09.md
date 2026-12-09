# Product and documentation consistency audit — 2026-12-09

## Scope and evidence

Baseline: `ff1e6ee`, the saved `origin/main`, on the independent branch
`docs/product-consistency-audit`. Transfer stabilization remains on its separate
branch. This report was prepared before product-documentation edits. No feature,
runtime, cryptographic, vault-format or Watch change is proposed here.

The tracked-file scan covered 1160 paths. The authored-text pass covered 347
text files, including 95 Markdown/HTML documents. Vendored legal source and
the pinned native source are inventoried as preserved inputs, not treated as
product messaging. They must not be rewritten to eliminate old version numbers.

Snapshot inventories (line numbers refer to the baseline, not the later fixes):

- [Every tracked path and its audit scope](product-consistency-2026-12-09-files.csv).
- [Every authored document and recommended disposition](product-consistency-2026-12-09-documents.csv).
- [Numeric version-reference inventory](product-consistency-2026-12-09-versions.csv).
- [Release, roadmap and implementation-status references](product-consistency-2026-12-09-status.csv).
- [Assets, capture versions and literal reference candidates](product-consistency-2026-12-09-assets.csv).
- [External documentation links](product-consistency-2026-12-09-links.csv).

The snapshots contain 986 numeric-reference rows, 636 status-reference lines,
102 asset rows and 191 distinct external documentation URLs. SVG geometry is
excluded from numeric matching; screenshot versions are tracked in the asset
inventory. Numeric matches include dependency versions, platform versions and historical
fixtures. They are candidates for contextual review, not instructions to replace
every number. The status inventory similarly preserves historical evidence.
File-level review and targeted text searches do not prove that every semantic
inconsistency, runtime asset consumer or link fragment has been found.

## Verified current state

| Source | Observed value | Consequence |
| --- | --- | --- |
| `pyproject.toml`, `src/desktop_2fa/__init__.py` | 1.1.1 | Keep synchronized; no version bump for this audit. |
| GitHub latest release, API read | v1.1.1, public, not prerelease | Current release record is `docs/release-1.1.md`. |
| Latest release assets, API read | MSIX 1.1.1.0, checksum, provenance | These are ingestion bytes, not a Store-signed sideload installer. |
| PyPI JSON, direct read | 1.0.0 | Do not claim that `pip install` installs 1.1.1 or change package publication. |
| Store acceptance | Maintainer acceptance recorded in `docs/release-1.1.md` | Separate from automated checks and universal regional availability. |
| `https://desktop-2fa.org/`, direct HTTP read | Store launch and Windows GUI are prominent; pip command is unpinned | Current landing positioning is already correct. No site edit/deployment needed. |
| Browser/search extraction of that URL | Older 0.11.0 terminal-oriented content | Stale extraction contradicted by direct read; do not report it as the live site. |
| GitHub repository description, API read | Desktop product, but ends with future cross-platform UI | Recommend a shorter GUI/Store description; external metadata unchanged. |

The Store page could not be inspected with the browser tool. Direct page access
or a working listing link does not establish a fresh Store install/update test.
No installed package, Store listing translation or real-device acceptance was
retested. Landing sources live in a separate sibling repository; this audit does
not edit that repository. HTTP results are observations on this date, not permanent
link-health guarantees.

A bounded direct HTTP GET check of all 191 external URL rows returned HTTP 200.
This establishes reachability for that request only, not correct content,
fragment anchors, package authenticity or permanent availability. It found no
confirmed dead remote target requiring removal. The earlier browser-tool errors
and stale extraction are recorded separately rather than silently counted as
successful listing inspection.

## Phase 1 — findings

| ID / category | File or location | Problem | Recommended action and reason | Confidence |
| --- | --- | --- | --- | --- |
| F01 UPDATE REQUIRED | `README.md` introduction/features/install | Presents 1.0.0 as current; pins pip; does not lead with Store. | Introduce the Windows authenticator and Store first; distinguish the older Inno and PyPI channels. | HIGH |
| F02 UPDATE REQUIRED | `README.md` screenshots | Five terminal images and old About version compete with the GUI. | Show existing reviewed Store-era account/QR captures; link historical galleries rather than embedding them all. Do not edit screenshot pixels. | HIGH |
| F03 UPDATE REQUIRED | `README.md` documentation links | Current help points to immutable old GitHub blobs. Links can work while serving stale instructions. | Use maintained branch links for current guidance, absolute GitHub URLs in README because PyPI also renders it; retain immutable links in provenance records. | HIGH |
| F04 UPDATE REQUIRED | `README.md` project tree | Describes `app/` as dormant module paths. | Identify the actual Qt GUI under `app/`. | HIGH |
| F05 UPDATE REQUIRED | `docs/windows-user-guide.md` | Calls Store outside scope and describes only 1.0.0 Inno installation. | Document Store as primary; keep a clearly separate historical direct-installer route and its signing warning. | HIGH |
| F06 UPDATE REQUIRED | `docs/README.md` | 1.0-era release focus, implemented GUI work called previews, transfer called unimplemented. | Group current user, maintainer and historical/design references. Describe transfer as experimental and unaccepted. | HIGH |
| F07 UPDATE REQUIRED | `docs/user_manual.md` overview/version/footer | CLI-first description; claims Windows and PyPI share 1.0.0. | Describe current desktop product and retained CLI/Textual; explain independent publication channels. Keep command contracts. | HIGH |
| F08 UPDATE REQUIRED | `AGENTS.md` Python/vault section | Says not to assume a full GUI exists. | Identify Qt, CLI and Textual paths and existing optional GUI tests. | HIGH |
| F09 UPDATE REQUIRED | `docs/SECURITY.md` opening | Calls 1.1.1 remediation planned after publication. | Reference published patch and its actual evidence limitations. Signing is a distribution boundary, not a cryptographic audit. | HIGH |
| F10 UPDATE REQUIRED | `docs/privacy.md` | Scope says 1.1.0 only. | Use the Windows 1.x product scope; retain the documented data behavior. No new privacy promises. | HIGH |
| F11 UPDATE REQUIRED | `docs/crypto.md` opening | Says transfer has not been implemented. | Distinguish experimental implementation from unavailable end-user release. Leave the at-rest format unchanged. | HIGH |
| F12 UPDATE REQUIRED | `BRANDING.md` | Claims assets are under nonexistent `/public/`; lists absent SVG variants. | Point to actual application resources and label the old website palette/variants as site history. | HIGH |
| F13 ARCHIVE CANDIDATE | `docs/repository_inventory.md` | S19 snapshot describes current GUI modules as dormant and S21 archival as pending. | Add a historical banner and link this audit; retain old decisions/provenance. | HIGH |
| F14 ARCHIVE CANDIDATE | `docs/v1-roadmap.md`, `docs/msix-roadmap.md` | Completed release plans still read as future targets; v1 roadmap ends with current runtime 1.0.0. | Add explicit historical-scope banners and current release links. Do not rewrite acceptance history. | HIGH |
| F15 ARCHIVE CANDIDATE | `docs/windows-gui-spike.md`, `docs/design/README.md` | Historical GUI decisions mixed with present-tense review requests. | Mark as design/delivery history; keep links and approved behavior contracts. | HIGH |
| F16 UPDATE REQUIRED | `docs/development.md` GUI preview sections | Production entry point is called a preview; feature build scripts dominate examples. | Clarify current source-run versus historical preview tooling, without deleting scripts. | HIGH |
| F17 UPDATE REQUIRED | `docs/msix-review-dispositions.md`, `docs/msix-certification-notes.md` | Proposed/draft wording remains outside archive. | Clearly label the original PR/candidate scope; consult release record rather than inventing acceptance results. | HIGH |
| F18 ACTIVE | `docs/msix-release.md`, `docs/release-1.1.md` | Current published baseline and historical checkpoint separation already exist. | Keep authoritative; never relabel hashes or rewrite earlier failed/skipped test results. | HIGH |
| F19 ACTIVE | `docs/transfer/**`, `native/**` | Experimental terminology describes genuinely incomplete transfer work. | Keep the distinction. Do not remove experimental warnings because the desktop GUI is mature. Preserve the byte-identical copied contract. | HIGH |
| F20 ACTIVE | `docs/ux.md`, `docs/cli-ux.md`, `docs/textual-security.md`, `docs/import_adapters.md` | Technical/terminal focus is correct for these specific contracts. | Keep; make them secondary navigation for end users. | HIGH |
| F21 ACTIVE | `docs/archive/**`, `CHANGELOG.md`, `tests/fixtures/**` | Many old versions are intentional historical or compatibility evidence. | Preserve original content, binaries and provenance; do not mass-upgrade numbers. | HIGH |
| F22 REMOVE CANDIDATE | `assets/screenshots/add_interactive.png`, `codegen_ss.png`, `rename_add_duplicate.png`, `version_list_ss.png` | No literal filename references found in authored tracked text; older terminal captures lack the newer synthetic capture provenance. Visual inspection confirms 0.7.1 in the version/add images. | Keep for now; establish provenance and external consumers before any deletion or republication. Do not feature them. | MEDIUM |
| F23 ACTIVE | `assets/screenshots/release-0.10.0/*.svg`, `assets/screenshots/textual-ui/*.svg` | Some source SVGs have no literal inbound link. | Keep as capture/source counterparts; unused in Markdown does not mean disposable. | HIGH |
| F24 UPDATE REQUIRED | `docs/archive/README.md` | Historical files appear as code paths/provenance, without navigable links to all retained reports. | Add explicit navigation without moving or changing originals. | HIGH |
| F25 ACTIVE | `assets/og-image.png` | No local literal consumer, but the separate site may use it. | Keep; cross-repository usage is not established by this scan. | MEDIUM |
| F26 UPDATE REQUIRED | `docs/design/gui-accounts.md`, `docs/design/vault-file-extension.md`, `docs/codex/*.md`, `packaging/msix/Assets/README.md` | Some have no local Markdown inbound link; some are referenced as code paths or in external GitHub links. | Improve index navigation selectively; do not call them definitively orphaned. Codex copies are reference instructions, not automatically authoritative. | MEDIUM |
| F27 ACTIVE | `packaging/legal/runtime/**`, `native/transfer/**` | Third-party version references and copied sources are protected inputs. | Preserve verbatim and use their manifests/verifiers, not editorial replacement. | HIGH |
| F28 UPDATE REQUIRED | `README.md` Basic Usage and noninteractive examples | Secrets/passwords in argv shown before safer interactive usage. | Prefer hidden interactive add and the existing password-file guide; keep exact CLI contracts in the manual. | HIGH |
| F29 UPDATE REQUIRED — deferred | `native/README.md` opening | Says nothing loads the native library yet, despite the explicit experimental adapter/configurator. | Correct alongside the separate transfer stabilization branch; do not merge its runtime or source-pin changes into this audit. Preserve experimental and paired-acceptance limits. | HIGH |
| F30 UPDATE REQUIRED | `docs/ux.md:13` | Calls GUI future work and applies the CLI UX contract to that future GUI. | Identify the existing GUI workflow/design records separately, preserving CLI contract and shared vault safety. | HIGH |

Local link scan initially reported two `Get-AppxPackage` paths: both are
PowerShell expressions inside fenced code, not broken Markdown links. The scan
must exclude fenced code. There is no confirmed dead local file target from
that initial set. Fragment slugs and remote permissions need separate checking;
do not remove links merely because a scanner sees 403 or cannot render them.

No byte-identical document duplicates were found among the 95 authored documents
at the baseline. Conceptual overlap remains between README, manual and Windows
guide; resolve it through an authoritative guide and concise links, not blind
file merging. The initial local-Markdown inbound scan identified 13 navigation
candidates: `BRANDING.md`, the release-0.10.0 capture README, five archive reports,
the two `docs/codex` instruction copies, `docs/design/gui-accounts.md`,
`docs/design/vault-file-extension.md`, `docs/msix-roadmap.md` and the MSIX asset
README. Some have immutable GitHub links, code-path references or deliberate
tooling use. These are not proven orphaned files. Archive/index/branding
navigation corrections address the safe subset.

## Phase 2 — positioning review

| Location | CURRENT MESSAGE at baseline | RECOMMENDED MESSAGE | RATIONALE |
| --- | --- | --- | --- |
| README opening and badges | Generic Python manager; PyPI dominates download context. | Offline Windows desktop authenticator, Store CTA; Python is an additional channel. | A new user should find the supported GUI without interpreting developer tooling. |
| README feature/screenshot/quick-start order | CLI/Textual details and historical captures dominate. | GUI accounts, QR import, encrypted backups and Store onboarding first. | Shows implemented everyday workflows rather than the project's origins. |
| Documentation homepage | v1.0 authorization, preview documents and old release checklist. | Current Windows user guide and 1.1 release record; contracts/history below. | Separates user instructions from implementation evidence. |
| Windows install guide | Unsigned 1.0.0 Inno installer is the only route. | Store first; older direct download clearly labeled. | Store-delivered signed packages and unsigned ingestion assets must not be conflated. |
| Manual overview | Command-line token manager. | Desktop authenticator with a Windows GUI and additional CLI/Textual workflows. | Keeps supported advanced workflows without defining the whole product by them. |
| GitHub About description | Reliability/extensibility and future cross-platform UI. | Offline Windows desktop authenticator with encrypted local vault, QR import and backups; available on Microsoft Store. | Describes delivered value; cross-platform GUI is not currently promised. External edit deferred. |
| Landing page, direct read | Current Store/GUI launch messaging. | KEEP. | The cached terminal/future-GUI extraction is stale. No blind site rewrite. |
| Transfer and native docs | Experimental protocol and partially accepted host builds. | KEEP this scope. | Product maturity does not imply transfer readiness or PQ readiness. |

The exact phrase `future GUI` occurs at baseline `docs/ux.md:13` and requires
the F30 scope correction. `upcoming desktop version` and `planned Windows support`
were not found in the authored document scan. Relevant
semantic matches include the AGENTS full-GUI denial, docs-index GUI previews,
development source-run preview, and roadmap future release wording. All
`preview`, `experimental`, `not implemented`, `planned`, roadmap and release
occurrences are listed with baseline file/line in the status inventory. The
frozen transfer v0.3 contract's no-implementation statement is historical source
text; preserve it and explain status outside that document.

## Phase 3 — version consistency decisions

The companion version CSV provides FILE, LINE, TYPE OF REFERENCE, CURRENT VALUE,
RECOMMENDED VALUE and ACTION, including full line context. The principal decisions:

| FILE | TYPE OF REFERENCE | CURRENT VALUE | RECOMMENDED VALUE | ACTION |
| --- | --- | --- | --- | --- |
| `pyproject.toml`, package `__init__.py` | App source version | 1.1.1 | unchanged | KEEP |
| GitHub release / MSIX | Published version | 1.1.1 / 1.1.1.0 | unchanged | KEEP |
| PyPI | Published Python channel | 1.0.0 | unchanged | KEEP; no publication in audit |
| `README.md` install | Package pin | `desktop-2fa==1.0.0` | `desktop-2fa` | UPDATE; user gets latest published Python package |
| `README.md` expected output | Fixed version | Prints 1.0.0 | Prints installed version | UPDATE |
| User guide, manual, docs homepage | Current desktop scope | 1.0.0 | Windows 1.x with link to 1.1 record | UPDATE |
| Privacy scope | Product line | 1.1.0 | Windows 1.x | UPDATE without behavior change |
| Store/windows screenshot reports | Capture provenance | 1.1.0 / 1.0.0 | unchanged | KEEP; explicitly historical captures |
| Store/window About images | Visible version | 1.1.0 / 1.0.0 | unchanged | KEEP in capture collection, omit stale About from current README hero |
| Loose `version_list_ss.png`, `add_interactive.png` | Visible terminal version | 0.7.1 | unchanged | KEEP pending provenance; do not advertise as current |
| CLI/Textual screenshots and docs | Historical feature/capture version | 0.10.0 / 0.11.0 | unchanged | KEEP under historical/secondary navigation |
| Roadmaps and release evidence | Dated baseline and artifact identities | Multiple versions | unchanged | Banner historical scope, never relabel evidence |
| Fixture manifests and test-only installer revisions | Compatibility/test inputs | Multiple versions | unchanged | KEEP immutable |
| Dependencies/SDK/Qt/tool pins | Component versions | Multiple versions | unchanged | Outside editorial version synchronization |
| Transfer document/profile/wire versions | Protocol identifiers | v0.3, v1, Watch v2 | unchanged | Independent namespaces, not app release numbers |

Visual inspection covered the English Store and v1 About images and two loose
terminal captures. Other captures were inventoried using paths, capture-report
versions and hashes, not exhaustive OCR. Do not claim every image was visually
revalidated or that current synthetic source captures are installed acceptance.

## Phase 4 — structure decisions

| Collection | Decision | Reason |
| --- | --- | --- |
| README and Windows user guide | KEEP, update | Primary public entry points; do not make a new competing guide. |
| User manual | KEEP | Large useful CLI/output/recovery contract; improve scope rather than rewriting the whole manual. |
| Docs homepage | KEEP, reorganize links | Separate current use, maintenance/contracts and release/design history. |
| GUI design/security files | KEEP, label design history | Still referenced for behavior/threat boundaries; moving would break many links. |
| v1/MSIX roadmaps, GUI spike, S19 inventory | ARCHIVE candidate; banner in place first | Preserve source/hash/decision context and existing issue links. |
| `docs/archive` reports | KEEP, improve navigation | Existing historical boundary and provenance are valuable. |
| Release records and MSIX acceptance | KEEP | Exact-artifact evidence belongs beside active maintenance instructions. |
| Installation text duplicated across README/manual/guide | MERGE conceptually through links | Keep the Windows guide authoritative; concise summaries elsewhere. No wholesale file merge. |
| Branding guidance | KEEP, correct ownership | Application artwork and separate website artwork are different collections. |
| Old loose screenshots | REMOVE candidate only | No automatic deletion; external use/provenance unresolved. |
| Legal sources, fixtures, copied protocol/native sources | KEEP unchanged | Legal, reproducibility and compatibility obligations. |

Every authored document has a row in the document inventory, including keep
decisions and confidence. No file removal or physical archive move is authorized
by the mere presence of a candidate label.

## Phase 5 — prioritized cleanup plan

| Priority | Task / findings | Risk | Verification |
| --- | --- | --- | --- |
| 1 — first impressions | README Store/GUI lead, concise install, GUI gallery, current local help (F01–F04, F28) | LOW | Review wording against release record; inspect selected images and target paths. |
| 1 — first impressions | Windows Store onboarding and separate Inno route (F05) | LOW | Check channel/signing distinction and existing guide recovery text. |
| 1 — external metadata | Recommend GitHub About correction | LOW technical, public edit | Preview exact copy; no external update made in this task. |
| 2 — consistency | Index/manual/security/privacy/crypto version and status wording, CLI/GUI scope (F06–F11, F30) | LOW | Preserve contracts and hash evidence; diff review and local links. |
| 2 — contributor guidance | AGENTS GUI module correction (F08) | LOW | Compare real entry points and optional GUI dependency in pyproject. |
| 2 — maintenance docs | Branding and current source-run distinction (F12, F16) | LOW | Verify resource paths; don't invent missing SVGs. |
| 3 — organization | In-place historical banners, archive index links (F13–F15, F17, F24) | LOW | No moves; keep body evidence and incoming links. |
| 3 — organization | Deduplicate lengthy command reference in README | MEDIUM | Defer large removal until dedicated review; manual remains authoritative. |
| 4 — history | Move old roadmaps/design reports to archive | MEDIUM | Defer; inventory inbound links and preserve provenance first. |
| 4 — assets | Remove old unreferenced screenshots or recapture every version-bearing screen | MEDIUM | Defer; external consumers and original provenance first. |

## Phase 6 — bounded implementation

After presenting findings, apply only the LOW-risk editorial work above in
separate reviewable commits: audit evidence first, product messaging second,
version/status and historical navigation third. No automatic archive moves,
deletions, screenshot regeneration, release/publication, GitHub metadata edits
or site deployment. No test claim is inferred from this plan; executed checks
and remaining limitations will be recorded after edits.

## Applied changes and verification

The safe editorial subset is implemented on this audit branch:

- README now leads with the Windows GUI and Store installation, keeps CLI/Textual
  as an additional channel, uses unpinned pip installation and links to historical
  galleries. Existing Store account/QR captures replace the embedded old gallery;
  no image bytes were regenerated. Maintained absolute README URLs also work when
  the README is rendered outside GitHub, such as on PyPI; their local target
  paths were checked. This does not publish an updated PyPI page.
- Windows onboarding separates Store signing/install/update/private-storage
  behavior from the older unsigned Inno installer. Existing account/recovery
  procedures remain. The manual and index distinguish the 1.1.1 Store update
  from the separately published 1.0.0 Python channel.
- Contributor instructions now identify the actual GUI. Security/privacy/crypto
  and CLI UX introductions describe the delivered scope without changing
  cryptographic parameters, data practices, CLI behavior or release evidence.
- Branding paths identify actual application resources. Development guidance
  distinguishes the current source run from historical feature-preview scripts.
- Nine historical records gained in-place scope banners; the archive index
  gained links. No file was moved or deleted. F29 native-status wording remains
  deferred to the independent transfer branch. GitHub About copy remains a
  recommendation, and the already-current landing page is unchanged.

Executed checks:

- Direct HTTP checks: all 191 baseline URL rows returned 200; content, fragments
  and authenticated views are not implied by that result.
- Markdown parser target check after edits: **370 file/directory/image targets**,
  including README maintained-branch URLs mapped to local paths, **zero missing**.
  An earlier simple check misclassified a valid directory link; the corrected
  check accepts directory targets. A separate slug-based check inspected **36
  local Markdown fragment targets**, with no missing anchor candidates. This is
  an approximation of GitHub heading slugs, not browser testing of every renderer.
- Capture provenance: **17 present images** (six selected Store images and eleven
  windows-v1 images) match their existing capture-report SHA256 values. The Store
  report also lists unselected views; their absence from that directory is
  documented and is not reported as missing submission assets. Historical source
  hashes were not revalidated against current source.
- All six audit CSV files have consistent row/column schemas. Snapshot hashes and
  line references describe the pre-edit baseline, not the resulting documentation.
- Changed-path guard confirms Markdown/CSV only; no application, workflow,
  packaging, native, fixture or screenshot content changed.
- `git diff --check` passes. Git's LF/CRLF conversion notices are not whitespace
  failures. No application tests, GUI capture run, Store installation, Watch
  builds/device tests, new CI run or release operation was performed for this
  documentation-only task.

Remaining work is intentionally review-dependent: actual archive relocation,
asset deletion/provenance, full image OCR/recapture, external metadata changes
and transfer readiness. None is claimed complete because the editorial fixes
passed link/whitespace checks.

## Approved execution follow-up

The owner approved execution of the LOW-risk editorial subset only. The five
existing local commits already implement the messaging, version/status, branding,
Windows guide, AGENTS and historical-banner changes described above. They were
retained without rewriting their history. The follow-up completes the safe F26
navigation subset: the design index links account-list and vault-filename
contracts and branding; development guidance links the active AGENTS instructions
and explicitly distinguishes the retained reference copies.

Before the follow-up commit, Markdown file/image/directory targets and local
heading-fragment candidates were checked again, including README maintained
GitHub links resolved against local paths. The documentation-only path guard and
`git diff --check` were also rerun. No external HTTP requests or external changes
were made during this approved follow-up. Earlier HTTP observations remain dated
audit evidence, not a new verification of remote content.

No relocation, deletion, screenshot regeneration or modification of application,
test, packaging, workflow, native, transfer or asset files is part of the audit
branch. The previous five commits were also checked for this allowed path scope;
this retrospective check does not claim that additional checks ran before their
original creation. Deferred findings retain their original scope and reasons.


## PR validation correction

PR #175 CI exposed the existing `test_readme_links` contract requiring absolute,
commit-pinned repository links in the published README. The audit initially
selected `main` links and did not run that documentation-specific regression;
its earlier local target checks did not cover this requirement.

README links now pin `60857b9cbde54cc1dad9573002027cc7cc3b9139`, which contains
the approved current documentation, rather than the old release-era snapshots.
This supersedes F03's maintained-branch recommendation and the implementation
notes about branch URLs above. New documentation revisions should update these
pins deliberately. Only README and this audit note change; the existing test,
application and assets remain untouched. The failed CI is not counted as a pass.

## Kilo review dispositions — PR #175

Review of `aa527ed`: five comments, no critical findings. The dispositions below
are proposed for explicit maintainer acceptance before merge under AGENTS.md.
Successful CI alone does not provide that acceptance.

| Comment | Disposition | Evidence / boundary |
| --- | --- | --- |
| README pins create maintenance burden and differ from HEAD | Accept the maintenance concern; retain the reviewed snapshot pin and add the update procedure to `docs/development.md`. | The target snapshot already contains the intended guide changes. A README cannot pin the SHA of its own not-yet-created commit; matching HEAD is not the test contract. |
| Transfer link points to an audit-branch commit | Retain the immutable link and the remote audit branch; use the subsequently approved rebase merge. | Classic protection requires linear history on `main`, despite the repository-level merge-commit setting. Preserve reachability of `60857b9` through the retained branch; do not claim it becomes an ancestor of `main`. Do not substitute `/main/` or change transfer documentation here. |
| CI pinning contract supersedes F03 | Acknowledge; preserve the correction record and document the test/procedure for future audits. | F03's original recommendation remains historical; the PR validation correction explicitly supersedes it. |
| `docs/ux.md` still categorized UPDATE REQUIRED | Preserve the baseline category; add a separate execution note identifying the implemented F30 correction. | The CSV is a baseline snapshot, not a live backlog. Replacing the original category would misrepresent the audited state. |
| `native/README.md` lacks a visible deferred category | Preserve the baseline category; add a separate execution note explicitly marked DEFERRED for F29. | The existing recommended action already defers it. No native or transfer file is edited in this PR. |

The added CSV `EXECUTION NOTE` column distinguishes these two outcomes without
changing baseline findings. Blank notes on other rows do not imply completion;
consult the report's applied/deferred scope. Local validation for this follow-up
checks Markdown targets/anchors, the existing README regression, CSV shape and
the documentation-only diff before committing. No application, test, workflow,
packaging, native, transfer or asset change is introduced.

## Accepted merge-method adjustment

The maintainer explicitly accepted all five dispositions. CI and the subsequent
Kilo review of `6a79118` passed, with Kilo reporting no issues. GitHub then
rejected a merge commit: classic `main` protection has
`required_linear_history=true`, although repository-level settings allow merge
commits. No protection or repository setting was changed.

The maintainer approved rebase merge while retaining the remote audit branch.
This supersedes the earlier merge-commit proposal. Keep
`docs/product-consistency-audit` containing `60857b9` unchanged after merge so
the pinned README targets remain reachable. The development guide now documents
this retention obligation and deliberate future repinning. These documentation
clarifications require fresh checks; the prior green CI is not evidence for
the amended HEAD.
