# v1.0 GUI localization requirements

Tracking: [issue #131](https://github.com/wrogistefan/desktop-2fa/issues/131),
coordinated with GUI shell #115, Settings #122 and design review #114.

Maintainer-approved scope: English (`en`), Polish (`pl`), German (`de`), Italian
(`it`) and Japanese (`ja`). Select automatically from Windows display-language
preferences and allow manual selection in Settings. Sidebar layout A is the
preferred design direction; other visual decisions remain subject to review.

## Required behavior

- On first launch use automatic mode. Language choice must follow Windows UI
  language preferences, not be inferred solely from country, keyboard or regional
  date/number settings. Document and test the actual API behavior on Windows.
- Match regional variants to their supported base language (for example `de-AT`
  to German, `en-GB` to English). Use the ordered Windows preference list when
  available. If no supported language can be selected, use English; this fallback
  is explicitly approved by the maintainer, including missing preferences.
- Persist an explicit manual choice outside the vault; it takes precedence over
  automatic detection. Provide a visible way to return to automatic mode.
- Include language names in their own language: English, Polski, Deutsch,
  Italiano, 日本語. Keep Settings/language selection discoverable before unlocking.
- Localize all GUI screens, onboarding, menus, tooltips, confirmations, validation
  and safe errors, including empty/busy/failure states. Do not expose raw backend
  exceptions as translated messages or include secrets in translation inputs.
- Preserve existing authentication, locking and safe-write behavior when changing
  language. Do not change vault format, stored account text, TOTP parameters,
  generated code digits or existing CLI output contracts.
- Ship translation resources with the application and use them offline. No
  translation service, language download or other network feature is authorized.

## Decisions still to consult

- English fallback for unsupported Windows language is approved. Catalog format,
  preference storage and activation behavior remain implementation decisions.
- Localization mechanism/catalog format, preference storage and language-change
  activation (live or on restart) require a concrete implementation proposal.
- Final translations and typography need review; Segoe UI alone does not prove
  correct Japanese glyph coverage. Verify installed font fallback on Windows 11.

## Acceptance evidence

- Deterministic tests for automatic/manual precedence, supported regional tags,
  ordered preferences, unsupported/missing language and return to automatic.
- Check persisted manual choice after restart; automatic mode follows changed
  Windows language preferences. Test before and after unlocking using synthetic
  data and without weakening session boundaries.
- Catalog completeness, placeholder integrity and plural handling, especially
  Polish forms and Japanese messages. Translator review is separate from tests;
  do not claim native-language quality from catalog completeness alone.
- Inspect every screen in all five languages, including longer German labels,
  Japanese text, keyboard navigation and 100/150/200% display scaling.
- Verify packaged offline resources in the Windows EXE; no missing catalog causes
  a blank screen, unhandled error or accidental display of secret-bearing input.

The Polish HTML mockup is a design reference, not an implementation of Windows
language detection or a completed set of translations.
