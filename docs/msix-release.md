# MSIX release build and acceptance

Target version: **1.1.0 / MSIX 1.1.0.0**. Status: implementation in progress;
no Store certification or public MSIX availability is claimed.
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
./scripts/test_msix_installed.ps1 -Package '<synthetic-candidate.msix>' -DisposableHost -RunWack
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
PowerShell scripts, and [Polish acceptance instructions](../packaging/msix/ACCEPTANCE.pl.md).
No Python is required on the receiving Windows host. The owner confirmed they
will run acceptance on a separate Windows machine. The optional `-ManualAcceptance`
step keeps the test GUI open for the checklist, then checks retention of the
synthetic files in its explicit external `manual-data` directory after removal.

Local full regression run at the initial implementation: **2124 passed,
10 skipped**, one existing zxcvbn deprecation warning. Later packaging/review
changes have focused regression coverage; final CI and candidate hashes must be
recorded against the final source commit rather than inferred from that run.

No public release should be marked ready while any mandatory gate is pending.
