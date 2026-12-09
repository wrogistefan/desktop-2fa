# MSIX review dispositions — PR #166

Historical PR #166 review record. Proposed dispositions and acceptance notes
below refer to that review checkpoint; current publication and acceptance are
in the [release record](release-1.1.md). Preserve this review history.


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
| MaxVersionTested equals minimum | Updated the template to 10.0.26300.0 after owner-supplied installed/manual and runtime DPI evidence on Windows 11 build 26300.10075. MinVersion remains 10.0.22000.0. This affects subsequent builds; candidate 97ef116 and its evidence remain unchanged. |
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
| XML / XXE warning | Shared parser-level DTD rejection covers executable, template and handoff manifests after encoding detection. See the Kilo XML follow-up below; the earlier byte-pattern check has been replaced. |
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

## Kilo XML and CI follow-up audit

These are proposed dispositions requiring owner acceptance before merge.
A check's SUCCESS status does not establish that inline findings were resolved.

| Finding | Disposition and evidence |
| --- | --- |
| Critical: ET.fromstring without explicit parser; byte-level checks bypassed by UTF-16 | Fixed all three Python manifest readers with shared manifest_xml.parse_manifest: an explicit XMLParser target rejects the doctype callback after encoding detection, before the DTD subset. Limit manifests to 1 MiB. UTF-8/UTF-16/LE/BE internal/external DTD regressions reject input; valid UTF-16 remains supported. XMLParser(resolve_entities=False) is not a supported stdlib ElementTree argument; no unsupported keyword or new dependency is introduced. |
| Exact execution-level attribute comparison rejects optional extensions | Retained strict reviewed policy: asInvoker and uiAccess=false, without unreviewed attributes. The generated manifest has exactly those attributes; no supported optional attribute is currently needed. Extensions require policy review rather than silently bypassing validation. |
| Literal manifest resource ID 1 | Replaced the verifier literal with CREATEPROCESS_MANIFEST_RESOURCE_ID. |
| Critical: empty SelectNodes becomes one null item | Disproved on PowerShell 5: SelectNodes returns an empty XmlNodeList, enumerated to Count=0. Existing empty-report regression rejects it; strengthened the regression to require the exact no-tests error rather than accepting an incidental null-reference failure. |
| Installed AppxManifest parsed without explicit DTD/entity settings | Fixed: XmlReaderSettings.DtdProcessing=Prohibit, XmlResolver=null on reader/document and 1 MiB character limit, with stream/reader disposal. Package hash checks still precede parsing/signing. |
| Helper does not throw on warnings and optional FAIL | Intentional: required FAIL/overall FAIL/nonzero tool exit fail execution; warnings and optional FAIL are printed and recorded for review, never labeled a clean PASS. Current Microsoft guidance treats WACK as optional local validation; the observed warning has separate static/runtime DPI evidence. |
| Missing DTD bypass and longPathAware removal tests | Added encoded internal/external DTD cases, valid UTF-16 coverage and removal of longPathAware to policy regressions. |
| Cache save needs contents:write | Rejected: actual read-only workflow saved the cache in run 47851485604 and restored it in 47870805651. Do not grant repository write permission for a disproven claim. |
| Missing LASTEXITCODE check after bootstrap script | Retained: bootstrap uses terminating PowerShell errors and checks signatures/hashes; it does not invoke native programs whose exit codes need checking. Wrappers already check native tool exits. Stale LASTEXITCODE does not measure success of PowerShell cmdlets. |
| WACK not executed in CI | Intentional documented boundary: CI covers packaging/inventory/cleanup, with GUI explicitly skipped. Owner supplied interactive WACK and unelevated GUI evidence. Do not describe CI as WACK/clean-host certification. |
| Failure prevents diagnostic artifact upload | Fixed: upload uses always() to preserve existing candidate/diagnostic files after failure. This does not imply a failed test passed or that a report exists if execution failed before creating one. |
| Handoff README differs from repository README | Intentional standalone-bundle acceptance README. Added explicit source comment; release instructions link the acceptance document. |
| Fixed WACK installation path | Default derives from ProgramFiles(x86); helper/generated launcher accept WackPath for nonstandard installations and explicitly report a missing tool. |

### Four additional threads found during the complete thread audit

The owner accepted the dispositions above for commit 431a832. The following
four dispositions are an explicit supplement, not automatically covered by that
acceptance. The complete GraphQL review-thread listing exposed these additional
inline suggestions; all are addressed below.

| Finding | Disposition |
| --- | --- |
| Missing/malformed WACK XML loses installed diagnostic report | Added a failure report with stage, error type, observed GUI state and WACK exit/result when no complete installed report exists. Uninstall/cleanup are explicitly unconfirmed in this early report; finally still runs. No raw input XML or exception message is logged. |
| Hardcoded clean_host_without_python=false misrepresents host state | Replace it in future helper reports with clean_host_assessment explicitly requiring owner attestation. The script cannot reconstruct whether development tools existed before testing. Historical reports and owner attestations remain unchanged. No vault or public app API format is affected. |
| Missing/malformed provenance produces unhandled CLI tracebacks | Validate required provenance structure and catch expected input/file/XML/ZIP errors at the handoff CLI with a nonzero exit and concise message. Programming KeyError is not broadly suppressed. Regression cases cover missing file, malformed JSON and missing required fields. |
| Candidate filenames allow dot/dot-dot/trailing dot or space | Explicitly reject these forms in filename validation. The existing exact inventory requirement already rejects dot/dot-dot as extra members; retain both independent checks. |

References: [ElementTree parser targets](https://docs.python.org/3/library/xml.etree.elementtree.html#xml.etree.ElementTree.TreeBuilder.doctype),
[cache save](https://github.com/wrogistefan/desktop-2fa/actions/runs/47851485604),
[cache restore](https://github.com/wrogistefan/desktop-2fa/actions/runs/47870805651),
[current local-validation guidance](https://learn.microsoft.com/en-us/windows/msix/package/packaging-uwp-apps#validate-your-app-package-locally).
