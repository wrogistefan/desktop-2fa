# MSIX release roadmap

Historical MSIX delivery plan. The 1.1.1 Store update is published and owner
installation/update acceptance is recorded in the [release record](release-1.1.md).
The proposed target and task wording below are not current publication blockers.


Target: next desktop feature release (proposed 1.1.0), retaining the direct Inno
installer and adding a separately identified MSIX channel. The release version
will be finalized with acceptance; existing 1.0.0 artifacts remain immutable.

## 1. Toolchain and Store identity — #161

- Pin official Microsoft Windows SDK BuildTools; verify download SHA256 and
  Authenticode tool signatures, keep tooling in ignored `build/tooling`.
- Obtain Partner Center Package Identity Name, Publisher distinguished name and
  PublisherDisplayName. Store ID is listing metadata, not a manifest identity.
- Validate all manifest fields, version bounds, architecture and capabilities.
- Distinguish clearly synthetic test identity from Store-ready identity.

## 2. Packaged runtime compatibility — #162

- Preserve Windows-assigned AUMID when packaged; retain existing Inno behavior.
- Keep vault format, default paths and write/lock semantics unchanged.
- Document package-private preferences and test cross-channel vault access.
- Use only synthetic vaults; test update interruption and uninstall retention.

## 3. Reproducible MSIX packaging — #163

- Reuse verified PyInstaller inventory; preserve `_internal` and legal resources.
- Generate PNG sizes from the approved existing artwork.
- Validate through MakeAppx; retain hash, manifest and source/tool provenance.
- Reject invalid identity, unsafe paths, modified payload and stale artifacts.

## 4. CI and installed acceptance — #164

- Add candidate workflow with pinned tooling and explicit identity configuration.
- Run existing quality checks and regression tests; preserve Inno pipeline.
- Test signed synthetic package on disposable Windows; do not install test
  certificates or manipulate real user vaults automatically.
- Record clean-host install/update/uninstall and WACK evidence for exact bytes.

## 5. Release and Store handoff — #165

- Supply final Partner Center identity; build from reviewed committed sources.
- Complete synthetic acceptance, full CI, review and any Kilo dispositions.
- Publish next release with MSIX, existing installer, checksums and provenance.
- Prepare privacy policy, screenshots, support details, age rating and
  runFullTrust justification. Store review can still reject a submission; local
  validation is not certification.
- Use controlled Store flight before public distribution. Store submission and
  account operations require the owner's access; no credentials in issues.

See [detailed design and Microsoft references](microsoft-store-publication.md).
