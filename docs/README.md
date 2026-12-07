# Documentation

For the Windows desktop v1.0 workflow, start with the
[Windows user guide](windows-user-guide.md): installation without Python, first
vault, accounts/QR, encrypted backups and recovery. The 1.0.0 release was
authorized on 2026-12-06; check About for your build's actual version.

Use the [CLI/Textual manual](user_manual.md) for commands, global option
placement, password files, recovery and exit/output contracts. Examples use
synthetic data; choose a temporary vault with `--vault` when trying them.

- [Security model and limitations](SECURITY.md)
- [Cryptographic format and compatibility](crypto.md)
- [Persistence guarantees and evidence](persistence.md)
- [CLI UX contract](ux.md) and [presentation/output](cli-ux.md)
- [External adapter scope](import_adapters.md) (Python helpers, not CLI modes)
- [Development tools](development.md)
- [Desktop-2FA v1.0 Windows release roadmap](v1-roadmap.md)
- [Windows GUI create/unlock preview](design/gui-vault.md) and [session security](gui-vault-security.md)
- [Desktop GUI manual account creation preview](design/gui-add-account.md)
- [Desktop GUI account editing/deletion preview](design/gui-edit-account.md)
- [Selected-account LAN transfer design and roadmap](transfer/README.md) (not implemented)
- [CI graph, tested runtimes and publication gates](ci.md)
- [Repository inventory](repository_inventory.md)
- [Windows 1.0.0 release checklist](release-v1.0.md) and [historical 0.11.0 checklist](release_checklist.md)
- [Microsoft Store publication plan and MSIX scaffolding](microsoft-store-publication.md)
- [MSIX release build, assigned identity and acceptance](msix-release.md)
- [Store submission handoff and English listing copy](store-submission.md)
- [MSIX submission API and automation prerequisites](store-automation.md)
- [Desktop application privacy policy](privacy.md)
- [Historical reports](archive/README.md), preserved with provenance and superseded banners

The 0.11.0 [Textual interface](user_manual.md#textual-terminal-ui) includes
account and vault operations, live codes and password-confirmed writes. See its
[threat analysis](textual-security.md) and [synthetic captures](../assets/screenshots/textual-ui/README.md). Vaults remain offline. No document is a certification
or a guarantee against a compromised host, offline guessing or power loss.
