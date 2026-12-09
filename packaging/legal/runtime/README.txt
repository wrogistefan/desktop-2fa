Desktop-2FA: third-party runtime notices and corresponding source
================================================================

Desktop-2FA itself is licensed under Apache License 2.0. Third-party components
retain their own copyright and license terms. Nothing in the application terms
restricts rights granted by those third-party licenses, including modification
of LGPL libraries and reverse engineering for debugging such modifications.

Qt 6.12.1, PySide6 Essentials and Shiboken6
----------------------------------------
Copyright (C) The Qt Company Ltd. and other contributors.
The Qt Core/Gui/Widgets libraries and PySide/Shiboken bindings are used under
the LGPL version 3 option. Full LGPLv3 and GPLv3 texts are in
upstream/qtbase/LICENSES and upstream/pyside/LICENSES. Qt translations retain
their separately supplied license/exception texts under upstream/qttranslations.
Native libraries remain separate DLL/PYD files; they are not statically linked
into the Desktop-2FA executable. Qt/PySide have not been locally modified.

The sources/ directory shipped alongside these notices contains complete,
version-matched official Qt Base, PySide/Shiboken and Qt translations archives.
upstream/SOURCE-INDEX.json records their URLs and SHA256 hashes. Upstream
attribution JSON files, referenced license files and license catalogs are
preserved verbatim under upstream/. This is a conservative reference superset:
build tools, examples and components not shipped by Desktop-2FA also occur there.
Their inclusion does not assert that every referenced component is in this app.

Python and other native components
----------------------------------
Python 3.13.11 and its bundled-library notices are in
other/Python-3.13.11-LICENSE.txt (Python Software Foundation and contributors).
OpenSSL license texts for Python's 3.0.18 and cryptography's bundled 4.1.1 are
under other/. Mesa llvmpipe and LLVM reference notices are also under other/.
The software OpenGL fallback is opengl32sw.dll. Original distribution metadata,
license files and SBOMs for cryptography, Argon2, CFFI, Pydantic, ZXing and the
other Python dependencies remain in the sibling _internal/*.dist-info folders.
zxcvbn-python's upstream MIT notice is supplied separately under other/.
That directory also retains the PyInstaller bootloader exception, Argon2's
upstream license, nanobind/robin-map notices and Zint backend copyright/license
headers. nanobind 3.1.0 is the upstream ZXing CMake fallback reference; no exact
binding-generator version is inferred for the prebuilt wheel from that alone.

rust-reference/ preserves notices from the exact upstream Cargo.lock dependency
sets for cryptography and pydantic-core, including retained historical versions
and the 1.1.1 core update. This includes build/dev/target-specific
dependencies, not all of which are linked into the shipped Windows extensions.
SOURCE-INDEX.json records their source URLs and Cargo.lock-verified SHA256s.
Microsoft Visual C++ runtime DLLs are Microsoft redistributable components,
not licensed under LGPL or Apache by this project. Their distribution remains
subject to Microsoft's runtime redistribution terms.

Modification, rebuilding and installation information
-----------------------------------------------------
Public application source and build scripts:
https://github.com/wrogistefan/desktop-2fa
The exact source commit and dependency versions are in _internal/BUILD-INFO.json.
Retrieve that commit, install Python 3.13.11 x64, create .venv and install the
pinned scripts/gui-windows-requirements.txt. Build compatible modified Qt/PySide
from the included upstream sources using their included build instructions and
the same public ABI. Install those replacement libraries into your build venv.
Run scripts/build_gui_windows.ps1. This produces a normal unpackaged onedir app
under dist/windows/Desktop2FA that can be run without a Store signing key.
Our build integrity checks are development checks, not a prohibition on modifying
the libraries; update reviewed pins/material inventories for your modified build.

Alternatively copy the entire installed app payload (Desktop2FA.exe plus
_internal) into a user-writable directory and replace compatible DLL/PYD files
there. Do not patch the protected WindowsApps directory or a Store signature.
Run the copied Desktop2FA.exe normally; the app supports unpackaged launch.
Keep the Qt plugins and matching ABI/version dependencies together. A rebuild
is preferable when changing ABI. Replacing a library may break functionality;
retain synthetic test data and the original libraries while testing.

For MSIX distribution of a modified build, select your own package identity and
signing certificate and install that package through supported Windows developer
deployment. The original developer's Store certificate/private key is neither
required nor provided. No activation secret or device lockdown is imposed by
Desktop-2FA. Windows administrator/enterprise policies can independently restrict
installation or program execution.

These materials describe the selected distribution route and reproducible
technical evidence. They are not a legal opinion, security certification or
proof that every possible modification will run correctly.
