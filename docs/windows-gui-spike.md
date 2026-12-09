# Windows GUI technology and packaging spike

Historical technology-selection and preview evidence for the delivered Windows
GUI. Use the [Windows guide](windows-user-guide.md) for the current application
and [release record](release-1.1.md) for current publication evidence.


Integration review hardening: report-write failures now exit with a fixed
diagnostic and nonzero status; timeout remains failure until thread completion;
repeated Close waits through the existing completion handler without adding
signal connections. Six synthetic Qt regression cases cover these behaviors
and keyboard activation. Original frozen/manual evidence below belongs to the
earlier build, not a rebuilt artifact for these probe-only changes.

Tracking: [issue #113](https://github.com/wrogistefan/desktop-2fa/issues/113).
Status: research and technology choice approved by the maintainer on 2026-12-03.
Prototype built and local source/frozen smoke checks passed; clean-Windows
acceptance remains pending. See the [local evidence](#local-build-evidence).
This document contributes directly to the v1.0 Windows release.

## Recommendation for consultation

Approved: **PySide6 with Qt Widgets**, initially packaged with **PyInstaller in
windowed, one-directory mode**, targeting **Windows 11 x64** for v1.0. Windows 10
and ARM64 are outside declared v1.0 support. This does not approve any product
visual design. The technical probe uses default controls and synthetic data.

Qt Widgets provides a direct Python interface suited to forms, lists, dialogs
and keyboard navigation. It can reuse the existing Vault and TOTP services
without changing cryptography or storage. Styling can follow the product site,
but the maintainer approves all visual choices in issue #114.

One-directory distribution still includes an executable and its Python runtime;
the end user does not install Python. A later installer can distribute that
folder. It avoids per-launch one-file extraction and makes initial inspection
of bundled DLLs, plugins and license notices easier. Actual size, startup time
and usability remain unmeasured until a prototype exists.

## GUI options

These are engineering assessments, not measured performance results.

| Option | Benefits for v1.0 | Costs / risks | Assessment |
| --- | --- | --- | --- |
| PySide6 / Qt Widgets | Official Qt Python bindings; standard desktop controls, layouts, signals/worker support and accessibility infrastructure; direct reuse of Python core | Qt binaries/plugins increase distribution complexity; license compliance and screen-reader/DPI testing required; extensive custom painting can undermine accessibility | Recommended starting point |
| PySide6 / Qt Quick (QML) | Flexible styling and animation; same Python core remains usable | Adds QML language, Python/QML boundary and deployment assets; more concepts to maintain for a forms-oriented release | Revisit if approved mockups need capabilities Widgets cannot reasonably provide |
| CustomTkinter | Python/Tk-based styled controls; MIT-licensed project; relatively simple small forms | More app-specific work for rich account views, navigation and accessibility validation; required assets must be bundled | Viable fallback; no measured size or accessibility advantage claimed |
| Standard tkinter/ttk | Already available in local Python; no additional Python GUI framework dependency | Tcl/Tk still needs distribution; more styling work to meet product-site direction | Useful baseline, less attractive for intended polish |
| PyQt6 | Comparable Qt desktop capabilities | GPL/commercial binding licensing adds a different distribution decision to an Apache-2.0 project | Prefer PySide6 for this evaluation; do not silently change project licensing |

A web UI wrapper or separate native-language application would add a runtime or
bridge/reimplementation to the existing Python core. Neither is proposed for
this milestone without a concrete need. No web server or networking is needed.

## Packaging options

| Option | Benefits | Costs / risks | Assessment |
| --- | --- | --- | --- |
| PyInstaller / onedir | Bundles interpreter and dependencies; inspectable folder; no compiler required for normal application bundling | Native DLL/plugin collection must be verified; builds are OS/architecture-specific | Recommended first experiment |
| PyInstaller / onefile | Single executable for distribution | Extracts bundled files at launch; different startup/temp-directory behavior; does not replace installer testing | Defer unless there is a concrete user requirement |
| pyside6-deploy / Nuitka | Qt-provided deployment tool, using Nuitka; supports standalone deployment | Adds a compilation toolchain and its configuration; more build inputs to maintain | Alternative if PyInstaller fails a documented requirement |

An installer is a separate choice in issue #125. This comparison does not select
its format, signing service, privileges or update mechanism.

## Licensing and dependency control

The repository is Apache-2.0. Qt for Python offers LGPL/GPL/commercial licensing;
the actual modules and bundled third-party components must be inventoried.
Choosing PySide6 does not make all Qt components Apache-2.0 or obligation-free.
Before distribution, verify the selected versions/modules, notices, license
texts, source availability and applicable replacement/relinking requirements.
Prefer the minimal required Widgets modules and dynamic libraries; do not add
WebEngine or optional GPL-only modules. Final compliance must be reviewed against
the actual artifact, not inferred from the framework name.

PyInstaller documents a bundling exception; dependencies retain their own
licenses. CustomTkinter publishes an MIT license. PyQt publishes GPL/commercial
terms. These facts inform the recommendation and are not a legal clearance for
a future artifact.

After approval, select explicit compatible tool versions, record build inputs
and use the existing virtual environment per project instructions. Keep GUI and
build dependencies optional so CLI users are not forced to install Qt. Validate
runtime compatibility with Python >=3.11; local Python 3.13 alone cannot prove it.

## Prototype scope

1. Implement a minimal, plainly labeled technical test window, without selecting
   the product design. Include standard controls, a timer and a background-worker
   completion signal to test the event loop.
2. Verify frozen imports for existing Vault, Argon2/AES-GCM and TOTP modules using
   only synthetic inputs and a temporary directory. No default vault access,
   transfer imports, listener, QR integration or account feature implementation.
3. Build a windowed one-directory EXE with pinned tool versions. Record commands,
   source revision, dependency versions, output size and artifact SHA-256.
4. Test startup, keyboard navigation, resizing, DPI, timer responsiveness and
   worker lifecycle locally. Record actual results, not expectations.
5. Run the artifact offline on a clean agreed Windows target without installed
   Python, using a VM or suitable Windows Sandbox. Map only the artifact and
   synthetic test material, not the repository or real vaults. Disabling PATH
   on the development machine is insufficient evidence of this acceptance item.
6. Record missing DLL/plugin failures, non-ASCII path behavior and limitations.
   Run appropriate code/quality checks and update the roadmap. Keep #113 open
   until its agreed acceptance criteria are met.

The prototype does not select final icons, palette, typography or layout. GUI
threat analysis must cover worker/session lifetime and secret handling before
real account workflows are implemented. The current crypto architecture remains
unchanged.

## Environment and evidence

- Repository inspected: existing Apache-2.0 project; GUI app files are placeholders.
- Existing virtual environment: Python 3.13.11, Windows AMD64.
- Initial module discovery found tkinter, but no additional GUI/bundler packages.
  Following approval, PySide6 6.12.1 and PyInstaller 6.22.3 were installed in the
  existing virtual environment. Python runtime compatibility with 3.11 is still
  unverified by this local 3.13 run.
- Source smoke passed: synthetic vault save/load, wrong-password rejection and
  RFC 6238 comparison succeeded, with 29 event-loop timer ticks during the
  background check. No code or secret is written to the report.
- No clean-Windows execution or accessibility/DPI campaign has been performed.
  Windows 11 x64 is the approved target; clean-machine access remains pending.
  Upstream framework support is not application support evidence.

## Reproduce the technical probe

Run from the repository root in PowerShell:

```powershell
.venv/Scripts/python.exe -m pip install -r scripts/gui-spike-requirements.txt
New-Item -ItemType Directory -Force build/gui-spike | Out-Null
.venv/Scripts/python.exe scripts/gui_spike.py --smoke-report build/gui-spike/source-smoke.json
./scripts/build_gui_spike.ps1
```

The output is `dist/gui-spike/Desktop2FA-Spike/Desktop2FA-Spike.exe` plus its
`_internal` directory. Copy the entire folder for testing, not just the EXE.
Start the EXE normally to inspect the neutral test window, or pass
`--smoke-report <absolute-output-path>` to run once and exit with a JSON result.
The report path is explicit, must have an existing parent directory and should
point to temporary test storage. No logs contain the synthetic key or code.
The probe is not a supported account-management interface or release artifact.

Top-level tools are pinned in the requirements file. Transitive versions from
the actual local environment are recorded in ignored
`build/gui-spike/environment.txt`; this is not yet a locked/reproducible release
environment. CLI runtime dependencies and production entry points are unchanged.

## Local build evidence

Build input: commit `6a73ac1` (prototype source unchanged from the local build).
Builder: Windows 11 build 26300, AMD64, Python 3.13.11, PySide6 6.12.1,
PyInstaller 6.22.3 and hooks-contrib 2026.10. A legacy Windows product-name field
reported Windows 10 Home; the OS build and PyInstaller platform identify Windows
11. This is one development host, not a supported-platform test matrix.

| Check | Result |
| --- | --- |
| Build via `scripts/build_gui_spike.ps1` | Passed; windowed onedir output |
| Source smoke | Passed; 29 timer ticks |
| Frozen smoke, launched with working directory outside repository | Exit 0; passed, frozen=true, 22 timer ticks |
| Frozen smoke from `próba-zażółć` directory | Exit 0; passed, frozen=true, 24 timer ticks |
| Offscreen Qt lifecycle check | Passed: resize and keyboard event; close deferred during worker execution and completed after worker finished |
| Ruff, entire working tree | Passed |
| `.venv/Scripts/python.exe -m pytest -q` | 1591 passed, 8 skipped, 1 zxcvbn deprecation warning; 578.18 seconds |
| Black, new prototype script | Passed |
| Black, all 125 Git-tracked Python files | Passed |
| Black, entire working tree | Failed on pre-existing untracked `native/tools/check_replay.py`; left unchanged |
| mypy, `src` and prototype script | Passed (53 source files plus probe) |
| `pip check` | Passed |
| Clean Windows without Python, network-disabled run, Narrator and DPI campaign | Not performed |

The offscreen event check does not establish screen-reader usability, correct
visual rendering or actual user interaction. Timer counts demonstrate event-loop
progress, not a performance benchmark or responsiveness guarantee.

Local output contains 266 files, 136,877,651 bytes. EXE SHA-256:
`099729B5670554285C72A030FD3F2F54AAF60BD7D9B067D8A4B4E6F4F10A2BE3`.
The entire folder is archived locally at
`dist/gui-spike/Desktop2FA-Spike-win11-x64.zip` (59,155,892 bytes), SHA-256:
`AF6C960389FC175E6FDEC76C859FFF23C7F0BEB71C0A77AD3339ACEA18D48F3A`.
Neither artifact is published or committed; these hashes identify this build,
not an expectation of byte-identical future output.

The PyInstaller Python module inventory includes only the expected Desktop core
packages (crypto, vault, TOTP and supporting utils), with no transfer, CLI or
Textual module. Native inventory still includes `Qt6Network.dll`: PE imports
identify Qt PDF/QML/Quick and `qtuiotouchplugin.dll` as consumers. Bundler default
plugin collection pulls in unnecessary components. Do not equate DLL presence
with network activity or Python module exclusion with native-library exclusion.
The probe itself requests no network operations; no packet-level validation was
performed. A production artifact needs explicit plugin minimization, license
inventory and network-disabled verification before distribution. In particular,
optional components must be reviewed against their own licensing terms.

The build warned about missing `tzdata`; this probe uses no timezone database and
the tested flows passed. Other optional/platform import warnings are retained in
ignored `build/gui-spike/work/Desktop2FA-Spike/warn-Desktop2FA-Spike.txt` for
diagnosis. A successful smoke test does not validate every optional code path.

Issue #113 remains open for clean-Windows-without-Python evidence and the agreed
manual checks. Do not promote this technical probe to a product release.

## Remaining clean-machine acceptance

### Maintainer feedback and keyboard correction

The maintainer reports that the instructed checks on the second Windows 11
environment worked except activation by Enter: Tab focused the button, but Enter
did not start the operation. The supplied OS information identifies Windows 11
Home 26H2, build 26300.10075. No personal details from the screenshot are retained.
This is maintainer-reported evidence, not an independently observed automated
campaign. In a follow-up, the maintainer confirmed the corrected build passed
the Tab/Enter repeat and authorized proceeding to the next task. The keyboard
item is accepted on that reported environment. Narrator remains unverified.

A regression test reproduced the problem: Return and keypad Enter failed to
dispatch the action, while Space worked. The probe now enables Qt's auto-default
behavior for the focused button. All three keyboard cases pass after the change,
including Tab focus followed by exactly one action dispatch. The test substitutes
the operation handler and does not run KDF or access a vault. It skips when the
optional Qt dependency is absent. The earlier offscreen check only delivered a
keyboard event; it did not verify action dispatch and could not catch this bug.

Validation for this correction: `pytest -q tests/test_gui_spike.py` (3 passed),
Ruff (passed), Black for the changed Python files (passed), and
`mypy src scripts/gui_spike.py` (54 files passed). The full-suite result above
belongs to the earlier prototype revision; it was not rerun for this keyboard-only
change. Cryptographic and vault implementation files remain unchanged.

Corrected build input: `f90d3ee`. Rebuild passed; local frozen smoke exited 0
with `passed=true`, `frozen=true` and 23 event-loop ticks. This smoke exercises
the operation but does not press Enter; keyboard activation is covered by the
three Qt regression cases and the maintainer's successful native repeat.
EXE SHA-256:
`B02F82BE1E6EC3DC81BCE216C601607810EBD25CC06814656937D10F256D2D72`.
Use the new local archive
`dist/gui-spike/Desktop2FA-Spike-win11-x64-enter-fix.zip`, SHA-256:
`7D89D02263466C1269CAC1170DFD40FBF719DCE78CF938E776A98A4C033841FB`.
The original archive/hash above identify the earlier build, not this correction.

No WindowsSandbox, VirtualBox, VMware or Hyper-V management command was found
on PATH during this run. This does not prove no virtualization is installed;
no clean VM was provisioned or accessed.

Use a disposable Windows 11 x64 VM or agreed test machine without installed
Python. Copy only the local probe folder/archive and synthetic test material;
do not map the repository, user profile or actual vault. Record OS build and
artifact SHA-256, then disable networking for the run.

1. Extract the complete folder into a path containing non-ASCII characters.
2. Launch `Desktop2FA-Spike.exe`; verify the neutral window and no console.
3. Use Tab/Enter to run the synthetic check. Confirm the timer advances and the
   status passes; close during a repeated check and verify a clean delayed exit.
4. Repeat with `--smoke-report C:\test-output\probe.json` after creating that
   output directory. Check process exit 0 and JSON `passed=true`, `frozen=true`.
5. Check Narrator/control names, keyboard focus, resizing and display scaling
   (100%, 150%, 200%). Record failures rather than marking untested items passed.

Keep the probe private until its actual bundled-component licensing is reviewed.
Record results in this document and #113 before considering it complete.

## Primary sources

Reviewed 2026-12-03. Recheck version-specific requirements when pinning tools.

- [Qt accessibility](https://doc.qt.io/qt-6/accessible.html): keyboard navigation,
  scalable layouts and accessibility facilities; app behavior still needs tests.
- [Qt for Python licensing](https://doc.qt.io/qtforpython-6/licenses.html).
- [Qt deployment tool](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html).
- [Qt supported platforms](https://doc.qt.io/qtforpython-6/overviews/qtdoc-supported-platforms.html):
  support depends on Qt version; pin before committing to Windows coverage.
- [PyInstaller operating mode](https://pyinstaller.org/en/stable/operating-mode.html):
  bundled runtime, platform-specific builds and one-directory/one-file behavior.
- [PyInstaller license and exception](https://pyinstaller.org/en/stable/license.html).
- [CustomTkinter packaging](https://customtkinter.tomschimansky.com/documentation/packaging/).
- [CustomTkinter license](https://github.com/TomSchimansky/CustomTkinter/blob/master/LICENSE).
- [PyQt introduction and licensing](https://www.riverbankcomputing.com/software/pyqt/intro).
