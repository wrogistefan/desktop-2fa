# Desktop-2FA privacy policy

Updated: 9 December 2026 (product-scope wording only). Publisher: Łukasz Perek.
Scope: Desktop-2FA Windows 1.x desktop application. Data practices are unchanged.

## Information processed on your device

Desktop-2FA processes the account labels, issuers, authenticator secrets and TOTP
settings you enter or import to generate authentication codes locally. Your
password is used locally to unlock or create an encrypted vault. The developer
does not receive your vault, password, secrets or generated codes through the app.
No developer account, advertising or application analytics service is required.
The desktop app does not upload your data or provide cloud synchronization.

Vaults and encrypted backups are files on your device at locations you choose.
The application uses Argon2id password-based key derivation and AES-256-GCM
authenticated encryption. Account information is available in decrypted memory
while unlocked; Python does not guarantee secure erasure of memory. Local
preferences, such as the interface language, are stored separately from the vault.

When you select a QR image file or explicitly import an image from the clipboard,
the app processes that image locally. Copying a code places it on the Windows
clipboard. Other applications, clipboard history or operating-system clipboard
synchronization may access copied content according to your Windows settings.
The app cannot revoke copies already made by other software.

## Your choices and retention

You can edit or remove accounts, create encrypted backups, lock the application
and delete files you control. Keep the backup password: the developer cannot
recover a forgotten password or decrypt your vault. Keep backups outside
package-private storage. Uninstalling the app does not delete vaults and backups
you saved in external user-selected directories; package-private settings may be
removed. Deleting a file does not guarantee erasure from backups, synchronized
folders or storage media. If you choose a cloud-synchronized folder, its provider
handles that copy under its own terms; Desktop-2FA does not operate that service.

## Store, Windows and support services

Microsoft Store distribution, updates and Windows diagnostics are operated by
Microsoft under its own privacy terms. They are separate from application vault
processing. The developer does not obtain your authenticator data from them.

If you voluntarily contact the project through
[GitHub issues](https://github.com/wrogistefan/desktop-2fa/issues), GitHub processes
your account and submitted content under its privacy terms. Public issues are
visible to others. Share only synthetic examples; never submit passwords,
authenticator secrets, QR codes, vaults, backups or authentication codes.
Submitted support content is used to investigate the reported issue. You control
what you submit; use GitHub's controls or contact the maintainer through the issue
for correction/removal requests, subject to GitHub's retention and public copies.

Changes to the application's data practices will be reflected in this policy.
