# Localized Store screenshots — Desktop-2FA 1.1.0

45 native Windows Qt widget captures: nine views each in English (en), Polish
(pl), German (de), Italian (it) and Japanese (ja). Every PNG is 1366 x 768 and
under 50 MB. Screenshots use the actual shipped translation catalogs, public
synthetic accounts and a fixed clock. No personal desktop, system clipboard,
preferences or vault was read. These are source-widget captures, not evidence
of installation or successful authentication. Forms contain no passwords/keys.

Each language directory contains all nine PNGs and its exact capture-report.json
with source/image hashes. Capture fails if the requested catalog is missing or
falls back. Existing English-only assets in the parent directory are preserved.

| View | Filename prefix |
| --- | --- |
| Locked vault | 01-locked |
| Create vault | 02-create |
| Synthetic accounts | 03-accounts |
| Add account | 04-add |
| QR image import | 05-qr |
| Encrypted backups | 06-backups |
| Restore to a new file | 07-restore |
| Language/security settings | 08-settings |
| Version and license | 09-about |

For example, pl/03-accounts-pl.png belongs in a Polish listing. Assign each set
to the corresponding Partner Center listing language, not all 45 to one listing.
Nine images fit the ten-image desktop limit. The current Store listing prose is
English; localized screenshots do not by themselves translate that prose.

Reproduce from the repository root, using a fresh output directory:

```powershell
foreach ($captureLanguage in @('en','pl','de','it','ja')) {
    .venv/Scripts/python.exe scripts/capture_windows_onboarding.py --store-size --language $captureLanguage --output "build/store-localized-new/$captureLanguage"
    if ($LASTEXITCODE -ne 0) { throw "Capture failed: $captureLanguage" }
}
```

Visually inspect layout and glyph rendering before upload. This review is not
professional linguistic certification of the translations. Displayed codes are
fixed synthetic examples, not current credentials. No Store upload occurred.
