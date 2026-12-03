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

## First implementation slice

`desktop_2fa.app.language.resolve_language` implements only the approved pure
selection policy: manual supported choice, first supported ordered UI preference,
then English. It maps regional/script variants to their base language and rejects
invalid manual choices with a fixed message. It does not read settings, the OS or
the vault and has no Qt dependency. Windows preferences must be supplied by a
future adapter; the formatting locale must not be used as a substitute.

Validation: 26 focused tests passed for manual precedence, ordered preferences,
regional/script tags, case normalization, malformed tags, explicit invalid manual
input, default fallback and return to automatic. Ruff, changed-file Black and
source mypy passed. No full regression suite was rerun for this isolated GUI
policy helper. This does not complete #131 or provide translated screens.

### Concrete proposal awaiting maintainer consultation

- Use Qt's standard `QTranslator` with TS source catalogs and compiled QM files,
  bundled offline with the application. Qt provides plural-selection support;
  completeness and placeholders still need explicit checks and translation review.
- Store only non-secret GUI preferences via `QSettings` in a dedicated per-user
  INI file, separate from the existing CLI TOML and vault. Check write errors;
  report persistence failure without claiming the choice was saved.
- Apply language changes live through Qt LanguageChange/retranslation, preserving
  input, focus and session state. No restart or re-unlock should be required.
- Read ordered display-language preferences through Windows
  `GetUserPreferredUILanguages(MUI_LANGUAGE_NAME)`, using standard-library ctypes.
  A local read-only comparison found Qt's UI-language list differed from that API's
  list. This single-host observation is sufficient to avoid assuming equivalence,
  not to generalize Qt behavior to all machines. Adapter tests must inject
  synthetic API responses, handle failed/changed buffer sizes and verify an
  explicit unavailable-detection result that can use the approved English fallback.
  No direct Windows adapter has been implemented in this slice.

Sources: [Qt translations](https://doc.qt.io/qtforpython-6.8/tutorials/basictutorial/translations.html),
[QSettings](https://doc.qt.io/qt-6/qsettings.html),
[QLocale UI language preferences](https://doc.qt.io/qt-6/qlocale.html#uiLanguages),
[Windows display-language API](https://learn.microsoft.com/en-us/windows/win32/api/winnls/nf-winnls-getuserpreferreduilanguages).
