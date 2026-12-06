# Windows executable — #124

One issue and PR cover the product EXE build, metadata, approved icon, dependency
inspection, regression checks and delivery evidence. The installer (#125),
automated artifact pipeline (#126) and release-candidate approval (#128) remain
separate work. This directly supports the Windows v1.0 release.

## Repository review and delivery order

The existing `build_gui_vault.ps1` produces feature previews without a permanent
product filename or Windows version resource. Generic Qt collection also pulls
in optional native plugins, QML, virtual keyboard and `Qt6Network.dll`, despite
excluding the Python QtNetwork module. Pydantic's generic hook can additionally
collect installed mypy development modules and optional terminal-formatting
packages. These are excluded from the product GUI. No core vault change is needed.

1. Keep the approved PyInstaller onedir and Windows 11 x64 target.
2. Pin build/runtime inputs, use `Desktop2FA.exe`, generate version metadata from
   the actual project version and fail on runtime/project version disagreement.
3. Limit native Qt plugins and inspect the resulting Python archive and DLLs;
   reject transfer/CLI/Textual/network-product and development dependencies.
4. Obtain maintainer icon approval, then package the chosen asset consistently.
5. Verify native resources and code fingerprints, run isolated packaged-payload
   and native EXE probes, and deliver an exact-hash ZIP for clean-host acceptance.

## Building

Use the existing project virtual environment on Windows x64, with matching
`scripts/gui-windows-requirements.txt` inputs. These are build-environment pins;
they do not alter project dependency ranges, vault/KDF parameters or CLI installs.
If provisioning a build environment, install those requirements with its Python;
the build refuses version mismatches rather than silently updating packages.

```powershell
& scripts/build_gui_windows.ps1
.venv/Scripts/python.exe scripts/gui_windows_smoke.py
```

The first command compiles reviewed TS catalogs, builds
`dist/windows/Desktop2FA/Desktop2FA.exe` and verifies the folder. It produces
`dist/windows/Desktop2FA-manifest.json` with per-file SHA256 hashes, actual Python
and dependency versions, source commit, tracked/source-script dirty state and
the requirements-file hash. This is repeatable configuration and provenance,
not a claim of byte-for-byte identical output across hosts/Python patch versions.
Do not distribute diagnostic builds with uncommitted inputs as release artifacts.
Verification refreshes commit/dirty state and a hash of tracked source/build inputs
after packaging; a mismatch fails the build. The previous manifest is invalidated
before rebuilding and the new manifest is published by atomic replacement only
after all checks succeed.

The entire `Desktop2FA` folder, including `_internal`, is required. End users do
not install Python. Version 0.11.0 identifies the historical #124 builds. The
accepted #128 release build uses 1.0.0; see the [current release checklist](release-v1.0.md).
Building does not publish v1.0, create a release tag, sign the EXE or install the product.

## Artifact checks

- Windows PE machine x64, graphical subsystem, numeric/string file/product
  version, product name, author and original filename agree with source.
- Packaged application code fingerprints match source, ignoring build-path and
  line-number differences; all ten app TS/QM resources and both canonical legal
  documents match byte for byte.
- Only Qt Core/Gui/Widgets DLLs and qwindows/qjpeg/qico/modern-Windows-style
  plugins are allowed. PNG support is built in; JPEG uses the bundled plugin.
- The Python archive rejects transfer, Textual, CLI, discovery packages, build
  tools and non-Widgets Qt modules. This is not a claim that the bundled Python
  standard library contains no socket code, or proof of zero network activity.
  Compiled `.pyd` module paths are checked too, including forbidden Qt bindings.
  Application code fingerprints include Python 3.11+ exception-handler tables.
- Native extensions include cryptography, Argon2, Pydantic, Qt and zxing-cpp.
  Their exact artifact bytes are covered by the manifest.
- Runtime distribution metadata/legal resources are retained. Qt metadata in
  the installed wheels and zxcvbn's absent standalone license file require a
  final third-party notice/source-offer review in #128 before public distribution;
  collecting metadata alone is not a declaration of license compliance.

## Isolated payload probe and limits

`gui_windows_smoke.py` copies only the built payload to a temporary directory
whose name contains Polish and Japanese characters. It extracts the already
verified Python archive there, then starts the current build interpreter with
`-I -S` from outside the checkout. The child has no installed site-packages and
asserts that native libraries originate in the copied artifact. It tests locked
startup/manual lock, five translations, local legal text, PNG/JPEG QR decoding,
synthetic vault roundtrip and wrong-password file preservation. It creates no
default vault and uses temporary GUI preferences.

This is a dependency-isolation probe, not the frozen bootloader or a computer
without Python. Native EXE launch/close and maintainer clean-Windows tests are
separate evidence. Final installer, OS scaling, Narrator and full release gates
are tracked in #125/#128. Tests do not establish security. Watch, pairing,
transfer and networking implementation stay deferred.
Extracted module names must be canonical identifiers; resolved output paths must
remain inside the temporary copied payload before any file is written. The child
process uses an argv list with `shell=False` and a constant smoke-test program;
paths are arguments, not shell code. This tool runs only trusted locally built
artifacts; it is not a sandbox for executing downloaded executables.

## Build references

- [PyInstaller options and Windows resources](https://pyinstaller.org/en/stable/usage.html).
- [Versioned spec configuration](https://pyinstaller.org/en/stable/spec-files.html).
- [Qt for Python with PyInstaller](https://doc.qt.io/qtforpython-6/deployment/deployment-pyinstaller.html).

## Approved icon

The maintainer supplied the final designer artwork, `logo poprawione.png`, on
2026-12-05 and approved this revision without the large circular backdrop,
replacing the artwork in preview r2 and the earlier text-mark proposals.
`app/resources/desktop2fa.png` is a byte-identical copy: 1254 x 1254 pixels,
SHA256 `1d0ae987862d2439c1c375ee23338b34e991b906b206d3641c08b5714b29b04c`.
The original is opaque; its black background, brighter blue border, lettering
and underline are preserved. No background removal, cropping, recoloring or
redesign is performed. Earlier shield/SVG lettering variants are not shipped.
The EXE resource and Qt window/application icons use that same ICO. A stable
`Desktop2FA.Desktop` AppUserModelID groups Windows taskbar windows. No file
association is registered. `scripts/generate_gui_icon.py` regenerates the nine-size
ICO from the supplied PNG using aspect-preserving smooth downsampling. The product
build uses the committed ICO and does not render text or depend on a font at runtime.
The product name remains Desktop-2FA; changing the icon text does not rename
CLI commands, settings keys or file formats. No site-repository changes are made.

## Development verification — 2026-12-05

- 23 build-policy/optional-import tests passed (22 packaging cases plus the
  historical Qt-optional import check); Ruff, targeted Black and source mypy passed.
- The second diagnostic build passed artifact inspection: 172 files, 34
  application modules and matching catalogs/legal resources. An earlier check
  mistakenly classified mypy's plugin directory as Qt plugins; the check now
  scopes that rule to PySide6, and the spec excludes mypy/development modules.
- PE inspection confirmed x64 GUI subsystem and matching numeric/string metadata.
- Isolated copied-payload smoke passed without installed site-packages: five
  languages, two image formats, synthetic vault roundtrip, wrong-password file
  preservation and locked startup/manual lock.
- Native EXE window creation/normal close passed (exit 0) from a copied Polish/
  Japanese path. This is local developer-host evidence, not clean-host acceptance.
- These diagnostic builds preceded final icon selection and committed-source
  delivery. Exact hashes and current-source evidence for each delivered build
  are recorded in [PR #149](https://github.com/wrogistefan/desktop-2fa/pull/149).
  Artifact delivery does not imply maintainer acceptance or v1.0 release approval.
