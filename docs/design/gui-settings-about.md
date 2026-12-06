# GUI Settings and About — issue #122

Current onboarding is in the [v1.0 Windows guide](../windows-user-guide.md).
For #127, About no longer displays the development-preview label in any of the
five languages. It still shows the actual package version, author and license.
The preview descriptions and captures below preserve historical #122 evidence;
current captures are in [windows-v1](../../assets/screenshots/windows-v1/README.md).

Status: scope and layout approved by the maintainer on 2026-12-05.
Branch `feat/gui-settings-about`; one cohesive PR for #122. Final automated,
standalone and maintainer acceptance evidence is tracked in the issue/PR.

## Release contribution and approved interaction

Completes the v1.0 Settings and About screens for ordinary Windows users.
Settings has Language, Security and Vault file sections, accessible before unlock.
Reuse the existing live language selector: Automatic (Windows), English, Polski,
Deutsch, Italiano and 日本語. Persist only the existing non-secret language choice.
Explain the current five-minute idle lock and explicit vault-file selection;
do not introduce a timeout setting, stored vault location or auto-open behavior.

About displays Desktop-2FA, the actual package version, Development preview,
author Łukasz Perek and Apache License 2.0. The License button opens the bundled
LICENSE and NOTICE as read-only plain text in a separate local window, with a
keyboard-accessible Close button. The license text remains its original English;
UI labels/errors translate live. No new icons, links, host diagnostics, update
checks, cryptographic controls or networking are introduced.

## Repository analysis and dependency order

`DesktopWindow` already owns Settings/About placeholders and the working language
selector. `GuiPreferences` uses a separate atomic QSettings INI; `Localization`
already provides persistence, Windows preference order, fallback and live changes.
Reuse those interfaces and errors instead of introducing another settings store.

1. Add metadata from `desktop_2fa.__version__`, plus offline legal resources.
2. Extend the approved screens and implement read-only license window ownership.
3. Add five translations and synthetic integration/error tests.
4. Verify source and wheel resources, capture native screenshots, build the
   standalone preview, and obtain maintainer acceptance before merge.

The legal resources under `app/legal/` are exact copies of the repository LICENSE
and NOTICE so wheel and PyInstaller builds can use the same local resource loader.
A regression checks byte equality with the canonical files; update the copies
together with the root documents. The GUI build collects them from the current
checkout explicitly. This does not replace the release-wide third-party license
inventory. Version 0.11.0 was the package version for #122. Release work in #128
sets the unpublished candidate to 1.0.0; About displays that actual version.

## Compatibility, boundaries and verification

No Vault, crypto, KDF, TOTP, CLI/Textual, shared data format or historical fixture
changes. No migration. Keep the existing five-minute idle lock and user-selected
vault paths. Settings/About do not load a vault or display its path/data; changing
language does not authenticate or extend idle time. Navigation clears secret forms
through existing session controls. Watch, pairing and sync remain future work.

Read only the two trusted bundled resources, capped at 64 KiB each with strict
UTF-8 decoding. Missing, oversized, empty or invalid files show a fixed localized
reinstall message, without raw exceptions/paths. A retry can recover when resources
are restored. The plain-text viewer has no link navigation. One license window is
owned by its parent; close clears references/restores focus, and parent close also
closes the child. Live translation updates controls without rewriting legal text.

Test exact version/metadata, source/resource byte equality, wheel resource loading
outside the checkout, locked access, manual language persistence and return to
Windows automatic selection, exact labels in all five languages, missing/bad
resources, keyboard close/focus, parent close and absence of persisted vault paths.
Run all existing GUI regressions and quality checks. No full crypto/storage test
rerun is needed for this UI/metadata-only change; release/core CI policy is unchanged.
Tests do not establish security or native accessibility coverage.

## Native Windows previews

Captured with temporary GUI preferences and no open vault. Main windows are
1100×740; the license window is 780×560. Existing approved palette/spacing retained.

![Settings](gui-settings-pl.png)

![About with actual version](gui-about-pl.png)

![Offline LICENSE and NOTICE viewer](gui-license-pl.png)
