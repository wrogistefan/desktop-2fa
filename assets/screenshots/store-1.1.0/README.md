# Desktop-2FA 1.1.0 Store listing screenshots

Six actual native Windows Qt widget captures, visually reviewed and checked at
1366 x 768, under 50 MB each. They show source execution with temporary synthetic
data, not installed Store-package acceptance or mockups. No desktop, personal
vault, system clipboard or personal preferences were captured. Displayed codes
use public synthetic fixtures and a fixed clock; they are not real credentials.

| File | Suggested English caption |
| --- | --- |
| 01-locked-en.png | Create or open a local encrypted vault. |
| 03-accounts-en.png | Generate offline TOTP codes for your accounts. |
| 05-qr-en.png | Import a QR image from a file or the clipboard. |
| 06-backups-en.png | Export an encrypted backup or restore to a new file. |
| 08-settings-en.png | Choose your language and review locking behavior. |
| 09-about-en.png | Desktop-2FA version 1.1.0 and application license. |

Reproduce the full eleven-view capture run from the repository root:

```powershell
.venv/Scripts/python.exe scripts/capture_windows_onboarding.py --store-size --output build/store-captures-new
```

The output directory must be new. capture-report.json is the unchanged report
for all eleven generated views; only the six named images above were selected
for this listing. Verify their hashes against its images_sha256 mapping. The
other five images are not missing submission assets. The report's
sources_sha256 anchors source bytes; it does not assert an installed EXE hash.
