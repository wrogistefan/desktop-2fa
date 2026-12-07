# MSIX review dispositions — PR #166

These are proposed dispositions for owner review before merging, as required
by `AGENTS.md`. Kilo raised findings; green CI does not replace the owner's
explicit acceptance of these dispositions.

## Kilo

| Finding | Disposition |
| --- | --- |
| Synthetic identity marker variants can bypass blacklist | Fixed with an exact comparison against the reviewed Partner Center configuration for Store builds; synthetic builds remain explicitly marked. Do not rely on an ever-growing blacklist. |
| PFN optional for Store identity | Fixed: required for Store validation and checked against Windows-derived PFN. |
| Top-level KeyError hides programming defects | Removed KeyError handling. Expected validation failures get a specific message; unexpected programming defects retain a traceback. |
| Microsoft certificate organization regex too strict | Retained the exact organization boundary: it matches the verified pinned Microsoft tool certificate and fails closed on a changed publisher. A loose substring could accept an unrelated organization suffix. Changing the SDK/certificate requires an explicit pin review. |
| Silent optional AUMID failure | Retained existing behavior: a shell-branding failure must not block offline vault access. Detection errors leave Windows identity intact, with regression tests. No new logging channel or raw Windows diagnostics is introduced for a cosmetic fallback. |
| NuGet download availability/cache | Added checksum-keyed Actions cache for the archive. Every restored archive and extracted x64 tool dependency is still verified. |
| MaxVersionTested equals minimum | Retained conservatively pending installed acceptance. Release checklist explicitly requires recording tested Windows build and updating the declaration; no invented acceptance of a newer build. This remains a release gate. |
| Generic PowerShell error | Added phase output and specific validation failures before the final packaging error. |
| LOGO_HASH maintenance | Added code and artwork documentation requiring an approved hash update after source artwork changes. |
| PACKAGE_ID zero version | Documented that PFN excludes version and architecture. |

## Sourcery

| Finding | Disposition |
| --- | --- |
| PFN optional | Fixed as above. |
| Historical lifecycle helper rejects 1.1.0 | Intentionally retained: `bundle_lifecycle_tests` and `test_windows_installer_lifecycle.ps1` are explicitly historical 0.11.0 fixture evidence. Current ordinary installer CI uses `smoke_windows_installer_ci.ps1`; new MSIX tests require their own gates. Reusing historical test revisions would mislabel evidence. |
| Shared payload manifest can change after staging | Fixed: candidate serializes the exact in-memory manifest used for staging, instead of copying a later shared file. Copies still verify each hash; source identity is rechecked before publication. |
| Partial SDK extraction / overlapping bootstraps | Fixed: exclusive bootstrap lock, private extraction and atomic publication only after signature checks. An interrupted extraction never becomes the destination. Existing tampered tooling fails closed. |
| Staging test only checks filename | Added digest assertion; added copy-corruption regression coverage. |
| XML / XXE warning | The parser only reads the reviewed local template, never user XML. Added explicit rejection of DTD/entity declarations before parsing. No external XML resources or new XML dependency are needed. |
| Subprocess command-injection audit | Audited and locally suppressed only `python.lang.security.audit.dangerous-subprocess-use-audit` at the SDK invocation. The verifier now returns an absolute existing EXE path, eliminating PATH/current-directory lookup. The archive and every extracted x64 tool dependency are hash-verified; switches are fixed, paths stay separate argv entries and `shell=False` is explicit. Added EXE/DLL tampering and shell-metacharacter path regression coverage. No blanket scanner exclusion or shell quoting is used. This boundary assumes the build host and reviewed source are trusted; concurrent local attackers able to rewrite verified tools are outside this packaging guarantee. |

References: [PR #166](https://github.com/wrogistefan/desktop-2fa/pull/166),
[release gates](msix-release.md), [roadmap #160](https://github.com/wrogistefan/desktop-2fa/issues/160).

Security rationale: Python documents argument sequences and shell=False for direct process execution; shlex is intended for POSIX shell syntax and must not be added to Windows argument paths. See [subprocess security considerations](https://docs.python.org/3/library/subprocess.html#security-considerations). The scoped audit marker does not itself prove security; regression tests and SDK verification cover the stated boundary.

## Installed-acceptance follow-up review

| Finding | Disposition |
| --- | --- |
| Test helper can sign/execute an untrusted synthetic package elevated | Require an independently trusted SHA256 and verify the source and copied package before signing. Generated launcher pins the digest inside the verified handoff. Remove elevated GUI launch: owner launches normally from Start; verify its process token is unelevated. CI explicitly skips GUI and does not claim that coverage. |
| Fresh payload inspection blesses changed native files | Consume the successful build record without regenerating it from mutable files; compare exact file set and hashes against that record. Staging checks each copy and source identity is rechecked before candidate publication. Local attackers controlling both records and payload are outside the trusted build-host boundary. |
| Test-mode API accepts Store identity | Require exact fixed synthetic identity, and verify provenance plus external/internal MSIX manifest identities during handoff. |
| Interrupted helper leaves package/certificate state | Record the exact certificate thumbprint before trust/install and provide explicit, idempotent recovery for that record, fixed synthetic publisher and certificate subject. Abrupt termination still requires owner recovery; no claim that finally runs after power loss. |
| Certificate cleanup errors suppressed | Treat cleanup failures as errors, attempt both stores and verify absence. Cleanup runs even when closing the GUI fails. |
| Workflow misses build/legal inputs | Include LICENSE, NOTICE and scripts/build_gui_windows.ps1 in MSIX workflow paths. |
| Missing SDK file raises OSError rather than ValueError | Retain OSError: the CLI already handles it as an expected operational error. Missing files are I/O failures; content/integrity errors remain ValueError. Do not obscure that distinction for hypothetical callers. |
