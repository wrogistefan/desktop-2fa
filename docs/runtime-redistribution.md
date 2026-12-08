# Windows runtime redistribution materials

This is the technical closeout for #169, not a legal opinion or Microsoft
certification. It preserves applicable notices and makes the selected LGPL route
practical without modifying the old accepted fdb4009 artifacts.

## Evidence and retained materials

The original candidate contained distribution metadata and SBOMs, but its
PySide6/shiboken6 license directories only contained commercial-terms text even
though their METADATA declared open-source alternatives. This does not establish
that a commercial license purchase is necessary. The current build explicitly
retains LGPLv3/GPLv3 texts from the official 6.12.1 sources and declares the LGPLv3
option for Qt Core/Gui/Widgets and PySide/Shiboken. Qt translations retain their
separate original license/exception files.

`packaging/legal/runtime/` contains original upstream catalogs, attribution JSON
and referenced license files; Python's combined license/notices (verified
byte-identical to official Python 3.13.11 x64); both OpenSSL version license
texts; zxcvbn's version-tagged MIT notice; Mesa/LLVM notices; and notices from the
upstream cryptography/pydantic-core Cargo.lock sets. Source URLs and hashes are
retained in SOURCE-INDEX files. These upstream reference sets include unused
build/dev/example components and are explicitly not a precise runtime SBOM.
Existing dependency dist-info licenses and SBOMs are preserved separately.
The bootloader's original PyInstaller exception and native Argon2, nanobind/
robin-map and Zint header notices are included as well. The nanobind reference
version comes from upstream ZXing's CMake fallback, not an asserted wheel build
trace. No unrelated tool executable is added to the runtime.

The exact native Windows inventory includes Python 3.13.11 and its native
extensions/OpenSSL 3.0.18/libffi; Qt Core/Gui/Widgets, PySide/Shiboken, selected
Windows/style/image plugins and the software OpenGL fallback; Argon2/CFFI,
cryptography with OpenSSL 4.1.1, pydantic-core, ZXing and Microsoft C/C++ runtime
DLLs. The final payload-manifest records exact file hashes. Microsoft's runtime
DLLs retain Microsoft's redistribution terms; their presence does not make them
LGPL or Apache components. No new runtime library or optional Qt module is added.

The installed About -> License text now prominently identifies Qt and points
to the accompanying third-party materials. Root/source NOTICE copies agree.

## Corresponding source and modification route

The application includes full official Qt Base, PySide/Shiboken and translations
source archives under `_internal/desktop_2fa/app/legal/third-party/sources`.
They are cached in ignored `build/license-sources`, not committed as large binary
archives. `scripts/runtime_legal.py --fetch` downloads only the three fixed
official archives and checks pinned SHA256 before publication; builds can reuse
the verified cache offline. No source download runs in the end-user app.

The accompanying README.txt describes how to retrieve the exact public
application source commit from BUILD-INFO, build with compatible modified
libraries or run a user-writable unpackaged copy. Qt libraries remain separate
DLL/PYD files. The Store-signed package itself cannot be edited in WindowsApps;
the modification route uses an unpackaged build/copy or a package with the user's
own identity/signature. No developer signing key or activation service is needed.
This does not promise ABI compatibility for arbitrary replacement libraries.

Qt's guidance requires notices, corresponding source and practical modification/
installation information, and cautions that distribution terms must preserve
those rights: [Qt LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations).
The [LGPL text](https://doc.qt.io/qt-6/lgpl.html) is included in the package.

Suggested Additional license terms text for owner review in Partner Center:

```text
Desktop-2FA is licensed under the Apache License, Version 2.0. Third-party
components are governed by their respective licenses supplied with the app.
Qt and PySide/Shiboken are used under the GNU LGPL version 3 option. Rights
granted by those licenses, including library modification and reverse
engineering for debugging such modifications, are not restricted by the
application's license. Corresponding sources, notices and rebuilding and
installation information are included in the app's third-party materials.
```

Review any conflicting distribution terms rather than claiming that this text
automatically overrides a platform agreement. No commercial purchase is made.

## Build enforcement and renewed acceptance

- `scripts/import_qt_legal.py` reproduces the Qt notice subset from the three
  pinned local archives. It preserves original bytes and source-member paths.
- `scripts/runtime_legal.py` checks the committed exact legal file set/hashes,
  required documents, dependency-pin fingerprint and corresponding archives.
- PyInstaller collects these materials; final payload verification checks their
  actual installed layout and source hashes. Missing or changed materials fail
  the build rather than producing a best-effort package.
- The source fingerprint covers packaging inputs. New MSIX/Inno artifacts carry
  new source/hash provenance; do not relabel old owner reports or patch old MSIXs.

For the replacement candidate, rerun installed inventory, normal unelevated GUI
launch, About -> License notice visibility, offline vault/backup smoke and
uninstall/cleanup. Existing detailed lifecycle results remain historical
evidence; they do not prove the replacement package's exact bytes. If executable
or native library behavior changes beyond this notice/build update, broaden
acceptance accordingly. Kilo/CI and owner acceptance of any findings remain
required before merging. Store certification remains Microsoft's decision.
