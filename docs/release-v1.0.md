# Desktop-2FA 1.0.0 release acceptance — #128 / #158

Status: final publication authorized on 2026-12-06, after candidate acceptance
and merge of [PR #157](https://github.com/wrogistefan/desktop-2fa/pull/157) as
`b3b3dd4`. The maintainer authorized tag/release/PyPI publication and explicitly
approved publishing the tested **unsigned** installer. No signing expenditure
is authorized. Actual publication and public-asset verification remain to be
recorded in [#158](https://github.com/wrogistefan/desktop-2fa/issues/158) before
closing #128 and the milestone.

This is the current release checklist. The [0.11.0 checklist](release_checklist.md)
and earlier captures are historical evidence, not v1.0 acceptance.

## Scope and compatibility

Windows 11 x64 desktop application, installed per user without Python. Includes
create/open/unlock, account search and live codes, explicit Copy, manual/QR
account creation, label editing/deletion, encrypted backup/restore, five GUI
languages, Settings/About, approved branding and offline installer upgrades.
See the [Windows user guide](windows-user-guide.md).

The major version introduces the Windows desktop product. It does not change
the encrypted vault format, Argon2id/AES-256-GCM parameters, TOTP settings or
historical fixture compatibility. CLI/Textual commands and explicit paths remain
available; `.d2fa` is a filename convention, not a format migration. Existing
CLI legacy/current default-name ambiguity still requires an explicit path.
No migration or password reset is introduced. Preserve an encrypted backup and
the password before upgrading; an older installer is not a recovery mechanism.

The Windows payload excludes Watch/transfer, Textual, CLI and Qt network modules.
Experimental transfer sources in the repository are outside v1.0 desktop support
and do not imply a supported Watch feature in the ordinary Python wheel. Windows
10, ARM64, MSIX/Store and synchronization remain outside this milestone.

## Evidence and candidate identity

Results are recorded against actual sources and hashes, not inferred from a green
older PR. The live acceptance record is [#128](https://github.com/wrogistefan/desktop-2fa/issues/128)
and its release PR. Keep the candidate ZIP, checksum, installer evidence,
payload manifest, smoke reports and provenance together.

| Item | Required evidence / current state |
| --- | --- |
| Application/package version | `pyproject.toml`, `__version__`, CLI, wheel metadata, About and EXE/installer resources agree on 1.0.0 |
| Source | Release PR HEAD plus actual CI checkout SHA and source fingerprint in the candidate provenance |
| Candidate | Exact CI run/attempt, ZIP SHA256 and contained installer SHA256; record in the release PR before handoff |
| Local validation | 85 focused version/About/build/release/link tests passed; Ruff, Black (176 tracked Python files) and mypy src (71 files) passed. Full pytest: 2067 passed, 10 skipped, one zxcvbn deprecation warning; 77 publication-gate/scope tests and README link regression also passed |
| Hosted validation | Full CI gate, cross-platform tests, GUI 3.11/3.13, wheel/sdist checks, isolated wheel/CLI boundaries and Windows candidate lifecycle |
| Security alerts | 2026-12-05 GitHub API check: 0 open Dependabot alerts and 0 open CodeQL alerts. Recheck before publication; do not dismiss findings to make a release green |
| Manual acceptance | Maintainer confirmed all handed-off candidate checks, including installer, passed on clean Windows without Python on 2026-12-06; exact identity below |
| Public signing | Maintainer approved the tested unsigned installer for public release on 2026-12-06; publish unchanged bytes with checksums |
| Merge/tag/publication | Separate maintainer authorization; Kilo dispositions require explicit approval if Kilo raises findings |

CI's Windows Server runner has Python. Its real install/launch/repair/uninstall
checks do not establish clean-Windows-11 acceptance. SHA256 records integrity
against the recorded bytes; it does not authenticate an untrusted download or
constitute a security audit. Retained CI candidates expire after 14 days: archive
the accepted files and evidence before expiry.

## Accepted Windows artifact

The maintainer confirmed the supplied acceptance campaign passed on 2026-12-06.
The public Windows assets will preserve these exact tested bytes:

- CI run 47580679478, attempt 1; PR source head `486aeb17363d1614a0ec0f401fcc70a229b88b0a`,
  actual merge checkout `e113f13d2a21cf9d2a40f2ee746d7db52dcdc780`.
- Candidate ZIP SHA256: `24b2bbf0b6229e9711350d3c24b69a8294b9548674da88342ff84854059ccfb6`.
- Installer SHA256: `d9420fe8fc77f747ea33065a0afae82652e91a67d2db751c20a19715dedcb4eb`.
- The final preparation head `cc9d977` passed CI 47582422665 and native CI
  47582422694; all Sourcery findings were fixed and Kilo reported No Issues Found.
  Changes after the tested artifact affect release automation, validators and
  documentation, not desktop runtime/resources. The tag and PyPI distributions
  will use the reviewed final documentation commit; the Windows provenance will
  continue to identify its original source. Do not relabel or silently rebuild
  the accepted Windows installer as though its bytes came from the final tag.
- No Windows edition/build number beyond the agreed Windows 11 x64 scope was
  supplied in the final report; no warning-free SmartScreen claim is inferred.

## Automated checks

Use the existing virtual environment from the repository root:

```powershell
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp=build/v1-rc-full-tests
.venv/Scripts/python.exe -m ruff check .
$trackedPython = @(git ls-files -- '*.py')
.venv/Scripts/python.exe -m black --check --workers 1 @trackedPython
.venv/Scripts/python.exe -m mypy src
```

The tracked-file Black invocation protects unrelated untracked user files; it
does not exempt tracked code. Do not rerun pytest with an occupied `--basetemp`
unless that directory contains only disposable test data. Full CI also builds
wheel/sdist, runs `twine check`, installs the wheel outside the checkout and
checks minimum Typer/Click combinations. Windows CI validates the frozen source,
resources/native inventory, copied-payload smoke, native installer guards and
the real installed lifecycle before retaining the versioned candidate.

The old TEST ONLY installer-revision runner is deliberately tied to 0.11.0 and
its synthetic 0.11.1 fixture. It is historical #125 evidence, not the 1.0.0
upgrade procedure. Use the ordinary candidate installer for the checks below.

## Final clean-Windows handoff

Use only clearly synthetic accounts and a disposable vault. Do not send a real
password, setup QR, setup key, generated code or vault in a report. Record Windows
edition/build, x64, Python absent, the ZIP/installer checksums and test results.
Prepared [synthetic PNG/JPEG/clipboard inputs](../tests/fixtures/release/windows-v1/README.md)
include distinct account names and expected code settings; use these instead of
real provisioning images. Fixture generation/decoding does not establish that
the installed GUI imported them successfully.

1. **Verify and install offline.** Compare the transferred ZIP with its supplied
   SHA256, extract it, then compare the ordinary installer with the hash in its
   evidence. Disable networking. Install as a normal user with the optional
   desktop shortcut unchecked; start from Start. Record any Windows warning.
2. **Version, language and access.** About must show **1.0.0**, author/license
   and no demonstration label. Check all five language selections and remembered
   preference after restart. Briefly confirm keyboard/focus, Narrator and native
   Windows scaling/monitor behavior. Earlier Narrator/scaling/translation-quality
   acceptance is already recorded under closed #113/#114/#115/#131; this is final
   packaging confirmation, not a request to repeat the linguistic review.
3. **Vault and failure safety.** Create a new synthetic `.d2fa` vault, lock it,
   reject a wrong password, then unlock correctly. Open a separate deliberately
   damaged *copy* and confirm refusal without replacement. Check native Create/Open
   directory suggestions and custom location, including a non-ASCII path. Existing
   destinations must be refused. Confirm manual and five-minute idle lock.
4. **Account workflow.** Add a synthetic account manually and one through each
   agreed QR image source (PNG/JPEG selection and explicitly pasted image). Review
   before saving; cancel another import. Search, inspect changing codes/countdown,
   copy explicitly into a local disposable text field, edit labels and delete a
   selected entry with confirmation. Never include a code in the report.
5. **Recovery.** Export an encrypted backup to a separate file. Restore it to a
   new destination while locked and unlock it with the backup password. Confirm
   wrong-password and occupied-destination refusal, with source/working vaults
   preserved. This does not test forgotten-password recovery: none exists.
6. **Real upgrade from 0.11.0.** If the approved 0.11.0 installer is still present,
   use a synthetic vault and chosen language there first. Close every window,
   install the ordinary 1.0.0 candidate, then check About, language and unlock the
   **same file**. Record its hash before/after upgrade, before any intentional
   edits. Otherwise use a disposable clean host/account for the baseline first;
   do not downgrade a working installation. Keep the baseline installer separate
   from the candidate and identify both hashes.
7. **Repair, guards and uninstall.** While the app is open, installation and
   uninstall must refuse and leave it running. Close it, repair with the same
   1.0.0 installer and check the same vault/preferences. Uninstall must remove
   application shortcuts but retain the vault and backup. Reinstall and unlock
   the retained file. Record results; preserve copies before intentional deletion.

If any check fails, keep #128 open, preserve synthetic evidence and fix the
blocker. A successful script exit alone does not establish a visual, accessibility
or backup-recovery result. A previous warning-free unsigned installation does
not guarantee SmartScreen behavior on another machine.

## Publication gate

README documentation URLs use a full commit SHA. Preserve that documentation
snapshot with the annotated `docs-1.0.0` tag before publication, because a squash
merge does not retain PR commits as ancestors of `main`. Verify that the tag
resolves to the exact snapshot SHA referenced by README; retain this tag alongside
`v1.0.0`. Screenshot URLs use the already merged `b3b3dd4` snapshot. Neither
moving branches nor GitHub's retention of closed PR refs are the durability gate.

### Publish the accepted Windows files

1. Retrieve the accepted CI 47580679478 attempt-1 ZIP from the preserved local
   handoff or its retained Actions artifact. Its identity and installer hash are
   recorded above. Verify the ZIP SHA256 before extracting. Do not select a newer
   rebuild just because it has the same version; do not rename a TEST ONLY build.
2. Extract `Desktop2FA-1.0.0-win11-x64-setup.exe` from that verified ZIP. Verify its
   SHA256 against `d9420fe8fc77f747ea33065a0afae82652e91a67d2db751c20a19715dedcb4eb`
   and retain the original ZIP containing manifest, provenance and smoke reports.
   Generate `SHA256SUMS.txt` for the public installer and evidence ZIP. Checksums
   from the same source detect byte changes but do not authenticate a compromised
   source; the maintainer's independently communicated expected hash is needed
   when download authenticity is uncertain.
3. After the reviewed release commit is merged, create/verify the signed
   `v1.0.0` tag for that commit. Prepare a GitHub Release draft, for example:
   `gh release create v1.0.0 --verify-tag --draft --title "Desktop-2FA 1.0.0" --notes-file <release-notes-file> <installer> <accepted-candidate-zip> <SHA256SUMS.txt>`.
   Explain that Windows assets preserve the accepted source snapshot recorded
   above, while Python distributions use the reviewed final tag. Identify the
   unsigned installer as the ordinary user download and the ZIP as build evidence.
4. After the full tag/manual publication checks below pass, verify the draft's
   asset inventory and hashes, then publish it with
   `gh release edit v1.0.0 --draft=false --latest`. Download the public installer
   and evidence ZIP again and compare their hashes; verify the README's versioned
   download page resolves and lists the installer. Do not close the milestone
   while that public download path is missing or still a private draft.

### Publish the Python distributions

Creating or pushing a `v*` tag runs validation only; it does not publish to PyPI.
After explicit publication authorization, manually run the **CI** workflow for
the approved tag with `publish_to_pypi` enabled (default: disabled). For example,
`gh workflow run ci.yml --ref v1.0.0 -f publish_to_pypi=true` requests publication;
do not run it during candidate preparation. The selected tag must exactly match
the project version. A publication request for a branch is rejected. The manual
run repeats full validation and uploads only the distributions built and checked
in that same successful run; it does not reuse an unrelated run's artifacts.
This process change and the subsequent release/tag/PyPI publication were
explicitly authorized by the maintainer on 2026-12-06. Run publication only
against the reviewed final release tag after its required checks succeed.

- [x] Exact candidate identity and automated evidence recorded in the release PR.
- [x] Final clean-Windows result confirmed by the maintainer; blockers resolved.
- [x] Review complete for #157; final documentation review in #158 remains required; Kilo dispositions explicitly approved if any were raised.
- [ ] Changelog, Windows guide, screenshots, version metadata and immutable README links agree with the candidate.
- [x] Public signing/unsigned policy explicitly decided; final bytes and hashes verified after any signing.
- [x] Separate merge, tag and publication authorization obtained as applicable.
- [ ] Before publication, confirm tag/version agreement and provenance of the exact distributed artifacts; rerun relevant acceptance if artifact bytes or application behavior change.
- [ ] After separately authorized publication, verify GitHub/PyPI assets, hashes and rendered documentation; record actual results.

Do not mark unchecked or unperformed work as passed. Certificate purchases and Store submission remain outside the authorization.
The checklist records the maintainer's release authorization; it does not waive
the required review, checks or exact-artifact verification.
