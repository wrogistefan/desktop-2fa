# MSIX release build and acceptance

Published baseline: **1.1.1 / MSIX 1.1.1.0**. The maintainer confirmed update
certification and initiated Store publication on 2026-12-09; GitHub Release
v1.1.1 is public. The maintainer also confirmed
Store installation/update and successful vault/account access. #165/#160 are closed.
See the [current release record](release-1.1.md); earlier candidate checkpoints
below retain their original scope and limitations.
Roadmap: [#160](https://github.com/wrogistefan/desktop-2fa/issues/160),
toolchain [#161](https://github.com/wrogistefan/desktop-2fa/issues/161),
runtime [#162](https://github.com/wrogistefan/desktop-2fa/issues/162),
packaging [#163](https://github.com/wrogistefan/desktop-2fa/issues/163),
acceptance [#164](https://github.com/wrogistefan/desktop-2fa/issues/164),
publication [#165](https://github.com/wrogistefan/desktop-2fa/issues/165).

## Authoritative Store identity

`packaging/msix/store-identity.json` contains public product identity supplied by
the owner from Partner Center on 2026-12-07:

| Field | Value |
| --- | --- |
| Package/Identity/Name | `ukaszPerek.Desktop-2FA` |
| Package/Identity/Publisher | `CN=46A76D20-AF16-4283-924D-62068ED183AF` |
| Package/Properties/PublisherDisplayName | `Łukasz Perek` |
| DisplayName | `Desktop-2FA` |
| Expected PFN | `ukaszPerek.Desktop-2FA_hmmrennjgf5v2` |
| Store ID | `9PJ2PJ2TS8K3` |

Windows `PackageFamilyNameFromId` derives the expected PFN from Name/Publisher;
builds refuse a mismatch. Preserve Publisher spelling/case exactly. The manifest
does not contain a separate developer ID, PFN, Package SID or Store listing ID.
Package SID is relevant to services such as WNS, which this application does not
use. No Microsoft account credentials or private keys belong in this JSON.
The Store ID identifies the listing and is retained in build provenance only.
The product may not be live yet; no live listing is inferred from reservation.
See [Microsoft product identity fields](https://learn.microsoft.com/en-us/windows/apps/publish/view-app-identity-details).

The manifest uses Windows.Desktop, Windows 11 minimum `10.0.22000.0`, x64,
`windows.fullTrustApplication` and only `runFullTrust`. Full trust is required
for the Python/Qt desktop runtime and local user-selected vault operations.
No internet, webcam, startup task, elevation or file-association declarations are
added. Restricted-capability review remains Microsoft's decision. `MaxVersionTested`
is a compatibility declaration, not a supported-OS ceiling; update it only with
recorded host acceptance. See [manifest activation schema](https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/uapmanifestschema/element-application).

## Toolchain and build

Run from the repository root using the existing `.venv`. PowerShell script
execution, if restricted, can use `powershell.exe -NoProfile -ExecutionPolicy
Bypass -File <script>` for that process only. Do not change machine policy.

```powershell
./scripts/bootstrap_msix_tools.ps1
./scripts/build_gui_windows.ps1
.venv/Scripts/python.exe scripts/gui_windows_smoke.py
./packaging/msix/build.ps1 -IdentityFile packaging/msix/store-identity.json
```

Stop on any failed command. Build from a reviewed committed checkout: the source
verifier rejects tracked edits and untracked build/runtime inputs. Packaging
inputs are now included in the existing source fingerprint. No existing 1.0.0
accepted installer is modified or relabelled.

Bootstrap downloads official NuGet `Microsoft.Windows.SDK.BuildTools`
**10.0.26100.9457**, checks pinned SHA256
`4c2e0d85f3490e7f7c065c35b4c47fe913b1bc9627e9711ae349b2cdc7edc791`,
extracts under ignored `build/tooling`, and checks Microsoft Authenticode tool
signatures. The builder compares extracted x64 tools and dependencies against
the pinned archive before execution. SDK package version and internal binary
folder (`bin/10.0.26100.0/x64`) are intentionally different. No Visual Studio,
.NET, Windows App SDK or machine-wide SDK is required for MakeAppx.

`scripts/windows_msix.py` reuses the GUI verifier, validates Store identity and
version bounds, derives PFN through Windows, stages only verified file inventory,
generates three PNG sizes from the hash-pinned approved logo, and executes
MakeAppx with validation enabled. Every attempt has private staging and publishes
its immutable output directory only after success, with manifest, payload
inventory, source/tool provenance and SHA256SUMS. Failed attempts cannot replace
an earlier complete candidate. The existing `_internal` runtime remains intact.

Output: `dist/msix/candidate-*/Desktop2FA-1.1.0.0-x64.msix` plus evidence.
`./packaging/msix/build.ps1 -TestIdentity` produces separately named TEST ONLY
artifacts with synthetic identity. Never submit them to Partner Center.

The manual `.github/workflows/store-msix.yml` builds either synthetic (default)
or actual-identity candidates using the same pinned runtime inputs as existing
Windows CI. It does not publish to the Store or GitHub Releases. Run the existing
full CI gate for the chosen commit, and archive candidate evidence beyond the
14-day Actions retention period.

Pull requests changing the MSIX pipeline also build a synthetic candidate and run
its installed smoke on a disposable Windows Server runner (including actual
process package identity). That runner has developer tools and is not clean
Windows 11 or a WACK certification result. GitHub
cannot manually dispatch a newly added workflow by filename until it exists on
the default branch, so this PR trigger validates the workflow before merging.

## Signing and distribution

The Store candidate is unsigned: Microsoft signs the distributed Store package
after certification. A raw unsigned GitHub MSIX is **not** a ready-to-double-click
sideload installer. The existing Inno installer remains the direct-download
channel. Standalone trusted MSIX sideload distribution would need a separate
trusted-signing decision; no commercial signing expense is introduced here.
See [Microsoft signing guidance](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide).

For local installed acceptance, use only a separately signed synthetic package
and a disposable Windows environment. Keep the private key in the certificate
store, never in the release ZIP, repository or issues. Installing certificate
trust or enabling Developer Mode changes host configuration and must be explicit;
the build scripts perform neither. Hashes of the signed test package differ from
the unsigned Store candidate. Record both; do not imply identical bytes.

## Data compatibility and acceptance gates

See the separate [synthetic lifecycle rehearsal](msix-lifecycle-acceptance.md)
for deployment fixtures, external-file retention, Inno coexistence and the
distinct VM interruption scenarios. Preparing a fixture is not passing a test.

No vault format, encryption, path-selection or lock algorithm changes are made.
The packaged process leaves the Windows-assigned AUMID intact. Unpackaged/Inno
launches retain `Desktop2FA.Desktop`; unexpected identity detection errors avoid
assigning that incompatible custom AUMID.

Default vaults remain under `%USERPROFILE%\.desktop-2fa`; custom vaults and
backups remain user-selected external files. Package-private preferences may be
removed by uninstall/reset. Before any uninstall, preserve an encrypted backup
outside package storage and its password. Do not promise that arbitrary vaults
placed inside AppData/Packages survive removal. No automatic migration,
uninstallation of Inno or data deletion is implemented.

Release requires recorded evidence for the exact candidate:

- Full existing CI and local applicable tests/quality checks; Kilo review
  dispositions and explicit owner acceptance if Kilo raises findings.
- Clean Windows 11 x64 without Python/Qt/dev tools: install/Start/taskbar,
  languages, native dialogs, clipboard/QR, offline operation and idle lock.
- Synthetic create/open/backup/restore, wrong password, tampered vault, Unicode
  paths, write failures and cross-channel locking with CLI/Inno.
- Installed version N to N+1, app open/closed, cancellation/failure, uninstall,
  reinstall and recovery from external backup. Store updates do not honor Inno's
  no-process-termination protocol; verify worker termination and durable writes.
- Windows App Certification Kit reports, with warnings/exemptions explained;
  Store flight acceptance of the Store-signed artifact remains distinct.
- Record the installed test host's Windows build and update `MaxVersionTested`
  before release. The initial minimum-value declaration does not claim that
  newer packaged installations have already been accepted.
- Listing description, synthetic screenshots, support URL/contact, privacy
  policy URL, language/accessibility claims, age rating, markets and license
  redistribution review. The manifest alone cannot ensure Store approval.

Downloaded SDK offline layout includes Windows App Certification Kit installers;
BuildTools NuGet alone does not include WACK. WACK installation/reporting and
clean-host evidence must be recorded separately from successful MakeAppx packing.
See [WACK instructions](https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-app-certification-kit).

On a confirmed disposable Windows test account/VM, the installed smoke helper is:

```powershell
# Elevated active PowerShell, after building with -TestIdentity:
./scripts/test_msix_installed.ps1 -Package '<synthetic-candidate.msix>' -PackageSha256 '<independently-trusted-sha256>' -DisposableHost -RunWack
```

This separate test helper explicitly changes certificate trust: it creates a
non-exportable synthetic signing key, temporarily trusts its public certificate,
signs a test copy, installs only the fixed synthetic package identity, checks the
installed inventory and GUI window, optionally runs WACK, and removes its package
and certificates in `finally`. It refuses the real Store identity. The report
does not claim clean-host-without-Python acceptance or upgrade/data-retention
coverage. Review the WACK XML contents, not only its exit code. The non-interactive
installed smoke passed on the disposable Windows Server runner at commit
`7a0ae29` ([run 47851485604](https://github.com/wrogistefan/desktop-2fa/actions/runs/47851485604)),
including signature trust, installed inventory, real GUI window, process package
identity, uninstall and certificate cleanup. This is separate from pending clean
Windows 11/manual acceptance and WACK.

The WACK feature is `OptionId.WindowsSoftwareLogoToolkit` in the official SDK
`UserExperienceManifest.xml`. It was downloaded and installed locally from the
Microsoft-signed 10.0.26100.9457 SDK. Direct execution from the agent's ordinary
session returns WinError 740 (administrator required); installation success is
not a passing certification result.

Before merging, review [Kilo and Sourcery dispositions](msix-review-dispositions.md).

## Python-free owner handoff

Build both identities from the same reviewed commit, then assemble:

```powershell
.venv/Scripts/python.exe scripts/msix_handoff.py --store '<store-candidate-directory>' --synthetic '<synthetic-candidate-directory>'
```

The immutable `dist/msix-handoff/handoff-*/` contains a ZIP and outer SHA256.
It includes the pinned SDK archive, two unsigned candidates with provenance,
PowerShell scripts, and [acceptance instructions](../packaging/msix/ACCEPTANCE.md).
No Python is required on the receiving Windows host. The owner confirmed they
will run acceptance on a separate Windows machine. The optional `-ManualAcceptance`
step keeps the test GUI open for the checklist, then checks retention of the
synthetic files in its explicit external `manual-data` directory after removal.

Local full regression run at the initial implementation: **2124 passed,
10 skipped**, one existing zxcvbn deprecation warning. Later packaging/review
changes have focused regression coverage; final CI and candidate hashes must be
recorded against the final source commit rather than inferred from that run.

No public release should be marked ready while any mandatory gate is pending.

## Owner acceptance received for fdb4009

The owner supplied an installed report for the latest synthetic candidate,
SHA256 `50fa8039d65eff331dc338bac550c91d8eb8b54d636e70d135d467d307a8bfb9`,
version 1.1.0.0 on Windows 10.0.26300.0. It records installed inventory, a GUI
window, an unelevated GUI process with package identity, explicit manual
acceptance and successful uninstall. The owner confirmed the same separate
Windows host, without Python, Qt or developer tools before the original test.

The report SHA256 is
`6aa78d5d46381f31c16b75c6d93e5e13519e91b88cfe45e471fea0fcaffb4ff4`.
WACK was not run for this candidate; no WACK result is inferred. The earlier
97ef116 WACK warning remains historical evidence for that earlier package.
The current report records **zero external synthetic files** checked after
uninstall, so it does not establish external vault/backup retention. Updates,
interruption, coexistence and Store-signed flight acceptance remain pending.

## Owner acceptance evidence: 2026-12-07

The owner reported that all manual checklist tests passed on the designated
Windows test machine. The supplied Windows screenshot shows Windows 11 Home,
version 26H2, build 26300.10075. WACK records OS version `10.0.26300.0`.
The owner also explicitly confirmed that Python, Qt and developer tools were
absent before testing. Both facts are owner attestations, separate from the
automated report flags.

The tested ZIP SHA256 was independently verified against the supplied archive:
`1dcbfdeefc5415f31aea5d14c39a597f79b68fc3eb54efa21f4d7fda6227987a`.
It identifies source commit `d44962834a997a409c52565a5390ae5748b2575a`.
The installation report identifies synthetic MSIX version `1.1.0.0`, source
package SHA256
`2fea9691d3f4bf8a58dbeca473164d4c91256d2f4d5c80a613ef086283afbf8b`.

The supplied installation report confirms installed file integrity, a GUI
window, process package identity and uninstall. Its manual-acceptance and
clean-host flags are false; these flags must not be rewritten to manufacture
automated evidence. The separate owner statement above supplies the manual
result. The report counted zero external synthetic files, so it does not
establish file retention after uninstall.

WACK `10.0.26100.9457` completed a non-partial Centennial run with exit code 0,
but its XML overall result is **WARNING**, not PASS:

| Result | Count | Assessment |
| --- | --- | --- |
| PASS | 22 | Includes package manifest, branding, architecture and other checks. |
| FAIL | 1 | Optional test 88, blocked executables: process-launch API imports and executable-name matches in the PyInstaller executable and bundled Python/Qt/OpenSSL/native dependencies. These matches alone do not establish that the application launches the named executables. |
| WARNING | 1 | Required test 92, DPIAwarenessValidation: could not process Desktop2FA.exe and reported no DPI awareness. Investigate the embedded executable manifest and WACK parsing before disposition or a rebuild. |

Microsoft documents optional Desktop Bridge tests as informational for Store
onboarding; this does not justify ignoring a warning in a required test or
claiming Store certification. See
[required versus optional tests and blocked executables](https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-desktop-bridge-app-tests)
and [Windows executable DPI manifest declarations](https://learn.microsoft.com/en-us/windows/win32/sbscs/application-manifests).

Evidence identifiers (raw local reports and the screenshot are not copied into
the repository, avoiding publication of machine/account details):

- Installed report SHA256:
  `4bf3dbd4a6d051da050eb9468b5cb1c8a8e5f2de593e26fd87ca4bb95f3a0357`.
- WACK XML SHA256:
  `93dee9f597573b6dcd9dac3cc543989d8d9f84ddbd3f5e4365223764d023a76b`.

The existing draft remains an acceptance candidate. DPI review, a documented
optional-test disposition, lifecycle/coexistence evidence,
Store-signed flight acceptance and the remaining
publication/review gates are still outstanding. Preserve this evidence against
the tested commit; a later rebuild requires its own candidate identification.

## DPI follow-up candidate

Inspection of the tested executable's RT_MANIFEST resource confirmed that the
default PyInstaller manifest contained no DPI declaration. Qt normally enables
Per-Monitor DPI Aware V2 at runtime, but this does not supply a static executable
manifest declaration for WACK. The build now embeds
`scripts/gui_windows.manifest`, declaring `PerMonitorV2`, the `true/pm` fallback,
long-path support and `asInvoker` without UI access. The Win32 assembly identity
version is a fixed `1.0.0.0` assembly identifier, independent of the application
release and MSIX Identity version. Package versioning remains unchanged.
The payload verifier checks the actual embedded resource for these settings;
the next WACK run must establish whether this also resolves its binary-parsing
warning. See [Qt high DPI](https://doc.qt.io/qt-6/highdpi.html) and
[PyInstaller manifest support](https://pyinstaller.org/en/stable/spec-files.html#the-windows-application-manifest).

The installed helper now reads WACK XML with DTDs prohibited, records the overall
result and required/optional result counts, and warns on non-clean results. A
required FAIL or overall FAIL fails the helper even if appcert exits with 0.
Warnings remain visible review gates rather than being relabeled as passes.
Synthetic XML regression checks run in the MSIX workflow. New handoffs use an
English `README.md`; the previous ZIP and its evidence remain historical.

Further review hardening requires the fixed synthetic identity in test-mode
builds and checks both candidate and internal MSIX manifest identities during
handoff. Packaging compares the payload to the successful build inventory
without regenerating it; changed/missing/extra files fail instead of receiving
a new trusted inventory. Source identity is rechecked before candidate publication.
This is a trusted-build-host boundary, not protection
against an attacker able to replace both the build record and its payload.

The installed helper requires an independently trusted package SHA256 before
signing/installing, including a digest check of the copied file. Generated
`Run-Acceptance.ps1` pins that value inside the hash-verified handoff. The GUI is
launched manually from Start and its token is checked for lack of elevation;
the helper never launches package code with its administrator token. CI now
uses explicit `-SkipGui` and records GUI checks as false; owner acceptance must
cover actual unelevated GUI behavior. The recovery record and
`cleanup_msix_test.ps1` provide idempotent interrupted-run cleanup. Both
certificate stores are checked; cleanup failures fail the helper. These helper
changes require another installed acceptance run and must not inherit the old
run's result. LICENSE, NOTICE and the PowerShell GUI build entrypoint now also
trigger the MSIX workflow.

## DPI follow-up result: candidate 97ef116

The owner supplied another installed report and WACK XML. The ZIP SHA256 was
independently verified as
`259bdfea569d50b34332dfa78a92955a15f6880e48b29c052868f9dab5e8e9e7`.
The reported synthetic source package SHA256 matches the package in that ZIP:
`743a5bdc78942b490ad8094d89ac9b589777f6e7bf37a737a9df2599a26ff39b`.
Direct extraction from that MSIX confirms the EXE embeds PerMonitorV2, true/pm,
long-path support and asInvoker without UI access. Its EXE SHA256 is
`87b617211cb96e267c1ced11e97251b6fd7a0c60fecf08bdd4e689fadb00c1a0`.

The installed report confirms GUI launch **without elevation**, installed file
integrity, process package identity and uninstall. It does not record manual
acceptance or preservation of any external synthetic files in this run; the
earlier owner attestations remain separate evidence.

WACK still reports 22 PASS, one optional TEST88 FAIL and one required TEST92
WARNING, overall WARNING with exit code 0. TEST92 again says it could not process
Desktop2FA.exe. Thus adding the manifest did not clear the local warning, but
the warning does not establish that the verified declaration is absent. The
cause of WACK's processing failure is not established by these reports.

Microsoft's current [MSIX packaging guidance](https://learn.microsoft.com/en-us/windows/msix/package/packaging-uwp-apps#validate-your-app-package-locally)
states that WACK is deprecated, no longer maintained and available for optional
local checks; official certification occurs in Partner Center. A clean local
WACK run is therefore not a Microsoft prerequisite for submission, and local
warnings must not be presented as a certification result. Existing release gates
require review and disposition of findings, not endless rebuilds solely to
change the local WACK label. The TEST92 disposition remains open pending runtime
evidence and certification notes; other lifecycle/publication gates still apply.

`scripts/inspect_msix_dpi.ps1` collects additional evidence from the running
synthetic app. Keep the existing candidate open using `Run-Acceptance.ps1
-ManualAcceptance`, then run the probe in a second PowerShell from the extracted
directory. It does not install/sign packages, execute the EXE or modify
certificates. It extracts the manifest from the installed EXE using resource-only
mapping, records its hash, and checks the actual main-window context against
PerMonitorV2 using the Windows context-comparison API. This observes one window;
it does not replace scaling/dialog/manual checks. See
[GetWindowDpiAwarenessContext](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowdpiawarenesscontext)
and [AreDpiAwarenessContextsEqual](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-aredpiawarenesscontextsequal).
The probe is a separate diagnostic and does not change candidate 97ef116.

Supplied report SHA256 identifiers (raw reports are retained locally):

- Installed report:
  `a7302fd7ab332b9966fc733990d4fb7dfc8a398f0a2da118eca559ed2b23a037`.
- WACK XML:
  `f007aeeec833404f4537bde4dfa8787b0248f9d959e17728dcd1f2a6ce6b6878`.

## Runtime DPI evidence received

The supplied probe report for candidate 97ef116 records
`window_per_monitor_v2: true` and `window_dpi: 96` for the synthetic package's
main window. This establishes PerMonitorV2 for the observed window at 100%
scaling, not acceptance of every window, monitor arrangement or scaling value.

The reported executable SHA256 matches the EXE bytes in **both** Store and
synthetic packages from the verified ZIP. The supplied installed manifest is
byte-identical to their embedded RT_MANIFEST resources, and its SHA256 matches
the probe report. The runtime evidence therefore belongs to the intended
executable; the Store identity and Store-signed package still require their own
acceptance. No code change or new MSIX build was needed for this diagnostic.

- DPI report SHA256:
  `d8106fe207c37608aa2d336da3e2a744159100204c2d8552a6576d95af9fef5b`.
- Extracted installed manifest SHA256:
  `c342372aa0fb45f3b650b7cb544cd588997d33d0aa2177ea4216beaee188179b`.

TEST92 remains a local processing warning with independently verified static
and runtime DPI evidence. Its internal cause is not established; do not claim
that WACK passed or that Microsoft approved an exemption. The evidence supports
documenting the discrepancy for certification rather than removing the valid
DPI declaration or rebuilding solely to change the WACK label. Draft
[certification notes](msix-certification-notes.md) retain these distinctions.

## Subsequent Kilo review hardening

Python manifest readers now share a size-bounded, explicit XML parser target
that rejects DTDs after encoding detection, including UTF-16. The installed
PowerShell helper explicitly prohibits DTDs and disables external resolution.
Tests cover encoded DTDs and removal of long-path awareness. Artifact upload
runs after job failures; WACK location is configurable. The template's
MaxVersionTested is now 10.0.26300.0, matching the recorded test platform, while
the minimum remains 10.0.22000.0. These source changes affect subsequent builds,
not the immutable candidate 97ef116 or its recorded acceptance evidence.
See the complete [review dispositions](msix-review-dispositions.md).

The complete review-thread audit also led to failure-stage installed reports
when WACK parsing fails, an explicit owner-attestation field instead of a
hardcoded clean-host boolean, handoff CLI input/schema error handling and
explicit rejection of ambiguous Windows filenames. The report field change
applies only to this internal test helper; historical evidence is unchanged.
