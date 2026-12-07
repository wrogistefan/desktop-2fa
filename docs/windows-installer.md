# Windows installer — #125

For installation and everyday use, start with the
[v1.0 Windows user guide](windows-user-guide.md). This document contains the
packaging policy, build procedure and verification evidence for maintainers.

The maintainer approved Inno Setup for direct Windows distribution. MSIX and
Microsoft Store publication now have a separate
[candidate build and acceptance process](msix-release.md), using the same
verified PyInstaller payload rather than conversion of the EXE installer.

## Installation policy

- Windows 11 x64, current user, no administrator requirement.
- Fixed application directory: `%LOCALAPPDATA%\Programs\Desktop-2FA`.
- Start menu shortcut; desktop shortcut is optional and unchecked by default.
- Offline installer; no downloads, updater, file associations or automatic launch.
- Version-specific payload directories prevent mixing DLLs from different releases.
  Previously installed versions remain until uninstall; this costs disk space.
- Downgrades are rejected; reinstalling the same version is allowed for repair.
- Installation/uninstall and GUI startup use per-user native Windows markers.
  Each side registers before checking the other; the installer holds its marker
  through exit and the GUI holds its marker through the application lifetime.
  WMI is not used. No process is terminated; native inspection failures stop the
  operation. Multiple GUI instances remain permitted. Pre-release r3 binaries
  predate this protocol and must be closed manually before replacing them.
- Vaults and preferences are not installer inputs and are not migrated or removed.
  Uninstall removes only files recorded by the installer, without wildcard cleanup.
- Initial test artifacts are unsigned. Public signing and SmartScreen observations
  require separate assessment; no warning-free installation is promised.
- Standard Inno wizard with the approved icon and designer PNG on welcome,
  completed and header panels; the maintainer approved the wizard appearance
  with this logo on 2026-12-05. Build-time artwork
  preserves aspect ratio and original colors on black padding, without cropping.

The GUI's vault format, encryption, preferences implementation and CLI remain
unchanged. No migration is introduced. MSIX needs its own data-retention and
coexistence assessment before Store publication.

## Build

First produce and verify the GUI artifact using `scripts/build_gui_windows.ps1`.
Then run from the repository root with the existing virtual environment:

```powershell
& scripts/build_windows_installer.ps1 -Compiler 'path\to\ISCC.exe'
```

Use Inno Setup 7.1.1. If PowerShell blocks local scripts, a process-only invocation
is `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/build_windows_installer.ps1 -Compiler 'path\to\ISCC.exe'`;
this does not change the saved system execution policy.

Preparation checks the clean-build flag and each payload hash against
`dist/windows/Desktop2FA-manifest.json`. Only explicitly listed files enter the
installer; additional files beside the EXE are excluded. This trusts the local
manifest and build host; hashes alone do not authenticate an external download.
The supported PowerShell build entry point holds an exclusive file handle over
preparation, compilation and evidence publication. Concurrent builds fail before
touching shared staging. It invalidates selected installer/evidence outputs before
checking the compiler or preparing inputs, without removing archived approved
previews or the other TEST ONLY revision. Direct staging helpers are internal,
not an alternative concurrent build entry point. The manifest must attest the
new startup-guard protocol; unguarded older EXEs cannot be packaged with this
installer. Test bundles publish through temporary ZIPs and atomic replacement.

## Signing cost decision

The approved test phase uses unsigned artifacts and buys no certificate or paid
signing service: additional signing expenditure in #125 is zero. Public signing
remains an explicit #128 decision; any commercial certificate/service would need
a current quote and maintainer budget approval before purchase. No price, renewal
commitment or warning-free reputation is assumed. The future MSIX/Store route
will be assessed separately; test acceptance does not authorize spending.

## Validation scope and remaining release checks

Maintainer-reported clean-host results are recorded below, separately from local
checks. They cover normal install/launch/reinstall/uninstall, retained synthetic
vault and GUI language, running-app guards, installer revision upgrade/downgrade
and a destination-write failure. No real vaults were used.

Release-wide checks in #128 still include explicit OS build/architecture details,
Unicode account paths, confirmation on the exact final artifact and any final
signing decision. The maintainer confirmed Narrator, scaling and translation
evaluation on 2026-12-05; #113/#114/#115/#131 are closed. Test fixtures cover a changed installer revision with unchanged
application code; each future changed application payload needs its own upgrade
regression. Cancellation, full-disk behavior and every possible I/O error are not
claimed. Byte-for-byte preservation was checked for a synthetic marker; synthetic
vault preservation was confirmed by successful unlock rather than hash comparison.

## Local development evidence

- 49 installer/build-policy and fixture-bundling tests passed using synthetic fixtures.
- Targeted Ruff and Black checks passed; `mypy src` passed for 70 source files.
- Wizard compilation including process and downgrade guards succeeded using
  Inno Setup 7.1.1. Maintainer-reported runtime results are recorded below.
- Compiler bootstrap: official `jrsoftware/issrc` release `is-7_1_1`, x64 installer
  SHA256 `8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0`;
  Windows Authenticode validation returned `Valid`, publisher `Pyrsys B.V.`.
- The payload is the previously accepted r3 build at source `585c525`. No installer
  lifecycle operation was run in the development account; the maintainer performed
  the clean-host checks separately using synthetic vaults.
- The build writes installer/compiler/manifest hashes to the adjacent `.exe.json`.
- The maintainer approved the logo-bearing wizard preview on 2026-12-05. This is
  visual acceptance, not evidence of install/upgrade/uninstall or data retention.
  Approved preview SHA256:
  `6b2051f17d0d5b3221ab5163786ee297f57a0866844fcf9d756031eb97759525`.
- The maintainer reported all first-batch manual steps successful on a separate
  Windows 11 computer without Python: offline installation from a normal account,
  desktop shortcut left unchecked, launch from Start, creation of a synthetic
  vault outside the application directory, GUI language selection, normal close,
  same-version reinstallation, retained language and successful vault unlock.
  This is maintainer-reported evidence, not an automated runtime result.
  Exact Windows build and explicit x64 confirmation were not supplied.
  Same-version reinstallation does not establish upgrade compatibility.
- The maintainer subsequently reported all second-batch steps successful on the
  same Windows 11 computer without Python: installation and uninstall refused
  while the application was open and left it running; after normal close,
  uninstall succeeded, removed the Start shortcut and preserved the synthetic
  vault; reinstallation retained the selected language and the vault could be
  unlocked. These are manual observations; byte-for-byte vault preservation was
  not independently measured or confirmed with hashes. Installer revision
  upgrade/downgrade results are recorded in the fixture section below.
- The maintainer reported no SmartScreen or unknown-publisher warning during the
  clean-host tests. The installer is unsigned; this observation does not establish
  reputation or guarantee warning-free installation elsewhere.

## Manual handoff for the approved preview

Use a disposable Windows 11 x64 account or VM without Python, with networking
disabled. Do not select any real vault. Windows Sandbox and common VM command-line
tools were not found on the development host; no isolated runtime run is claimed.

1. Verify the installer SHA256 against the approved preview above. Run it from a
   normal, non-elevated account. Check Polish/non-ASCII paths if available.
2. Leave the desktop shortcut unchecked. Install and launch from Start. Confirm
   that the application starts locked and the logo/version are correct.
3. Create a synthetic vault outside the application directory, add a synthetic
   account, select a different GUI language, then close the application normally.
   Record the vault SHA256 locally; no vault, secret or code belongs in reports.
4. Run the same installer again. Confirm the synthetic vault still opens and
   language persists. This verifies reinstallation, not a distinct-version upgrade.
5. With Desktop-2FA open, try the installer and uninstaller. Both should refuse
   to proceed and leave the application running. Close it normally before retrying.
6. Uninstall through Windows Settings. Check removal of Start/desktop shortcuts
   and that the synthetic vault still exists with the same SHA256. Reinstall and
   check that the GUI language persists and the synthetic vault opens.

Report Windows version/architecture, whether Python was absent, steps completed,
and any fixed error message or SmartScreen observation. Do not report user paths
or credentials. Installer revision upgrade/downgrade and failure-path evidence
are recorded below. Public release and signing approval remain separate from
installer acceptance; no publication is authorized by these test results.

## Installer revision lifecycle fixtures

For #125, two explicitly labelled TEST ONLY installers use the accepted 0.11.0
payload unchanged, with installer revisions `0.11.0.1` and `0.11.0.2`. They are
not application releases and do not claim compatibility with a future application
version. The ordinary build still derives its version from the payload manifest;
the project/runtime version remains unchanged.

Build them sequentially (they share staging inputs):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/build_windows_installer.ps1 -Compiler build/tooling/InnoSetup/ISCC.exe -LifecycleTestRevision 1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/build_windows_installer.ps1 -Compiler build/tooling/InnoSetup/ISCC.exe -LifecycleTestRevision 2
.venv/Scripts/python.exe scripts/windows_installer.py bundle-tests
```

The fixtures share the production installer script, guards and file inventory,
but use a separate AppId, `Desktop-2FA TEST ONLY` shortcut/uninstall name and
`%LOCALAPPDATA%\Programs\Desktop-2FA-Installer-Test` directory. Revision 1 installs
an extra synthetic text marker, absent from revision 2, to detect cross-version
file mixing. Neither fixture changes the accepted product installation. If
manually launched, their unchanged EXE would still use the ordinary GUI preference
identity; the automated script never launches the application or reads settings.

`scripts/test_windows_installer_lifecycle.ps1` requires a fresh test directory,
verifies both package hashes, and tests:

- Fresh revision 1 installation, registry version, Start target and all payload hashes.
- Revision 2 destination occupied by a synthetic file: installation must fail,
  preserving that file and revision 1 registration, shortcut and all payload hashes.
- Successful upgrade to revision 2, with separate old/new payload directories.
- Downgrade rejection and same-revision repair, preserving revision 2.
- Uninstall removes both executable versions and the test registration/shortcut,
  while an unknown synthetic file survives byte-for-byte, even inside the app directory.

The script uses silent mode, with no administrator rights, network or Python.
It only deletes the exact synthetic collision file it created, without recursive
cleanup; the preservation marker is deliberately retained. An unexpected failure
stops the script and leaves evidence for inspection. Use a disposable account,
close Desktop-2FA first, and do not substitute a real vault for either marker.
Cancellation, full-disk behavior, arbitrary future payload upgrades and all
possible I/O failures are not established by this procedure.

Transfer `dist/windows/Desktop2FA-installer-lifecycle-tests.zip` to the clean test
computer, extract it, close Desktop-2FA and run `Start-Tests.cmd` normally. Do not
run it from inside the ZIP or elevate it. The launcher bypasses execution policy
  only for that PowerShell process. The original bundle produced six `PASS` lines;
  the reviewed runner now adds a seventh native-marker refusal check. Expect a final `DONE` line and
exit code 0; report the first failing step otherwise. Bundling verifies both installer
hashes and their common payload-manifest/installer-script provenance first.

The maintainer reported all six fixture steps successful, with exit code 0,
on the same separate Windows 11 computer without Python. This includes failed
destination-write rollback preserving revision 1 files/registration/shortcut,
upgrade to revision 2, downgrade rejection, repair, and uninstall preserving the
unknown synthetic file byte-for-byte. These are reported results of the delivered
runner, not locally observed runtime execution. Exact OS build, explicit x64 and
the package-level hashes were not separately returned by the maintainer.

Both TEST ONLY revisions compiled with Inno Setup 7.1.1. The delivered lifecycle
ZIP SHA256 is `b877f78aa905b00d53dc1f7b397e1137c51d643beee45bdb77b2c908f6b9b562`.
The runner passed PowerShell syntax validation; targeted Ruff, Black and
`git diff --check` passed. No installer lifecycle operations were run locally.
The accepted ordinary installer is retained unchanged as
`Desktop2FA-0.11.0-win11-x64-approved-preview.exe`.

After introducing the isolated fixture mode and suppressible silent-mode guard
messages, the ordinary installer was compiled again from the same final installer
script as both fixtures (script SHA256
`d3dd15432f056fa93fe89e0429f407fed8314bad4900533ff6ed4e31b65b4192`).
Its SHA256 is `60a3cfdd775090ee1ac2b1f32e6e9927af6cb1473358fe021f0f4d5c90b18d96`.
The maintainer subsequently confirmed the rebuilt ordinary artifact passed the
requested clean-host reinstallation, application launch and synthetic vault
unlock on the separate Windows 11 computer without Python. This final confirmation
is distinct from the earlier preview and TEST ONLY fixture results.

## Review follow-up

2026-12-05: after receiving the reviewed lifecycle ZIP identified below, the
maintainer reported that the tests passed on the separate Windows test host.
The maintainer subsequently explicitly confirmed both interactive GUI
checkpoints: About showed 0.11.0 then 0.11.1, the language was retained and
the same synthetic vault unlocked successfully after the upgrade.

Sourcery's review identified build serialization/stale outputs, the WMI startup
race and availability limits, an existing desktop shortcut retaining an old
target, non-atomic ZIP replacement, launcher-test coverage and missing signing
cost detail. The reviewed implementation addresses these together: native
register-before-check markers replace WMI, existing desktop shortcuts are refreshed
even with the optional task unchecked, builds hold an exclusive lock and invalidate
outputs early, and ZIP publication is atomic. The test runner now creates the
desktop shortcut in revision 1 and leaves the task unchecked on later installs,
checking that both shortcuts advance and are removed by uninstall.

These changes require a newly built guarded EXE and installer; earlier runtime
results remain evidence only for their recorded hashes. New clean-host acceptance
was subsequently reported successful above. Local native interoperability tests compile a non-installing Inno
probe from the actual guard code and exercise synthetic Unicode identities against
the Python marker API; they do not install anything or open preferences/vaults.

Local review checks: 379 GUI tests passed, 2 skipped; the focused build/bundling
suite passed 55 tests. Mypy passed for both native Windows and the Linux target
(71 source files each). Native guard/entry-point checks are also run separately.

### Distinct application-version fixture

The review additionally requested a real application-version upgrade rather than
only an installer revision change. An isolated detached checkout under
`build/installer-upgrade-target` supplies a synthetic 0.11.1 application: only the
project and runtime version declarations differ from its recorded parent commit.
It is not pushed, tagged, published or used to change the main project's 0.11.0
version. Both payloads use the guarded EXE build and full manifest verification.

Build TEST ONLY revision 1 from the main 0.11.0 payload and revision 2 from that
isolated 0.11.1 payload, using the same installer script bytes. Bundle with:

```powershell
.venv/Scripts/python.exe scripts/windows_installer.py bundle-tests build/installer-upgrade-target
```

The bundle carries separate payload inventories and PE/application versions for
each package. The runner verifies every installed file against the selected
version's inventory, refreshes both shortcuts, tests rollback/downgrade/repair and
both native installer/uninstaller refusal paths (eight automated PASS lines).
`Start-Upgrade-Check.cmd` additionally pauses after installing 0.11.0 and after
upgrading to 0.11.1 so the maintainer can verify About, the same synthetic vault
and retained GUI language. Close the GUI before continuing each pause. These
manual checks and the new artifact hashes still need clean-host confirmation.
`Start-Tests.cmd` runs only the automated checks, without launching or reading a
vault. A leftover directory from an earlier successful run is reusable only when
it contains exactly the known synthetic preservation marker with matching bytes;
unexpected files cause refusal, without recursive cleanup.

Both guarded payloads built and passed source/PE/resource/dependency inspection:
173 files each. Both isolated payload smoke probes passed (five languages,
PNG/JPEG, synthetic vault roundtrip, wrong-password file preservation, locked
startup/manual lock). The 0.11.0 source is `99b631d`; synthetic 0.11.1 source is
local detached commit `6e6acbc`, whose diff from its parent contains only
`pyproject.toml` and `src/desktop_2fa/__init__.py` version declarations.

Delivered reviewed artifacts (maintainer clean-host confirmation recorded above):

- Application-upgrade ZIP SHA256:
  `adda4cdfb1cbb07a29e541ee1cd4c2f4323e95050cf3733b3992b47d56d7f6a8`.
- Ordinary guarded 0.11.0 installer SHA256:
  `fde2a43cba59a4cbc187063e21510b76c1c492b9cad7380a306d9754eedad870`.
- TEST ONLY 0.11.1.2 installer SHA256:
  `6cb2706b168c5a0ea3c608f701185e19b510a594f2cea668673e0efc01da16ee`.
- Both installers use identical installer-script SHA256:
  `e0de79f4a9d9ff265f7b4fe2756f0e27a1fd02a66a299bd2ec4f4072588527dd`.

CI for `99b631d` passed all jobs except one Windows 3.12 build-wrapper test,
which exceeded a 20-second subprocess deadline. The wrapper tests now allow
60 seconds for cold PowerShell startup and discard unused stdout/stderr streams;
their file assertions are unchanged. Both affected tests passed
locally after the adjustment. Full CI subsequently passed for `b4bcc2f` in
run 47558948009; evidence-only follow-up `05f2adf` also passed its main CI.

### Native API review notes

- Protocol 1 hashes the exact UTF-8 bytes of the Windows Local AppData path,
  without case/path normalization, on both sides. A breaking name/encoding or
  handshake change needs a new protocol number and a plan for mixed-version
  coordination; changing only the manifest number is insufficient.
- Mutexes are presence markers, created without ownership. No wait/abandonment
  protocol is used. Windows removes a marker after its last handle closes,
  including process exit. Default current-user object permissions are assumed;
  errors such as access denied stop the operation rather than imply absence.
- Per-method platform checks and the native-error display's platform check are
  retained for cross-platform ctypes type analysis. Constructor checks alone
  did not make Linux mypy accept Windows-only ctypes symbols.
- `c_void_p` is declared as the return/argument type; the resulting Python
  integer handle is not narrowed to `c_int`. Python integers do not truncate
  pointer values. The supported frozen target remains x64, with native probes.
- The startup exception catch is limited to entering the guard. GUI errors
  after entry propagate normally; a regression test covers unrelated I/O errors.
- `SHGetFolderPathW` is a legacy compatibility wrapper for known folders. Its
  contract documents an empty output for `S_FALSE`; a valid non-empty identity
  requires `S_OK`, so the strict check is intentional. See
  [Microsoft's return/output contract](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/nf-shlobj_core-shgetfolderpathw)
  and [ctypes fundamental type conversion](https://docs.python.org/3/library/ctypes.html#fundamental-data-types).
- The QA bundler's explicit 0.11.0/0.11.1 versions constrain test fixtures, not
  ordinary release builds. Review the runner and fixture descriptors together
  when changing QA versions. Launcher tests verify runner invocation, exit-code
  propagation and the interactive switch. `Path.replace` already uses atomic
  replacement; automatic retries would hide a publication failure. Compiler
  locking and early output invalidation remain intentional despite the newer
  review's suggestions to shorten/reorder them, which would undo earlier fixes.

### Kilo review dispositions

The following covers the open Kilo threads on PR #150 as reviewed on
2026-12-05, including repeated comments. No thread is treated as approved merely
because CI passed. The maintainer explicitly approved these dispositions in the
2026-12-05 chat and authorized merge after green CI. New findings require review
and approval under AGENTS.md.

| Thread suffix(es) (`discussion_r...`) | Disposition and evidence |
| --- | --- |
| 4812852886, 4812852906 | Retain platform guards: Linux mypy requires Windows ctypes code to be narrowed inside each method; the native message function also remains safe to call on other platforms. |
| 4812852891 | No pointer truncation: declared native argument/return types are pointer-sized, and Python integers have arbitrary precision; frozen support is Windows x64. |
| 4812852894, 4812852919 | Named SYNCHRONIZE constants are optional readability work; the current value is correct on both sides. No behavior change proposed. |
| 4812852901 | Keep the supported legacy folder wrapper for this slice. Migrating to the newer known-folder API would require a separate identity/compatibility review; deprecation alone does not mean failure on Windows 11. |
| 4812852903 | Reject the proposed HRESULT relaxation: Microsoft documents an empty path for S_FALSE. Only S_OK with a non-empty profile identity is accepted. |
| 4812852909, 4812926112, 4813011759 | Retain ExitStack: it restricts the OSError handler to guard entry while keeping the marker alive through GUI execution. The suggested try/with form would also mask GUI I/O errors; the existing regression checks they propagate. |
| 4812852913, 4812852944 | Protocol hashing and breaking-change versioning are documented above. Synthetic Unicode native interoperability was exercised locally; protocol changes require mixed-version planning. |
| 4812852916, 4812852921 | Presence markers have no owner/wait protocol; last-handle closure removes them. Default current-user permissions are assumed and access failures stop installation. These contracts are documented above. |
| 4812852923 | Keep numeric version validation: three bounded product components and the optional fourth test revision fit Inno version comparison; unsupported version formats are rejected. |
| 4812852924 | Missing protocol metadata already fails closed because None != 1. Adding a default value would not change the result. |
| 4812852926 | Hardcoded fixture versions apply only to the QA bundler, not production builds. Update the runner and fixture descriptors together as documented above. |
| 4812852930 | Retain the launcher generation: existing assertions check the interactive switch, runner command and exit-code propagation. No observed failure requires a template rewrite. |
| 4812852932 | Path.replace already uses os.replace; the temporary file is cleaned up and the previous bundle survives failure. Do not mask publication failures with retries. |
| 4812852934, 4812852937, 4812852941 | Keep compilation under the build lock and invalidate outputs early. These prevent mixed payloads and stale delivery artifacts; the second cleanup is harmless defensive handling. |
| 4812852948, 4812852951 | Native compiler probe is local and synthetic; it checks real Inno/Python UTF-8 hashing, not actual profile lookup. The maintainer's real installed-app/installer tests supplement it. CI compiler provisioning remains #126. |
| 4812852955, 4812852956 | Unit fixtures intentionally isolate bundling. Real EXEs for 0.11.0 and 0.11.1 were separately rebuilt, and the maintainer explicitly confirmed clean-host About/language/same-vault upgrade checks. Full artifact-build CI remains #126. |
| 4812926116, 4813011754 | Addressed: the installer build wrapper now reports a clear missing-venv error before invoking Python, after existing compiler validation and stale-output invalidation. |

This review follow-up changes a build-time diagnostic and documentation only;
it does not alter the accepted application payload or compiled installer bytes.

## CI candidates (#126)

The existing CI workflow builds unsigned Windows candidates on GUI/full changes,
main pushes, tags and manual dispatch. Docs-only changes do not rebuild them.
The job runs after the selected quality, GUI and Python/package/CLI checks have
passed. The final `CI gate` requires a successful Windows build for these scopes;
failure, cancellation or unexpected skipping blocks it and therefore tag-based
PyPI publishing. Manual dispatch cannot publish, even when run against a tag.
No workflow here creates a GitHub Release or publishes a Windows binary.

Build inputs are Windows Server 2025 x64 on GitHub's `windows-2025` hosted image,
Python 3.13.11, the exact versions in `scripts/gui-windows-requirements.txt`, and
Inno Setup 7.1.1. The compiler bootstrap verifies the previously approved SHA256
and a valid Pyrsys B.V. Authenticode signature before running the official
installer. The build account is disposable; the CI bootstrap and installed-smoke
scripts refuse ordinary local execution. Build downloads need network access;
this does not add networking to the application.
Native dependencies require wheels. Only the pinned pure-Python pyperclip and
zxcvbn-python inputs may build from source, using the pinned setuptools already
installed in the build environment without a separate unpinned build isolation.

Each successful run retains `windows-candidate-<checkout SHA>-attempt-<number>`
for 14 days. Inside
the GitHub artifact, `Desktop2FA-<version>-win11-x64-candidate.zip` contains:

- The complete `Desktop2FA/` executable directory, with its verified inventory.
- The ordinary installer and adjacent compiler/installer/manifest hash evidence.
- The EXE manifest, isolated copied-payload smoke and actual installed-smoke reports.
- `provenance.json`, including actual checkout SHA, PR head SHA when applicable,
  run ID/attempt, runner image, dependency versions and hashes of included files.

An adjacent `.zip.sha256` checks the candidate ZIP. Download the artifact from
the successful Actions run, unpack the outer GitHub archive, and verify with
`Get-FileHash -Algorithm SHA256 <candidate.zip>` before transferring it. For PRs,
the actual checkout is GitHub's test merge commit, recorded separately from the
PR head. Hashes identify bytes; they do not prove that the builder is trusted or
replace a signature. Hosted image and package indexes can change, so this is not
a claim of bit-for-bit reproducible builds or a cryptographically attested build.

Validation layers:

1. The existing EXE verifier checks source bytecode, PE metadata/icon, catalogs,
   licenses, dependency pins, native inventory and the installer guard protocol.
2. The copied payload runs without checkout imports or installed site-packages,
   using temporary synthetic vaults/preferences/images.
3. A native Inno/Python marker test runs with the actual pinned compiler.
4. On the fresh runner account, the ordinary installer is executed; every
   installed inventory hash, PE version, registration and Start target is
   checked. The real EXE must create a window. Running-app install/uninstall
   guards, same-version repair and uninstall preservation of an unknown synthetic
   marker are exercised. No real vault is read, and only the process started by
   this smoke is closed or terminated.
5. Candidate assembly rejects mismatched source, payload or installer evidence
   and unsuccessful/missing smoke reports. Only declared verified files are
   included. ZIP/checksum pairs are staged together and published as an immutable
   directory per run/attempt; a failed ZIP or checksum write preserves earlier
   pairs. Upload selects only the current committed pair and runs only
   after every preceding step succeeds.

The runner is Windows Server with Python/build tools installed. These checks do
not establish clean Windows 11/Python-free operation, accessibility, translation
quality, offline OS behavior or application-version upgrade compatibility. Keep
the maintainer's exact-artifact Windows 11 checks and final #128 acceptance.
Same-version repair here supplements the separately recorded 0.11.0 → 0.11.1
maintainer upgrade test; it is not a replacement for it.

Local #126 checks: 97 focused gate/candidate/build/installer tests passed, with
Ruff, Black, mypy source (71 files), workflow lint and PowerShell syntax checks.
Black checks include project files and exclude the unrelated untracked
`native/tools/check_replay.py`, which was left unchanged.

Hosted evidence (2026-12-05):

- [Run 47567573828](https://github.com/wrogistefan/desktop-2fa/actions/runs/47567573828)
  failed on the initial all-wheels-only dependency policy. Subsequent build,
  upload and publishing steps were skipped and the CI gate failed, demonstrating
  that packaging failure cannot produce a retained candidate or pass the gate.
- [Run 47568884489](https://github.com/wrogistefan/desktop-2fa/actions/runs/47568884489)
  passed the full existing CI graph and the new Windows job, including compiler
  bootstrap, both builds, copied-payload smoke, native Inno/Python guard test,
  actual install/EXE-window/running-app guards/repair/uninstall and artifact upload.
  Branch head: `b0327b370e51c20eaa86ae0d3dd690f8d3e6044d`; actual merge checkout:
  `9ea64ad75f62e92ec4fc3035b4d1e57b70c9eb8f`.
- Downloaded artifact `15953423531` was checked independently after upload:
  ZIP/sidecar, exact required members, every provenance/inventory hash, source
  identity, installer hash and installed-smoke results agree. The payload has
  231 files and records cryptography 51.0.1. Compared with the earlier local
  176-file build, this runner collected additional Windows API-set/UCRT DLLs and
  pip REQUESTED metadata. This host-dependent inventory is recorded, not silently
  pruned or presented as the previously accepted clean-Windows binary.
- Candidate ZIP SHA256:
  `278689d495ea81f80edf4a3a784491c4bbcba1bb02e7d04f955cdeca977d08ad`.
- Contained installer SHA256:
  `5efea559359cc784e44a5cbd76e7eaa00c49bf5961ba524e2ec4108b8cd86cdb`.

These are automated hosted-runner results; no new maintainer Windows 11 result
is inferred for this candidate. This evidence does not authorize merge/publication.

Review follow-up for #126: the download now has a 30-second connection timeout
and a 120-second stalled-read timeout in PowerShell >=7.4 (Kilo); the job's
30-minute total bound remains in effect.
Candidate CLI input/I/O failures report a concise error; direct helper calls keep
their standard Python exception types for callers and regression tests (Kilo).
The immutable per-attempt pair, unique artifact name and exact required-member
assertion address Sourcery's three candidate-publication/test findings. Maintainer
approval of the Kilo dispositions remains required before merge.
