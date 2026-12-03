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

## Approved implementation direction and remaining review

- English fallback, Qt TS/QM with QTranslator, separate QSettings INI preferences
  and live retranslation without restart/re-unlock are approved by the maintainer.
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

### Approved mechanisms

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
  The adapter is implemented separately in `app/windows_language.py`, PR #134.

## Qt integration slice

`app/config.py` stores only the language preference through QSettings INI format,
UserScope, organization/application `Desktop-2FA`. On Windows this resolves under
`%APPDATA%\Desktop-2FA\Desktop-2FA.ini`; it is separate from the existing CLI TOML
and vault. Tests and the technical preview supply explicit temporary paths.
No migration of existing CLI settings or vaults is performed. Malformed settings
are reported explicitly, not overwritten with defaults. Failed writes are errors;
the translation controller removes its candidate translator and keeps the previous
active language/state. QSettings provides persistence mechanics, not encryption;
never add passwords, keys, URIs or codes to these preferences.

`app/localization.py` owns the installed QTranslator and the backing QM bytes,
uses only bundled catalogs and exposes explicit detection/catalog-fallback flags.
Missing/corrupt catalogs retain English source text instead of producing a blank
screen. Widgets retranslate existing labels on LanguageChange; they must not
rebuild input fields or alter session/authentication state. The live test checks
synthetic unsaved text, cursor and focus; actual locked/unlocked vault flows still
need integration tests when those screens exist.

Five initial TS/QM catalogs contain 14 seed messages each, including a numerus
message. These are working translations, not the completed v1.0 screen copy or
native-language review. Extend all five catalogs as each GUI feature lands.
TS sources and generated, platform-independent QM resources are versioned;
`scripts/compile_gui_translations.py` rebuilds them offline using pinned Qt tools.
Catalog tests check completeness, placeholders, TS/QM agreement for ordinary
messages and compiled Polish/Japanese plural behavior.

The optional `gui` extra installs PySide6 Essentials; normal CLI installation
does not acquire a mandatory Qt dependency. `.github/workflows/gui-localization.yml`
installs this extra and runs focused checks on Windows runners with Python 3.11
and 3.13, including regeneration consistency. This additional workflow does not
change the existing release gate or authorize publication. Its remote results
must be checked separately; local Windows 3.13 is not CI/matrix evidence.

### Technical preview and evidence

```powershell
.venv/Scripts/python.exe -m pip install ".[dev,gui]"
.venv/Scripts/python.exe scripts/compile_gui_translations.py
.venv/Scripts/python.exe scripts/gui_language_preview.py
./scripts/build_gui_language_preview.ps1
```

The build additionally needs PyInstaller from `scripts/gui-spike-requirements.txt`.
The preview uses temporary language preferences by default. An explicit
`--settings <test-INI-path>` allows persistence checks across restarts without
using default application settings. It is a neutral technical window, not the
approved product layout. No vault or clipboard is accessed. A `--smoke-report`
path runs through all five languages and reports only pass/fail and language IDs.

Local validation: 65 focused tests passed (policy, Windows adapter, Qt settings,
catalogs and existing probe keyboard cases). Ruff, targeted Black, mypy for source
and new Python scripts, wheel build, source smoke and pinned actionlint passed.
Another 44 existing wheel-boundary/release-check tests passed after adding the
optional dependency and catalog resources. The final EXE smoke exited 0 after
switching through all five catalogs and checking test-INI persistence and input
preservation. This is local Windows 11/Python 3.13 evidence, not clean-machine proof.
An initial repeat test run could not access the shared pytest temporary directory;
the successful run used a fresh workspace-owned `build/gui-languages/pytest-final-1`
and disabled pytest cache. Black CLI worker processes stalled in the sandbox;
the standard targeted check succeeded outside it. Existing untracked
`native/tools/check_replay.py` was left unchanged.

All five catalogs loaded from the wheel ZIP rather than the checkout. The native
Windows adapter also succeeded in a local read-only probe. The full regression
suite was not rerun: crypto, vault storage, TOTP and CLI implementations are
unchanged. Clean-machine language-preview execution, complete screen translations,
human translation review, Narrator and full scaling/font checks remain pending.

Native Qt/Windows rendering of the Japanese preview was visually inspected and
the seed labels rendered as glyphs on this host. The offscreen Qt renderer showed
boxes even for Latin text; offscreen behavior tests must not be used as evidence
of native font rendering. Neither observation establishes font coverage on every
Windows installation or correctness of the translations.

Local technical output:
`dist/gui-languages/Desktop2FA-Languages/Desktop2FA-Languages.exe`, SHA-256
`0A847AAE0BDC983067400E67D7870A4C4DFC825A7C7EAEFF386F2D8569FAA3AA`.
Copy the whole application folder, or use
`dist/gui-languages/Desktop2FA-Languages-win11-x64.zip`, SHA-256
`A8F0A95DCF78D8144B32A391E9A461209DD63C7ED136000E2B991DB44540F5A7`.
Artifacts are local and unpublished. Default Qt plugin collection still requires
production minimization and license inventory as documented for the first probe.

CI caught a compiler-discovery bug in the first workflow run: ordinary Windows
Python places console tools under `Scripts`, unlike the tested venv interpreter
whose executable is already there. Discovery now uses the current interpreter's
`sysconfig.get_path("scripts")`, never an unrelated executable from PATH. Three
synthetic tool-discovery tests cover ordinary Windows layout, POSIX layout and
missing compiler. Recompiled catalogs match the versioned QM resources.

A compatibility review also caught the historical `app.config` import contract
used by the CLI-only installed smoke test. QSettings is now imported lazily only
when GUI storage is used. A subprocess test blocks PySide6 imports and verifies
legacy imports still work; the rebuilt wheel ZIP passed the same boundary check.
Source type checking with the base Python package paths also passed for the four
language/config modules, independently of installed GUI stubs.

Final build input: `52a5ac0`. The [GUI CI run](https://github.com/wrogistefan/desktop-2fa/actions/runs/47143041051)
passed both Python 3.11 and 3.13 jobs on that commit. Earlier failed compiler
discovery is retained above as the reason for the regression tests. This run
does not validate the separate native-transfer workflow or the full main CI graph.

Sources: [Qt translations](https://doc.qt.io/qtforpython-6.8/tutorials/basictutorial/translations.html),
[QSettings](https://doc.qt.io/qt-6/qsettings.html),
[QLocale UI language preferences](https://doc.qt.io/qt-6/qlocale.html#uiLanguages),
[Windows display-language API](https://learn.microsoft.com/en-us/windows/win32/api/winnls/nf-winnls-getuserpreferreduilanguages).
