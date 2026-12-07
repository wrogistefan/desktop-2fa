# Microsoft Store publication plan

Implementation update: the owner selected MSIX and supplied Partner Center
identity. See [current MSIX release instructions](msix-release.md) and
[roadmap #160](https://github.com/wrogistefan/desktop-2fa/issues/160).
The assessment below records the original 1.0.0 baseline; scaffold and readiness
statements are historical and superseded by the implementation instructions.

Repository assessment: 2026-12-07. This is a publication design and candidate
scaffold, not a certified package or authorization to publish or purchase signing.
Paths below are relative to the repository root. Microsoft requirements were
checked against the linked official documentation on the assessment date.

## Recommendation and alternatives

Use **MSIX containing the existing full-trust PyInstaller Win32 GUI**. Keep
Inno Setup for direct downloads. Here “native MSIX” means a real MSIX deployment
package, not rewriting Python/Qt as UWP or WinUI. Python, Qt and native extensions
remain bundled. No Windows App SDK, .NET project or Visual Studio `.wapproj` is
needed for the proposed MakeAppx route.

| Route | Fit for this repository | Decision |
| --- | --- | --- |
| MSIX / Desktop Bridge | Existing standalone, per-user, offline GUI; Store handles package deployment, updates and signing | Preferred after gates below |
| Store-listed EXE/MSI | Reuses Inno installer, but requires trusted signing of installer and all included PE files, silent install and immutable HTTPS hosting | Fallback if MSIX behavior cannot be validated |
| MSIX Packaging Tool capture | Can convert an installed legacy product, but captures installer state unnecessarily here | Use only for investigation; package the verified onedir directly |
| Package with external location / sparse identity | Retains responsibility for the external installer and files | No benefit for this self-contained Store payload |
| PWA | Would require a different application and security design | Inappropriate for the present offline desktop product |

Microsoft recommends MSIX for most apps and documents EXE/MSI as an alternative:
[distribution comparison](https://learn.microsoft.com/en-us/windows/apps/distribute-through-store/how-to-distribute-your-win32-app-through-microsoft-store),
[distribution paths](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/choose-distribution-path).
Store signs MSIX without purchasing a commercial certificate; it does not re-sign
EXE/MSI submissions. See [signing guidance](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide).

## Current pipeline and release 1.0.0

1. `pyproject.toml` uses Hatchling for wheel/sdist, version **1.0.0**, Python
   **>=3.11**. This is separate from Windows freezing. CLI entry points are
   `d2fa` / `desktop-2fa`; GUI entry point is `desktop-2fa-gui`.
2. `.github/workflows/ci.yml`, job `windows-release`, uses `windows-2025`,
   Python **3.13.11 x64**, and `scripts/gui-windows-requirements.txt` (including
   PyInstaller **6.22.3**, PySide6 Essentials **6.12.1**, zxing-cpp **3.2.1**).
3. `scripts/build_gui_windows.ps1` compiles translations and invokes
   `scripts/gui_windows.spec`: windowed **onedir**, no UPX, output
   `dist/windows/Desktop2FA/Desktop2FA.exe` plus `_internal/`. This bundles the
   Python runtime, Qt DLLs/plugins, Argon2/cryptography/Pydantic/QR extensions,
   translations, branding, metadata and legal notices.
4. `scripts/gui_windows_build.py` checks clean tracked sources, frozen code
   fingerprints, PE metadata, allowed native modules and resource hashes. It
   emits `dist/windows/Desktop2FA-manifest.json`. The smoke driver is
   `scripts/gui_windows_smoke.py`.
5. `scripts/bootstrap_inno_ci.ps1` obtains checksum-pinned Inno Setup **7.1.1**.
   `scripts/build_windows_installer.ps1` and `scripts/windows_installer.py`
   prepare the verified inventory, then compile `scripts/windows_installer.iss`.
   Output: **`Desktop2FA-1.0.0-win11-x64-setup.exe`**, explicitly unsigned.
6. Inno installs into `%LOCALAPPDATA%\Programs\Desktop-2FA\versions\1.0.0`,
   uses `PrivilegesRequired=lowest`, Windows minimum `10.0.22000`, Start menu
   shortcut and optional desktop shortcut. It rejects downgrades and uses native
   mutex guards rather than terminating running applications.
7. `scripts/smoke_windows_installer_ci.ps1` checks actual installer lifecycle;
   `scripts/windows_release.py` validates evidence and creates a versioned
   candidate ZIP, checksum and provenance. CI retains it for **14 days**.
   The workflow's `publish` job publishes Python distributions to PyPI; there is
   no Store publisher workflow or automated Windows GitHub Release publisher.

No Nuitka, WiX, NSIS or existing MSIX build configuration was found in the
tracked packaging pipeline. Older `build_gui_spike.ps1`, `build_gui_shell.ps1`,
`build_gui_vault.ps1` and `build_gui_language_preview.ps1` are previews, not the
1.0.0 release entry point. Native transfer uses CMake/CFFI and its own workflow
(`native/transfer/CMakeLists.txt`, `native/wheel_hook.py`,
`.github/workflows/transfer-native.yml`); it is excluded from the Windows GUI.

`docs/release-v1.0.md` records publication authorization and the accepted installer
hash `d9420fe8fc77f747ea33065a0afae82652e91a67d2db751c20a19715dedcb4eb`.
It also explains that the Windows candidate source differs from the eventual tag:
do not rebuild or relabel those accepted bytes. This assessment did not verify
the live GitHub release or PyPI state. A future Store candidate needs its own
source/hash/acceptance record. See also `docs/windows-executable.md`,
`docs/windows-installer.md`, `scripts/release_checks.py` and `docs/ci.md`.

## MSIX blockers and compatibility review

“Gate” means unresolved until tested; absence of a code dependency is not proof
that the packaged application works.

| Area | Repository evidence | Finding / required action |
| --- | --- | --- |
| Shell identity | `src/desktop_2fa/app/branding.py`, `app/main.py` | **Code change required:** hardcoded `SetCurrentProcessExplicitAppUserModelID("Desktop2FA.Desktop")` conflicts with packaged identity. Detect package identity using `GetCurrentPackageFullName`; let Windows assign packaged AUMID, retaining current behavior when unpackaged. Test pinned shortcuts and taskbar grouping. |
| Vault location | `src/desktop_2fa/vault_paths.py`, `app/vault_window.py` | `%USERPROFILE%\.desktop-2fa`, native Open/Save dialogs and custom locations. Full-trust MSIX can access user files subject to ACLs; no AppContainer conversion or `broadFileSystemAccess` needed. Verify actual resolved paths and shared visibility with CLI/Inno. Never write vaults under WindowsApps. |
| Atomic writes and locks | `vault/vault.py`, `vault/locking.py`, `vault/durability.py` | Temp file beside target, fsync, replace or create-only hard link, persistent sidecar and Windows `msvcrt` locks. Verify shared lock identity across packaged/unpackaged writers and non-ASCII paths. Hard-link support remains filesystem-dependent; do not weaken create-only semantics for MSIX. Windows parent-directory sync is already a no-op, not a new packaging guarantee. |
| Settings and uninstall | `app/config.py`, `app/password_policy.py` | Qt **INI**, not registry-backed QSettings; user settings and `~/.config/d2fa/config.toml` policy. AppData virtualization may separate packaged preferences and remove package-private data at uninstall. Locate actual files on a test host, document reset/retention, and require encrypted backup outside package storage. Do not promise existing Inno retention semantics without evidence. |
| Startup tasks/services | `app/main.py`, `app/installation_guard.py`, `scripts/windows_installer.iss` | No logon startup registration, scheduled task, service or driver found. “Startup guard” means launch/installation handshake, not autostart. No startup extension or service capability required. |
| Registry | `scripts/windows_installer.iss`; `app/config.py` | Inno reads HKCU64 uninstall DisplayVersion and maintains its installer registration. This belongs to Inno, not application runtime. Omit it from MSIX; do not reproduce the uninstall key. No runtime HKLM-writing dependency found. |
| Installer custom code | `scripts/windows_installer.iss` | Inno mutex checks, version directories, downgrade checks and shortcuts cannot be installed by running Inno inside MSIX. Windows deployment replaces these responsibilities. No custom installer executable in the MSIX. |
| Elevation | Inno `PrivilegesRequired=lowest`, `scripts/gui_windows.spec` | No application admin dependency found. Use medium-integrity full trust, not `allowElevation`. Development certificate trust installation is a separate test-host action. |
| Native global mutex | `app/installation_guard.py` | `Global\Desktop2FA.<hash>` uses native folder identity. MSIX deployment does not acquire the Inno mutex. Test packaged launches while Inno installs/removes, access-denied handling, multiple sessions and folder redirection; decide coexistence without assuming this guard controls Store updates. |
| Runtime DLLs | `scripts/gui_windows.spec`, `gui_windows_build.py`, `gui-windows-requirements.txt` | Bundling is compatible in principle. Keep `_internal` intact. Check PE architecture/imports, Qt plugins, Python DLL and VC runtime on clean Windows without Python/Qt/dev tools. Add a supported framework dependency only if inspection proves one is needed; no runtime downloads. |
| Network / device access | Spec excludes transfer, QtNetwork, CLI/Textual; `transfer/`, `native/` contain separate networking | No network capability needed for this GUI. QR uses local files/clipboard (`app/qr_import.py`), not camera capture. Do not add internet, private-network, webcam or clipboard capabilities. Full trust is not a network sandbox or proof of zero traffic. |
| Immutable package files | Resource reads in `app/branding.py`, `localization.py`, `about.py` | Package resources are read-only; verify no runtime writes or bytecode caching failure under WindowsApps. Keep settings, logs and vaults outside package installation. |
| Certification / licensing | `LICENSE`, `NOTICE`, `BRANDING.md`, bundled Qt/native libraries | Preserve notices; review third-party redistribution obligations including Qt LGPL/commercial terms and bundled runtime notices. Requires human review, not inferred compliance from the project's license alone. |

Microsoft documents [desktop conversion constraints](https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-prepare),
[filesystem and registry virtualization](https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-behind-the-scenes)
and [capabilities](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/app-capability-declarations).
This plan does not change encryption, vault format, shared security requirements
or Watch interoperability. Future storage changes need the regression suite and
threat analysis required by `AGENTS.md`, `docs/SECURITY.md`, `docs/crypto.md` and
`docs/persistence.md`.

Packaging threat review: full trust retains the existing user's filesystem
authority and does not protect decrypted secrets from malware running as that
user. Store signatures authenticate deployed package bytes, not vault correctness.
The main new data-loss risks are virtualized paths creating a second vault,
uninstall/reset removing private state, concurrent channel writes using different
locks, and update termination during a worker operation. The gates below must
demonstrate explicit path selection, preserved encrypted external backups,
shared lock behavior and failure-safe publication. Never include a vault or a
signing private key in candidate artifacts; use synthetic accounts in screenshots.

## Exact package configuration

| Field | Required value / rule |
| --- | --- |
| Identity Name | Exact **Package/Identity/Name** assigned under Partner Center product identity. Not the display name, Inno GUID, GitHub slug or a guessed reverse DNS name. Repository has no assigned Store identity. |
| Publisher | Exact **Package/Identity/Publisher** from the same Partner Center product, including `CN=` and case. A local signing certificate's Subject must match. Do not derive it from `AppPublisher=Łukasz Perek`. |
| PublisherDisplayName | Partner Center publisher display name; independent of Publisher's distinguished name. |
| DisplayName | `Desktop-2FA`, subject to reservation/availability in Partner Center. |
| Application Id / AUMID | `Desktop2FA`; resulting AUMID is `<PackageFamilyName>!Desktop2FA`. Preserve identity across upgrades. |
| Executable / entry point | `Desktop2FA.exe` / `windows.fullTrustApplication`. |
| Capabilities | Only `rescap:Capability Name="runFullTrust"`; explain Python/Qt desktop runtime and local user-selected vault operations during submission. Restricted capability acceptance remains a Store review gate. |
| Architecture | `x64`, matching current Python/native DLL payload. No x86/ARM64/neutral claim; ARM64 emulation does not constitute tested ARM64 support. |
| Device family / minimum | `Windows.Desktop`, `MinVersion="10.0.22000.0"`, preserving Windows 11 scope. |
| MaxVersionTested | Template starts at `10.0.22000.0`; set to the actual verified Windows build before release. It is not a maximum supported OS version. |
| Version | Stable `major.minor.patch.0`, e.g. `1.0.0.0`. Components <=65535, major >0; fourth field reserved as 0. Increase one of the first three for a newly submitted replacement. Packaging-only corrections should get a normal patch release with synchronized product version. |
| Languages | `en`, `pl`, `de`, `it`, `ja`, matching included Qt catalogs; Store listing translations reviewed separately. |
| Signing | Unsigned candidate for Store processing; Store signs distribution package. For local `Add-AppxPackage`, use a matching-subject development certificate and trust its public certificate only on disposable test hosts. Never commit/export a private key with artifacts. |

Identity references: [package identity](https://learn.microsoft.com/en-us/windows/apps/desktop/modernize/package-identity-overview),
[package requirements and versioning](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements).
The actual Publisher and Name cannot be supplied until the owner reserves a product.

## Generated packaging project and commands

```text
packaging/msix/
  AppxManifest.xml.template
  build.ps1
  # workflow implemented at .github/workflows/store-msix.yml
  Assets/README.md              # three approved PNG inputs still required
build/msix/<unique-attempt>/     # generated package root
  AppxManifest.xml
  Desktop2FA.exe
  _internal/...
  Assets/*.png
dist/msix/<unique-attempt>/      # unsigned .msix, hash and payload manifest
```

The scaffold is deliberately separate from the accepted Inno pipeline and is
not enabled in CI. It verifies the current payload and copies only its inventory;
no vault, user directory, installer, test certificate or untracked project file
is an input. Run from a reviewed **committed** checkout (existing source
verification rejects tracked edits), after shell-identity remediation and adding
approved assets. Use the existing `.venv`; do not overwrite it to try this plan.

```powershell
./scripts/build_gui_windows.ps1
.venv/Scripts/python.exe scripts/gui_windows_smoke.py
# Stop if either command fails. Use actual Partner Center values:
./packaging/msix/build.ps1 `
  -IdentityName $env:MSIX_IDENTITY_NAME `
  -Publisher $env:MSIX_PUBLISHER `
  -PublisherDisplayName $env:MSIX_PUBLISHER_DISPLAY_NAME `
  -MakeAppx 'C:/Program Files (x86)/Windows Kits/10/bin/10.0.26100.0/x64/makeappx.exe'
```

Underlying SDK command: `MakeAppx.exe pack /d <stage> /p <output.msix> /h SHA256`.
Do not use `/nv` to bypass validation. For local installation, sign a **separate
test copy** using `SignTool.exe sign /fd SHA256 /sha1 <test-cert-thumbprint>
<test-copy.msix>`, then `Add-AppxPackage -Path <test-copy.msix>`. Record its separate
hash. No signing or trust-store mutation is performed by the scaffold.
See [MakeAppx](https://learn.microsoft.com/en-us/windows/msix/package/create-app-package-with-makeappx-tool)
and [test signing](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide).

The original design proposed a workflow template. The implemented workflow is
`.github/workflows/store-msix.yml`; see current release instructions instead of
the originally proposed three repository variables
`MSIX_IDENTITY_NAME`, `MSIX_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME`, and verify
the pinned SDK exists on the runner. The workflow reuses pinned runtime inputs,
builds, runs the copied-payload smoke and uploads an unsigned candidate. It does
**not** establish install/update/uninstall correctness, WACK success or publication
readiness. Use the existing full CI gate for the selected commit before handoff;
retain source/run identity and evidence beyond ephemeral artifact expiry.

## Migration and publication gates

1. **Reserve product:** owner registers/verifies Partner Center account, reserves
   available name and records assigned identity. Select supported markets and
   distribution settings. No account credentials or private keys in repository.
2. **Preserve direct release:** archive accepted 1.0.0 installer/provenance.
   Keep its Inno channel working; create a separately versioned Store candidate.
3. **Fix shell identity:** introduce minimal package detection in branding,
   retain unpackaged behavior, add focused packaged/unpackaged/failure tests.
   Run appropriate tests, Ruff, Black, mypy and full existing CI.
4. **Prove data behavior:** use synthetic vaults to test legacy/current names,
   explicit custom paths, Unicode, wrong password, tampered files, QR imports,
   backup/restore, concurrent CLI/Inno/MSIX writes, denied writes and full disk.
   Record physical vault/settings/lock paths before/after update and uninstall.
   Test reset separately: package-private state may be removed. Never silently
   copy or move real vaults, overwrite destinations or create an empty fallback.
5. **Choose coexistence:** initially allow both installations with clear channel
   documentation and explicit Open/backup/restore instructions. Prove common
   vault locking first; otherwise block simultaneous use until corrected. Avoid
   silently uninstalling Inno. Plan a separate supported transition if required.
6. **Build candidate:** supply artwork/identity, verify native dependencies and
   build with MakeAppx validation. Record source SHA, run/attempt, SDK/tool
   versions, manifest, file inventory and MSIX checksum. Update the CI scope
   classifier/tests if new packaging paths need specialized handling
   (`scripts/ci_scope.py`, `tests/test_ci_scope.py`, `tests/test_windows_release.py`).
7. **Clean-host acceptance:** matching-subject test signing on disposable Windows
   11 x64 without Python/Qt/dev tools; install/Start/taskbar, all five languages,
   offline use, native dialogs, clipboard/QR, idle lock. Test version N to N+1
   with app open and closed, failed/cancelled update, uninstall/reinstall and
   recovery from external encrypted backup. Keep old data intact on failures.
   Store deployment can close processes; it does not follow Inno's no-termination
   guard. Verify worker completion/cancellation and durable vault state.
8. **Certification checks:** install Windows App Certification Kit, run its
   packaged desktop checks and retain reports; distinguish warnings, exceptions
   and failures. Re-run the exact Store-signed flight on a clean Windows host.
   Local Windows tests do not establish Linux/macOS behavior or a security audit.
9. **Listing:** prepare reviewed description, screenshots with synthetic accounts,
   support contact/site, reachable privacy-policy URL, age rating, pricing,
   markets, accessibility/language claims and third-party notices. Explain
   full-trust need and give reviewers offline synthetic test instructions.
   Disclose local storage and lack of password recovery; do not claim zero
   network access solely from the absence of capabilities.
10. **Submit and roll out:** upload MSIX in Partner Center, resolve validation and
    restricted-capability questions, start with a controlled flight/private
    audience, then select publication timing. Preserve a forward-fix release
    process: lower-version rollback is not the normal MSIX update mechanism.
    Update `docs/windows-user-guide.md`, `docs/windows-installer.md`,
    `docs/release-v1.0.md`/new release checklist and `CHANGELOG.md` when Store
    behavior becomes available. No current user-visible behavior changed here.

If the EXE fallback is chosen, the existing **unsigned** 1.0.0 asset cannot be
submitted unchanged. Inventory/sign all PE files and installer using a trusted
certificate, regenerate truthful signing/provenance checks (currently assert
`signed=False` in `scripts/windows_release.py`), and rerun acceptance. Test Inno
`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-`, including running-app/failure
exit codes. Host an immutable versioned HTTPS installer URL and configure the
Store's silent parameters and install-result handling. Maintain your update
mechanism/channel: Store listing does not turn Inno into MSIX auto-updates.
See [EXE/MSI requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msi/app-package-requirements).

## Assessment limits

Reviewed tracked runtime, packaging/build scripts, CI, native-transfer boundaries,
release/security/user documentation and relevant test coverage by source
inspection. No real vaults or user secrets were read. Repository evidence is
distinguished from proposed behavior; no formal security or legal audit was
performed. Generated templates require actual identity, artwork, shell fix,
SDK packaging validation and lifecycle/certification acceptance. No Partner
Center session, MSIX installation, Store submission or certificate purchase was
performed in this assessment.

Local verification of this change: PowerShell parser accepted `build.ps1`; XML
parser accepted the manifest template; `git diff --check` passed. The focused
README-link, CI-scope and Windows-release suites passed **44 tests** using the
existing virtual environment and a unique repository-local temporary directory.
An initial run hit access errors in the default pytest temporary directory;
the rerun avoided that environmental issue. No Python runtime source changed.
Windows SDK/MakeAppx was unavailable locally, so the build script was not executed
end to end; manifest schema validation, workflow/actionlint validation, artwork
validation, installed lifecycle and WACK remain required. These checks do not
establish Store acceptance.
