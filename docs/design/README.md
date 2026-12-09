# GUI foundation proposals — issue #114

Historical GUI foundation proposals and implementation records. The Windows GUI
is delivered; use the [Windows user guide](../windows-user-guide.md). Review requests
below describe their original milestones, not outstanding release-wide blockers.

Related implementation and compatibility records:

- [Account list, search, live codes and clipboard boundaries](gui-accounts.md)
- [Vault filename extension and historical-path compatibility](vault-file-extension.md)
- [Application artwork and website branding reference](../../BRANDING.md)

Status: sidebar (A), dark palette, blue accents, Segoe UI and spacing are approved.
Five-language scope and automatic Windows-language selection with manual override
are approved. Icons and remaining operation states still need review.
This work directly contributes to Desktop-2FA v1.0 Windows usability.

Open [the local interactive mockup](gui-foundation.html) in a browser. It has no
external assets, requests, storage, vault access or actual clipboard operations.
Do not enter real credentials. Fields are read-only and accounts use reserved
`.invalid` addresses. Codes/countdowns are static placeholders, not real TOTP.
The HTML is a design reference, not a new web frontend or production framework.
The approved application framework remains PySide6 Widgets.

## Proposed directions

| Direction | Intended benefit | Tradeoff |
| --- | --- | --- |
| A: sidebar | Stable labeled destinations; room to orient a novice user | Less horizontal account space at small window widths |
| B: top navigation | More width for accounts; compact application shell | Navigation can wrap at narrow widths |

Both use the same proposed Segoe UI typography, blue accents and dark surfaces.
Palette provenance: local `BRANDING.md` (#58a6ff, #1f6feb, #0d1117, #161b22), with
adjusted text/border colors as proposals for legibility. The live product page
https://desktop-2fa.org is the product reference; no pixel-perfect match or live
CSS/font extraction is claimed. Branding references SVGs under `/public/` that
are not present in this repository; no replacement logo/icon is chosen here.
The wordmark is text. Final icons require maintainer approval and license review.

## Screen coverage

- First launch: create/open/restore choices, no developer commands.
- Create: password/repeat and no-reset warning; location flow remains to agree.
- Unlock: password and optional static failure state.
- Accounts: search placeholder, list, code/countdown placeholders and explicit copy.
- Add/edit: manual fields and advanced-parameter placeholder; edit scope undecided.
- QR: source and preview areas; input sources/decoder remain undecided.
- Backup/restore: encrypted-copy language, password and explicit replacement warning.
- Settings/About: proposed layout; approved five-language selector with automatic
  Windows-language mode and manual override. Other settings remain undecided.

Mockup navigation can visit unlocked screens freely and does not model real
authorization. Actual flows must preserve existing per-operation authentication,
password policy, inactivity/manual locking, validation and stale-write handling.
No approval of this mockup changes security behavior or storage compatibility.
Busy, empty, confirmation, validation and detailed operation-authentication states
need a second design pass after the layout direction is chosen. Error text needs
review against actual exception behavior before implementation.

## Maintainer decisions requested

1. A (sidebar) is approved as the GUI foundation. B remains an alternative reference.
2. The maintainer approved the dark palette, blue accents, Segoe UI and spacing.
3. Approved v1.0 languages: English, Polish, German, Italian and Japanese. Follow
   Windows display-language preferences automatically, with a persistent manual
   override and a way to return to automatic mode. The mockup remains Polish;
   its selector demonstrates the requirement, not functioning translations.

See [localization requirements](localization.md). Localization infrastructure
must precede production screen text, rather than being added only in Settings.

Later design review must approve icons and all remaining states. A chosen layout
alone does not complete #114. The Qt shell is tracked separately in #115.

## Verification

Review local structure/links and `git diff --check`. Validate screen switching,
layout selection and absence of external resources. Browser preview evidence,
where collected, is separate from PySide6 keyboard, Narrator and DPI acceptance.
No Python regression suite is required for a standalone design document/mockup.

Local Edge preview: all 11 screen selections produced a heading; both layouts
had no horizontal page overflow at widths 1280, 850 and 800 on the account screen.
Keyboard activation switched the layout, and the unlock error state displayed.
No additional resource loads were observed; CSP blocks connections and forms.
The initial headless screenshot launch in the sandbox produced no image. A
separate temporary Edge profile outside the sandbox was used for the successful
local inspection; no existing browser profile or account data was accessed.

Text contrast calculations (relative luminance) for the proposed flat colors:
body/background 16.02:1, muted text/surface 8.32:1, blue text/surface 6.85:1,
white primary-button text/blue fill 4.63:1. These samples do not certify every
state, scaling behavior or accessibility of the eventual Qt implementation.

Inspected browser captures: [A](layout-a.png), [B](layout-b.png). They show the
design review controls and a simulated application shell, not native Qt windows.
These captures precede the five-language selector requirement; account layout
is unchanged, and the settings selector is available in the current mockup.
Validation script/profile files remain under ignored `build/gui-design/`.

## Manual account creation — #118

The maintainer approved the main-area form, masked key/password and collapsible
advanced parameters. See the [interaction, security review and native synthetic
capture](gui-add-account.md). This issue is delivered in one PR; editing/deletion
remain in #119.


## Account editing and deletion — #119

The maintainer approved independent service/account labels and textual Edit/Delete
row actions. See the [implementation plan, compatibility review and native Windows
previews](gui-edit-account.md). One PR includes the worker, forms, translations,
failure regressions and documentation. Secret/TOTP settings and CLI rename semantics
remain unchanged. QR import remains #120.

## Offline QR import — #120

The maintainer approved PNG/JPEG files, explicitly pasted clipboard images and
zxing-cpp. See the [interaction, limits and safety review](gui-qr-import.md).
One account per confirmation; camera and automatic screen capture are future work.

## Encrypted backups and restore — #121

The maintainer approved export/restore to new files only and the Backups forms.
See the [interaction, compatibility and write-safety review](gui-backup-restore.md).
Restore is available while locked and keeps the backup password.

## Settings and About — #122

The maintainer approved the existing language preference, read-only security/file
guidance and actual version/author/license metadata. See [interaction, resource
packaging and native previews](gui-settings-about.md). No timeout or crypto controls.
