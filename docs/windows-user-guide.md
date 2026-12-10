# Desktop-2FA — Windows user guide

Current Store publication and dependency-patch status: see the
[1.1 release record](release-1.1.md).

Desktop-2FA stores time-based two-factor authentication accounts in an encrypted
file on your computer. The Windows application works offline and does not need
Python. It supports Windows 11 x64 and English, Polish, German, Italian and
Japanese. Install it through Microsoft Store. Windows 10, ARM64 and device
synchronization are not supported by this Windows release.

This guide covers the Windows 1.x application; the current published Store update
is **1.1.1**. **About** shows your installed version. See the
[release record](release-1.1.md) for publication and acceptance evidence. The
[1.0.0 checklist](release-v1.0.md) preserves the older direct-installer evidence.

## Install and start

### Microsoft Store — recommended

1. Open [Desktop-2FA on Microsoft Store](https://apps.microsoft.com/detail/9PJ2PJ2TS8K3)
   and install it. Python and a separate installer are not required.
2. Start **Desktop-2FA** from the Start menu. It opens locked; choosing a vault
   file never unlocks it.
3. Use **Settings** to choose a language, or keep automatic selection from your
   Windows display-language preferences.

The Store delivers signed MSIX packages and manages package updates. Installation
and updates need network access; vault operations and code generation work
offline. Signing identifies the distribution package; it is not an independent
security audit. GitHub release `.msix` files are unsigned Store-ingestion inputs,
not signed installers for ordinary sideloading.

Keep vaults and backups in a location you control, outside application installation
directories. The Store and direct-download channels share the encrypted vault
format; no conversion is needed. Close all app instances before opening the same
vault from another installation. Store preferences are package-specific; language
settings may differ from an existing direct-download installation.

### Older direct download — Inno installer 1.0.0

This is a separate, older distribution channel. Its instructions, installation
path and unsigned-publisher warning below apply to the Inno package, not Store.

1. Obtain the Windows installer from the project's
   [1.0.0 GitHub release](https://github.com/wrogistefan/desktop-2fa/releases/tag/v1.0.0).
   Choose `Desktop2FA-1.0.0-win11-x64-setup.exe`, not a
   `LIFECYCLE-TEST` package or a source-code archive.
   If the page or installer is unavailable, publication is not complete; do not
   substitute an unrelated download.
2. Close all Desktop-2FA windows before installation or upgrade. Run the installer
   using your normal Windows account. Administrator access is not required.
3. Follow the installer. A Start menu shortcut is included; the desktop shortcut
   is optional and initially unchecked. Installation needs no network connection.
4. Start **Desktop-2FA** from the Start menu. Installation does not start it
   automatically. The application opens locked; choosing a file never unlocks it.
5. Open **Settings** if you want to change the interface language. Automatic mode
   follows supported Windows display-language preferences, with English fallback.
   Changes apply immediately and are remembered.

The Inno application is installed in `%LOCALAPPDATA%\Programs\Desktop-2FA` for the
current user. Keep vaults and backups outside that application directory.
The 1.0.0 Windows installer is unsigned; SHA256 checksums accompany the release. If Windows shows an unknown-publisher or SmartScreen
message, verify the source and the expected artifact with the maintainer before
continuing; a warning-free test on another computer does not authenticate a file.

## Create your first vault

![Create-vault form with empty password fields and an illustrative filename](../assets/screenshots/windows-v1/02-create-en.png)

1. Choose **Create vault**. The file dialog suggests your user profile's
   `.desktop-2fa` directory, normally
   `C:\Users\<username>\.desktop-2fa`, and suggests `vault.d2fa`.
   You can choose a different directory and name. If the suggested directory is
   absent or unavailable, Windows may start elsewhere; browse to a usable
   location or explicitly create the directory using the file dialog.
2. Choose a **new** file. Desktop-2FA refuses to replace an existing file.
   Names without a suffix receive `.d2fa`; explicit existing suffixes are kept.
3. Enter and repeat a strong, unique password, then choose **Create vault**.
   Wait for completion. The password cannot be reset by the app or its author.
   A weak password requires explicit consent unless your security settings reject it.
4. After success, the account list is unlocked. Record where you saved the vault.
   It is a file, not an online account; reinstalling the app will not recreate it.

Cancelling the file dialog creates no vault. The app does not create the suggested
directory before opening the dialog. Existing files are not moved, renamed or
opened automatically.

## Open and lock a vault

Choose **Open existing vault**, select your file and enter its password. The
dialog suggests the same `.desktop-2fa` directory; browse elsewhere if needed.
Choose **All files** to see historical names without `.d2fa`, such as `vault`.
Use the same file when switching between desktop and CLI; they do not synchronize
separate copies. CLI flags and `DESKTOP_2FA_VAULT` overrides apply to the CLI,
not to the desktop file dialog.

If the CLI already uses a historical file named `vault`, open that file in the
desktop. If you explicitly create `vault.d2fa` alongside it, CLI's default
becomes ambiguous: use `--vault` to choose one. Neither interface guesses which
of those files contains your intended accounts.

Choose **Lock** when leaving the computer. Five minutes without input also locks
the vault. The app does not remember the vault password. A language change does
not unlock it. If work is in progress, closing waits for it to finish; locking
or closing cannot undo a write that has already started.

## Add an account

First enable an authenticator app in the service's own security settings. Keep
the service's recovery codes in a safe, separate place. Desktop-2FA does not
enable or disable 2FA at the service for you.

### From a setup key

Unlock the vault and choose **Add account**. Enter the service name, account name
and Base32 setup key supplied by the service. In **Advanced options**, use the
service's algorithm, number of digits and period. The defaults are SHA1, six
digits and 30 seconds; change them only when the service specifies other values.
Enter your vault password and choose **Add account** to save.

### From a QR image

Choose **Import QR**, then **Choose image** for a PNG/JPEG file or **Paste image**
after explicitly copying an image, for example with Windows Snipping Tool.
The app reads the image locally. It does not use a camera or automatically
capture your screen. Use an image with one TOTP setup QR code; HOTP and
batch/migration QR codes are unsupported.

Review the service, account name and code settings. You can correct the two
names. Enter your vault password and choose **Add account** to save. Reading
an image alone does not save an account. **Cancel** discards the pending import.

Image limits: 16 MB, 16 million pixels and 8192 pixels per side. The preview
does not display the secret. The original image and Windows clipboard/history
can still contain it; protect them like the setup key itself.

## Find, copy, edit or remove accounts

![Account list with synthetic example accounts and codes](../assets/screenshots/windows-v1/03-accounts-en.png)

Search by service or account name. The list shows up to 50 accounts per page;
**Previous** and **Next** change pages. Search covers all accounts.

Codes refresh automatically. Check the countdown, then choose **Copy** beside
the intended account and paste into the service's sign-in form before it expires.
If codes are rejected repeatedly, check the selected account and Windows date,
time and time-zone settings. The authenticator itself needs no internet connection.

**Edit** changes service/account labels while preserving the setup key and code
settings. **Delete** asks you to confirm the selected entry and your vault password.
Deleting a local entry does not disable 2FA at the service. Keep recovery codes
and an encrypted backup before removing an important account.

Desktop-2FA copies only when requested. Locking does not clear the Windows
clipboard or its history; take care when pasting or sharing the screen.

## Back up and recover

### Make an encrypted backup

1. Unlock the vault and open **Backups**.
2. Choose **Export backup**, then **Choose new file**. Use a new destination,
   preferably on a separate, protected device or storage location.
3. Enter the vault password and confirm. Wait for the success message.

The backup contains the whole vault and uses the same password. It is a snapshot:
later changes are not added automatically. Make another backup after important
changes. A copy on the same disk alone does not protect against disk loss.

### Restore a backup

![Restore form before choosing the source backup and new destination](../assets/screenshots/windows-v1/07-restore-en.png)

1. Open **Backups** and choose **Restore backup**. This works while locked.
2. Choose the backup and a **new destination file**.
3. Enter the backup's password and confirm.
4. After success, choose **Open restored vault** and unlock it with that password.

Restore keeps the backup's password and writes a separate vault. It does not
merge accounts or replace your working file. An occupied destination is refused;
choose another filename. Test recovery using a new destination before relying
on a backup. Never delete the only usable copy during troubleshooting.

There is no password-reset service or cloud recovery. A forgotten password
cannot be recovered by the author. A lost vault without a usable backup requires
the individual services' recovery procedures; keep their recovery codes separately.

## Updates and uninstall

For the Store installation, use Microsoft Store to obtain updates. Keep an
encrypted backup before upgrading. Windows manages the package lifecycle; the
Inno repair/downgrade rules below do not describe Store updates.

Uninstall either channel through **Settings → Apps → Installed apps**. Your
separately stored vaults and backups are not application package contents.
Store uninstall/reset may remove package-private preferences or files you placed
inside package-managed storage; keep backups elsewhere. Uninstall is not secure
data erasure. See the [MSIX storage boundary](SECURITY.md#msix-deployment-boundary).

For the older **Inno channel**:

Close every Desktop-2FA window, then run the newer ordinary installer under the
same Windows account. Downgrades are refused. Reinstalling the same version is
allowed for repair. If installation or uninstall reports that the app is running,
close it normally and retry; the installer does not terminate it for you.

Vaults and language preferences are preserved during upgrade and uninstall.
Uninstall through **Settings → Apps → Installed apps → Desktop-2FA**. It removes
the installed application and shortcuts, not your separately stored vaults or
backups. It is not a secure data-erasure operation. Previous installed payloads
may use disk space until uninstall.

## Errors and safe next steps

| Message or situation | What to do |
| --- | --- |
| Wrong password, damaged or unsupported file | Check the selected file and password. Try a known-good backup as a separate restored file; do not overwrite the original. |
| A file already exists at the destination | Choose a new filename. Create and restore do not replace existing files. |
| Access or write failure | Check directory permissions and free space, or choose another destination. Preserve the existing file. |
| The file changed or is in use | Close other writers, reopen the vault and check its contents before retrying. |
| The file may have been saved | Reopen/check that destination first. Do not assume failure rolled the write back. |
| Copy failed | Check the account and retry Copy. Avoid sharing clipboard contents in bug reports. |
| Language preference cannot be read or saved | Use the app's fixed error message when reporting the problem. Reinstalling does not necessarily remove saved preferences. |

**About** shows the actual installed version, author and license. **License**
opens the bundled LICENSE/NOTICE offline. When reporting a problem, include the
version, Windows version and steps using synthetic accounts. Never attach a real
vault, password, setup key, QR image or authentication code.

Encryption does not protect an unlocked vault from malware or someone controlling
your Windows session. See the [security model and limitations](SECURITY.md).

## Screenshots and other interfaces

The [Windows GUI screenshots](../assets/screenshots/windows-v1/README.md) use
synthetic data and identify their capture method and build limitations. These
are historical 1.0.0 captures; About in your installed app shows its actual
version. Earlier
terminal/Textual captures illustrate different interfaces.

For Python installation, CLI commands and Textual, see the
[CLI/Textual manual](user_manual.md). For packaging and maintainer checks, see
the [installer technical guide](windows-installer.md) and
[MSIX release instructions](msix-release.md). Watch transfer remains experimental;
pairing and synchronization are not supported Store-release workflows.

## Watch transfer in repository builds

Repository builds with the private transfer component provide **Send accounts
to Watch** after unlocking a vault. **Temporary Watch transfer** on the locked
landing screen creates a memory-only list and no vault file. This section does
not assert availability in previously published installers.

Select eligible accounts (up to 50 at a time), choose the LAN adapter shared
with Watch, and preview the selection. Start the session, open receiving on
Watch and enter its eight-digit code when Desktop requests it. In manual mode,
enter the displayed Desktop IPv4:port on Watch. Approve the accounts on Watch
and wait for **Confirmed saved**. A preview or review is not confirmation of
saving; an unknown outcome means the accounts may already have been added.
Use saved-status checking and only explicitly retry the same accounts.

Keep service recovery codes. Desktop accounts remain intact. Closing the
transfer window clears temporary accounts. Lock, five minutes without input,
or application exit clears transfer data and closes the session; cancellation
cannot undo a save already started on Watch. The operation needs a shared local
network, without an Internet/cloud service. A missing native component gives
an error and leaves ordinary vault operations available.
