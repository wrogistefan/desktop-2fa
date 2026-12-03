# Windows GUI technology and packaging spike

Tracking: [issue #113](https://github.com/wrogistefan/desktop-2fa/issues/113).
Status: research prepared on 2026-12-03; recommendations await maintainer
approval. No GUI dependency installed, prototype implemented or EXE built.
This document contributes directly to the v1.0 Windows release.

## Recommendation for consultation

Use **PySide6 with Qt Widgets** and initially package with **PyInstaller in
windowed, one-directory mode**. This is a proposed decision, not an approved
dependency or visual design. Settle the supported Windows versions and CPU
architectures with the maintainer before the prototype is implemented.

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

## Prototype scope after approval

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
- tkinter is importable; PySide6, PyQt6, CustomTkinter, PyInstaller and cx_Freeze
  are not installed according to module discovery.
- No clean-Windows execution, accessibility campaign, dependency installation,
  packaging build or runtime test has been performed in this research step.
- Exact Windows support, architecture coverage and clean-machine access remain
  to be agreed. Upstream framework support is not application support evidence.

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
