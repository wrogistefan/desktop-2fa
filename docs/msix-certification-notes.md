# MSIX 1.1.0 certification notes (draft)

Historical 1.1.0 candidate notes prepared for Partner Center. This is not a new
submission draft for the published 1.1.1 update. Consult the
[current release record](release-1.1.md) before reusing candidate-specific text.


Prepared for owner review and adaptation to Partner Center's notes for
certification. This document does not submit the package or authorize publishing.
Complete the other release gates in [msix-release.md](msix-release.md) first.

## Candidate identification

- Application: Desktop-2FA, offline desktop authenticator.
- Package Identity Name: `ukaszPerek.Desktop-2FA`.
- Publisher: `CN=46A76D20-AF16-4283-924D-62068ED183AF`.
- Version/architecture: `1.1.0.0`, x64.
- Source commit: `fdb400988cf689e6f8fb25c4e96280ee1c9e295f`.
- Unsigned Store MSIX SHA256:
  `32f82000f5ac04f18378a44871a5c0943f108e8b63dbf060bd1f0259df1bede4`.
- Main EXE SHA256:
  `c14aae4679c3694bde35d0dc4037893256706dbaea208c299625fdf130c18f37`.

## Proposed notes for the reviewer

Desktop-2FA is an offline Windows desktop TOTP authenticator. No service login,
paid account or external test credentials are required. Launch from Start,
choose Create, select a new user-writable external vault path and choose a new
nonempty test password. Add a synthetic account using the public example key
`JBSWY3DPEHPK3PXP` with SHA1, six digits and a 30-second period. Use only a
synthetic label such as `reviewer@example.invalid`; do not use a real account.
Lock, verify rejection of a wrong password, then unlock using the chosen test
password. Test encrypted backup and restore to a different new file. The Windows
clock must be accurate. No developer password or account is supplied or needed.

The runFullTrust capability is required by the existing Python/Qt Win32 desktop
runtime and its local user-selected vault, backup and QR file operations. It runs
as the normal user, without administrator elevation. This is not an AppContainer
sandbox. No startup task, Windows service, camera capture or network capability
is declared. All authenticator processing is local. The Store-signed package
must be tested separately from our synthetic sideload identity.

The owner reported manual and lifecycle acceptance of the fdb4009 synthetic
candidate, including unelevated GUI, installed file inventory, closed/open-app
updates, external data retention, backup recovery and Inno 1.0.0 coexistence.
Deployment tests used a same-payload lower package-version fixture, not a
historical application release. VM power loss while deployment was running left
the baseline usable and a subsequent update succeeded; the internal deployment
phase was not captured. See #162/#164 for the evidence and its limits.

No WACK run is claimed for fdb4009. The following sections preserve historical
97ef116 observations only; do not attach its XML as a test of the current package.

## Historical candidate used for the WACK/DPI observations below

- Source: `97ef1160736d8e2cd4e15574b3203784a4b37ca9`.
- Store MSIX SHA256:
  `80858cddceff8e2214caec99f2008b74d6b60f4d49eef10bb6ebd4da7b9d2d89`.
- Main EXE SHA256:
  `87b617211cb96e267c1ced11e97251b6fd7a0c60fecf08bdd4e689fadb00c1a0`.

## Local test context

Installed tests used the separate synthetic identity
`Desktop2FA.Synthetic.MsixAcceptance`, not the Store identity. The synthetic and
Store candidates contain byte-identical main executables, including their
embedded application manifests. This does not substitute for testing the
Store-signed package. The owner confirmed a separate Windows 11 Home 26H2 host
(build 26300.10075) without Python, Qt or developer tools before testing. The
owner reported the original manual checklist passed; subsequent candidate
evidence confirms unelevated GUI launch, installed file integrity, process
package identity, uninstall and the main-window DPI observation described below.
No additional manual or upgrade acceptance is inferred from those reports.

## WACK TEST92: DPI processing warning

WACK 10.0.26100.9457 reports that it could not process `Desktop2FA.exe`, followed
by a DPI warning. The local overall result remains WARNING (22 PASS, one optional
FAIL and one WARNING); exit code 0 is not treated as a clean pass.

The installed EXE's extracted RT_MANIFEST is byte-identical to the resource in
both candidates. It declares `PerMonitorV2` in the 2016 WindowsSettings namespace,
the legacy `true/pm` fallback and `asInvoker` with `uiAccess=false`. Manifest
SHA256: `c342372aa0fb45f3b650b7cb544cd588997d33d0aa2177ea4216beaee188179b`.

A read-only probe checked the observed main window using
`GetWindowDpiAwarenessContext` and `AreDpiAwarenessContextsEqual` against the
PerMonitorV2 context. The result was true at 96 DPI (100% scaling). This is
evidence for that window and observation, not every dialog or display setting.
The processing warning's internal cause has not been established. No WACK
exemption or successful Store certification is claimed.

## WACK TEST88: optional blocked-executable findings

The optional test flags process-launch API imports and executable-name matches
in the PyInstaller executable and bundled Python, Qt, OpenGL, OpenSSL and native
extensions. These are static findings; the supplied evidence does not establish
that those execution paths ran. No process trace or proof that conditional
library paths can never execute is claimed. Preserve the detailed local XML for
review; do not remove or alter third-party binaries solely to hide these matches.

Microsoft documents optional Desktop Bridge tests as informational for Store
onboarding. Current MSIX packaging guidance also states that WACK is deprecated
and no longer maintained, and that official certification is performed through
Partner Center. These facts do not guarantee package acceptance or waive actual
application requirements:

- [Desktop Bridge required and optional tests](https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-desktop-bridge-app-tests).
- [Current local-validation guidance](https://learn.microsoft.com/en-us/windows/msix/package/packaging-uwp-apps#validate-your-app-package-locally).

Use only synthetic accounts and a new vault during certification. Never provide
real passwords, 2FA secrets, personal vaults, private signing keys or unredacted
machine/account information in notes or attachments.
