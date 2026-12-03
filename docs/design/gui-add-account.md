# Manual account creation — issue #118

This feature directly supports the Windows v1.0 release. One branch and PR cover
its form, authenticated background write, translations, verification and preview.
Editing/deletion belong to #119; QR import to #120. Watch/transfer work is deferred.

## Approved interaction

The maintainer approved Add account above the unlocked list and a form in the
main content area: Service, Account name and masked TOTP key; collapsible advanced
options for SHA1/SHA256/SHA512, 6/7/8 digits and a positive period in seconds.
Defaults are SHA1, six digits and 30 seconds. The existing vault password confirms
saving. Add account and Cancel use the approved dark/blue/Segoe UI foundation.
Errors appear in the form. Success returns to the list and reveals the added row,
including after an old search or when the row belongs on another 50-account page.

The service and account name are trimmed; keys follow the existing ASCII Base32
normalization. A duplicate account name is refused using the Vault collision rule,
even with a different service. Existing accounts and their TOTP parameters are
preserved. Password fields clear on every submission. A masked key remains while
correcting invalid fields; valid submission, cancellation, navigation away, lock
and close clear its field. Live retranslation updates labels without rebuilding
active controls. Five-language translations remain working copy pending final
native-language review.

![Approved manual account form, Polish, synthetic example](gui-add-account-pl.png)

## Write boundaries and threat review

No cryptography, KDF parameters, vault format, Vault public API or CLI behavior
changes. A Qt worker loads a separate candidate with the supplied password,
compares its encrypted revision with the unlocked session and applies the shared
entry-service add operation. The existing revision-aware atomic save provides
the final publication check. The displayed object is not mutated and is replaced
only after confirmed success. A changed revision or uncertain publication locks
the GUI and requires explicit reload; no blind retry or empty replacement occurs.

Threats considered include incorrect passwords, malformed keys/parameters,
duplicate names, external replacement before and after authentication, I/O errors,
post-publication uncertainty, duplicate submissions and late completion after
lock/close. Workers emit fixed failure identifiers; raw exceptions and credential
values are neither displayed nor logged. The password/key references held by the
worker are released on completion and failed startup. Python/Qt cannot guarantee
secret erasure from memory.

Cancel is available before submission; during work it is disabled. Lock/close
invalidates the result and clears the displayed data, but cannot interrupt native
KDF/I/O. An already started save may still add the account on disk; reopening the
vault establishes its actual state. Close waits for the worker rather than
forcing thread destruction. This preserves the session model used by the vault
forms and the write-authentication/revision rules used by Textual.

## Verification and delivery

Local focused verification: 201 GUI tests passed, including 31 new manual-add
cases. Ruff, source mypy and PowerShell build-script parsing passed. Full
regression and final frozen-build verification are in progress.
Tests use temporary files, synthetic credentials and public RFC key material.
No real user vault is needed.

Build from the checkout root with the approved GUI/build tools installed:

```powershell
./scripts/build_gui_vault.ps1 -Preview AddAccount
```

Output: `dist/gui-add-account/Desktop2FA-AddAccount/Desktop2FA-AddAccount.exe`.
Keep the entire folder together. This is a development preview; installer, final
icon/version metadata, accessibility and final clean-machine release acceptance
remain Windows-release work. No networking or cross-device features are added.
