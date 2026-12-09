# Documentation

Desktop-2FA is an offline Windows desktop authenticator, available on
[Microsoft Store](https://apps.microsoft.com/detail/9PJ2PJ2TS8K3). Start with the
[Windows user guide](windows-user-guide.md): installation without Python, your
first vault, accounts/QR, encrypted backups and recovery. The current Store
release is 1.1.1; **About** shows your installed build version.

## Use the application

- [Windows installation and everyday use](windows-user-guide.md)
- [Current release record and channel-specific evidence](release-1.1.md)
- [Privacy policy](privacy.md)
- [Security model and limitations](SECURITY.md)
- [CLI/Textual manual](user_manual.md), for the separately published Python package

The Windows application and Python package have separate publication channels.
CLI/Textual remain available for commands, scripts and terminal workflows; they
are not bundled in the Store GUI. Examples use synthetic data; select a temporary
vault with `--vault` when trying command-line examples.

## Maintain and understand the project

- [Development tools and current GUI source run](development.md)
- [CI graph, tested runtimes and publication gates](ci.md)
- [MSIX release build, assigned identity and acceptance](msix-release.md)
- [MSIX submission API and automation prerequisites](store-automation.md)
- [Windows executable build](windows-executable.md) and [Inno installer](windows-installer.md)
- [Runtime redistribution and legal resources](runtime-redistribution.md)
- [Cryptographic format and compatibility](crypto.md)
- [Persistence guarantees and evidence](persistence.md)
- [GUI vault/session security](gui-vault-security.md)
- [CLI UX contract](ux.md), [output contract](cli-ux.md) and [Textual security](textual-security.md)
- [External adapters](import_adapters.md) (Python helpers, not CLI modes)
- [Selected-account Watch transfer](transfer/README.md): experimental implementation;
  not a supported Store feature, with paired-device acceptance still open

## Design and release history

These records explain past decisions and exact build evidence. Their version
numbers, preview labels and test totals do not describe the current release.

- [GUI design records and original mockup](design/README.md)
- [v1.0 Windows delivery roadmap](v1-roadmap.md) and [1.0.0 release evidence](release-v1.0.md)
- [Original Store assessment](microsoft-store-publication.md) and [MSIX delivery roadmap](msix-roadmap.md)
- [Original Store submission handoff](store-submission.md)
- [0.11.0 checklist](release_checklist.md) and [0.10.0 evidence](release-0.10.0-evidence.md)
- [Earlier repository inventory](repository_inventory.md)
- [Historical reports](archive/README.md), preserved with provenance
- [Product consistency audit and baseline inventories](audits/product-consistency-2026-12-09.md)

Vault operations remain offline. No document is a certification or a guarantee
against a compromised host, offline guessing or power loss.
