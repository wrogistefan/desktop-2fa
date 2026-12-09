# Microsoft Store submission handoff — 1.1.0

Current Store publication and dependency-patch status: see the
[1.1 release record](release-1.1.md).

Historical preparation checkpoint from 7 December 2026. Its pending-submission
statements are superseded by the linked release record: the owner has confirmed
certification and initiated publication of 1.1.0 and the 1.1.1 update. Parent task: [#165](https://github.com/wrogistefan/desktop-2fa/issues/165).

## Exact package to upload

The file below is the historical candidate already uploaded to the draft.
The runtime-legal-material update requires a replacement with new checksums and
renewed acceptance before certification. See [redistribution closeout](runtime-redistribution.md).

Use the existing unsigned Store candidate from source
`fdb400988cf689e6f8fb25c4e96280ee1c9e295f`, retained in the unpublished v1.1.0
draft as `Desktop2FA-1.1.0.0-x64-kilo-fdb4009.msix`.

- SHA256: `32f82000f5ac04f18378a44871a5c0943f108e8b63dbf060bd1f0259df1bede4`.
- Identity: `ukaszPerek.Desktop-2FA`.
- Publisher: `CN=46A76D20-AF16-4283-924D-62068ED183AF`.
- Publisher display name: `Łukasz Perek`.
- Package version: `1.1.0.0`; x64; Windows 11 minimum build 22000.
- Store ID: `9PJ2PJ2TS8K3`; this is not a manifest developer-ID field.

Never upload TEST ONLY packages, baseline fixtures, test certificates or the SDK
acceptance ZIP. Microsoft signs Store-distributed MSIX packages; the test signing
key is not a Store credential. See [Microsoft signing guidance](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/publish-first-app).

## Owner-selected public distribution

The owner explicitly selected **Public** visibility instead of the proposed
private test group. Keep Free pricing and all available markets. Store-signed
installed acceptance can therefore occur after the owner-authorized public
Store publication; do not claim that sideload acceptance already proves it.
Private groups are optional, not a Microsoft submission requirement. Keep the
GitHub release as a draft until its independent release gate is complete.

Choose the manual publishing hold in Submission options, not the default
immediate publication. Confirm visibility and hold before submitting. Submitting
for certification and publishing the GitHub release are separate owner decisions.
See [submission options](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/manage-submission-options).

## English Store listing copy

Name: **Desktop-2FA**

Short description:

Generate time-based authentication codes offline with a local encrypted vault.

Description:

Desktop-2FA is an offline TOTP authenticator for Windows 11. Keep your accounts in
a password-protected local vault and generate time-based verification codes on
your PC. No cloud account is required.

Add accounts manually or import a supported QR image from a file or the
clipboard. Copy a code when needed, organize your account names, and create
encrypted backups that can be restored to a new file. The interface supports
English, Polish, German, Italian and Japanese.

Vault encryption uses Argon2id and AES-256-GCM. Manual locking and a five-minute
idle lock help limit access while the app is open. Keep your password and an
encrypted backup: the developer cannot recover a forgotten password. Malware
running as your Windows user can still compromise unlocked data or copied codes.

Desktop-2FA supports time-based codes for compatible services. It does not
provide SMS verification, push approval, cloud synchronization or password
recovery. Your Windows clock must be accurate.

Suggested feature bullets:

- Offline TOTP code generation with a local encrypted vault.
- Manual account entry and local QR image import.
- Encrypted backup and restore to a new file.
- Manual and five-minute idle locking.
- Five interface languages.

Suggested search terms: `TOTP`, `authenticator`, `2FA`, `offline`, `encrypted vault`.
Suggested category: Security if available, otherwise the closest Utilities
category. Confirm actual Partner Center choices. The owner selected **Free**
pricing and **all available markets** for the eventual public release. These
choices do not themselves authorize submission or publication. Complete the age-rating questionnaire truthfully;
do not invent a rating or claim that handling local account labels means the
product accesses no personal data.

## Privacy and support

Publish [privacy.md](privacy.md) at a stable public HTTPS URL and verify it works
without sign-in before entering that URL in Partner Center. The GitHub-rendered
document on main is a candidate URL after merge, not a URL already verified here.
Proposed support URL: `https://github.com/wrogistefan/desktop-2fa/issues`.
Review the policy's publisher/contact practices before use. Store policy 10.5.1
requires privacy policies for Win32/Desktop Bridge products, including this
local app: [Store policy](https://learn.microsoft.com/windows/apps/publish/store-policies).

## Screenshots and licenses

The [localized set](../assets/screenshots/store-1.1.0/localized/README.md) contains
nine 1366 x 768 screenshots for each of en/pl/de/it/ja, with capture provenance.
Use each set in its matching listing language. Listing prose below remains
English; screenshots do not replace localized descriptions. For future upload
automation, see [Store API prerequisites](store-automation.md).

Use the six reviewed 1.1.0 PNGs in
[assets/screenshots/store-1.1.0](../assets/screenshots/store-1.1.0/README.md).
They are native Windows Qt widget captures with synthetic data, not
installed-artifact screenshots. All six were visually inspected and verified as
1366 x 768 and under 50 MB. Existing windows-v1 screenshots show 1.0.0 and must
not be relabeled. Desktop screenshots must be at least 1366 x 768 and
under 50 MB; include at least one, preferably several useful views. See
[image requirements](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/screenshots-and-images).

Redistribution review remains open. In the actual candidate, PySide6-Essentials
and shiboken6 6.12.1 METADATA declare LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only,
but their bundled license-file directories contain only LicenseRef-Qt-Commercial.txt.
That filename alone does not establish a commercial-license requirement. Verify
the exact Qt/Python/native component notices, applicable license texts, source
availability and LGPL replacement/relinking requirements before distribution.
Do not silently edit or add files inside the accepted package; any package change
creates new bytes and requires provenance and appropriate renewed acceptance.
References: [upstream package metadata](https://pypi.org/pypi/PySide6-Essentials/6.12.1/json),
[Qt licensing](https://doc.qt.io/qt-6/licensing.html).

## Certification and Store-signed acceptance

Use [certification notes](msix-certification-notes.md), including exact candidate
identity, synthetic test instructions, runFullTrust explanation and historical
WACK limitations. After owner-authorized private submission and distribution,
install from Microsoft Store on the test VM without the synthetic trust
certificate. Check the real PFN `ukaszPerek.Desktop-2FA_hmmrennjgf5v2`, normal
Start launch, vault/backup operations, offline use and uninstall retention.
Record the Store-delivered version and identity. Sideload tests do not establish
this result. A Store rejection must be handled from its actual report.

Before public release, assemble final Inno 1.1.0 and MSIX assets, checksums and
provenance, excluding test/SDK ZIPs and obsolete candidates. Preserve historical
acceptance assets separately; do not delete the only retained evidence. An
unsigned Store MSIX is not a ready-to-double-click sideload installer: the direct
download installation channel remains Inno. Nothing here authorizes publishing.
