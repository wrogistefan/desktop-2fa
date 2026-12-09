# MSIX candidate acceptance on a separate Windows machine

This is an acceptance candidate, not a published release or Store certification.
Use only synthetic accounts, secrets, passwords and vaults. Use a disposable
Windows 11 x64 account/VM without Python, Qt or developer tools installed before
testing. Administrator rights are required for temporary certificate trust and
WACK. Python and Qt do not need to be installed.

## Bundle contents

- `store/`: unsigned candidate with the Partner Center identity, intended for
  Store submission. Do not install this unsigned file by double-clicking it.
- `synthetic/`: separate `Desktop2FA.Synthetic.MsixAcceptance` test identity.
  Never submit this package to the Store.
- `scripts/`: SDK preparation, installation test and WACK XML interpretation.
- `fixtures/`: public synthetic PNG/JPEG QR inputs and a clipboard image.
- `build/tooling/msix-download/sdk.nupkg`: checksum-pinned Microsoft SDK tools.
- `HANDOFF.json` and `SHA256SUMS.txt`: source identity and file checksums.

## Run the test

1. Verify the ZIP SHA256 against the separate `.sha256` file. Extract it,
   preserving its directory structure, for example to `C:\MsixAcceptance`.
2. Open **Windows PowerShell as administrator** on the disposable account and
   change to the extracted directory. Record the Windows edition/build from
   `winver` and confirm whether Python/Qt/dev tools were absent before testing.
3. Prepare the SDK tools; this changes execution policy only for its process:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/bootstrap_msix_tools.ps1
   ```

   The SDK archive is included, so no download is needed if its checksum matches.
   Windows signature-chain verification may need Internet access; complete this
   preparation before testing offline.
4. Disconnect the network and run the test:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Run-Acceptance.ps1 -ManualAcceptance
   ```

   `-DisposableHost` explicitly acknowledges a disposable test account/VM. The
   script creates a non-exportable synthetic signing key, temporarily trusts its
   public certificate and signs a separate copy of the synthetic MSIX. It
   installs that identity and checks the installed files. When prompted, launch
   **Desktop-2FA TEST ONLY from the Windows Start menu**, normally without
   administrator rights. The helper waits up to 120 seconds and verifies that
   the GUI process is unelevated and has the installed package identity.
   Finally it removes its package and certificates. Do not use it for unknown
   packages or the real Store identity.

   The generated launcher pins the expected package SHA256. Trust it only after
   independently checking the outer ZIP against the checksum provided through
   the authenticated GitHub draft. Do not replace the pinned digest with a hash
   calculated from an unknown replacement package. The lower-level helper now
   requires `-PackageSha256` and refuses a mismatch before signing/installing.

## Manual checklist

Use the `manual-data` directory printed by the script. Do not use the default
vault or any existing personal files.

- [ ] About shows the application version recorded in `HANDOFF.json`; the icon
  and taskbar grouping are correct.
- [ ] Create a synthetic `.d2fa` vault, including a path with non-ASCII characters.
- [ ] Add a synthetic account manually; check the countdown and clipboard copy.
  You may use the public test key `JBSWY3DPEHPK3PXP` exclusively for a synthetic
  account. Do not include generated codes or passwords in the report.
- [ ] Lock the vault, reject a wrong password, then unlock with the correct one.
- [ ] Rename and delete a synthetic account; reopen the vault.
- [ ] Import `fixtures/synthetic-file.png` (`qr-png@example.invalid`, SHA1,
  6 digits, 30 s) and `fixtures/synthetic-file.jpg` (`qr-jpeg@example.invalid`,
  SHA512, 8 digits, 45 s). Copy the pixels of `synthetic-clipboard.png` (not the
  file) and paste into the app (`qr-clipboard@example.invalid`, SHA256, 8 digits,
  60 s). The issuer is `SYNTHETIC RC`. Check preview and cancellation.
- [ ] Create an encrypted backup and restore to a new file under `manual-data`.
  An existing destination must be rejected. Preserve the source copy.
- [ ] Reject a deliberately corrupted separate copy without overwriting it.
- [ ] Check all five languages, keyboard use, display scaling, manual lock and
  the five-minute idle lock. For this DPI candidate, check 100%, 150% and 200%
  scaling where available, including dialogs and movement between monitors.
- [ ] Confirm operation with the network disconnected.

Return to PowerShell. Enter `ACCEPTED` only after all manual checks pass; any
other input records incomplete acceptance. The script closes and uninstalls the
app, then compares top-level synthetic files in `manual-data` before/after
uninstall. A zero file count does not establish retention. This does not prove
retention for arbitrary paths or package-private storage.

## WACK and reporting

WACK is a separate step. Install Windows App Certification Kit from the official
[Windows SDK](https://learn.microsoft.com/en-us/windows/apps/windows-sdk/downloads)
10.0.26100.9457 installer (feature `OptionId.WindowsSoftwareLogoToolkit`). The
BuildTools archive in the ZIP does **not** contain WACK. Repeat the test above
with `-RunWack` added, from an active administrator session, not a service or
Session 0. To generate only the installed smoke/WACK evidence, omit
`-ManualAcceptance`; that run will not record manual acceptance. For WACK only:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Run-Acceptance.ps1 -RunWack
```

Launch the test app normally from Start when prompted. CI uses `-SkipGui` for
installation/inventory/cleanup checks; it does not claim an unelevated GUI test.
For a nonstandard WACK installation, supply its full executable path with
`-WackPath` to the generated launcher. Use the installed Microsoft WACK tool.

Reports are written under `build/msix-installed/<identifier>/`. Read
`wack-report.xml`, not just the process exit code. The helper also records the
XML summary in `installed-report.json`, warns on non-clean results and fails
on required FAIL results even when WACK exits with code 0. Warnings require
explicit review; an optional FAIL is not a clean PASS.

Provide the two reports, Windows version, ZIP SHA256, clean-host confirmation
and checklist results. Do not send vaults, private keys, passwords, `otpauth`
URIs, QR images or generated codes. Redact personal machine/account details
before publishing reports.

## Recover an interrupted run

The helper prints and saves `build/msix-installed/<identifier>/recovery.json`
before trusting its certificate or installing the package. If PowerShell or the
machine stopped before cleanup, open an elevated PowerShell in this extracted
directory and run (replace the identifier):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/cleanup_msix_test.ps1 -RecoveryFile 'build/msix-installed/<identifier>/recovery.json' -DisposableHost
```

This explicitly removes only the synthetic package with the expected publisher
and the recorded certificate thumbprint with the expected synthetic subject.
It checks both certificate stores and can be repeated. Cleanup failures are
errors; resolve them before starting another run. Close the test GUI first.

Upgrade from a previous installed MSIX, interrupted updates, CLI/Inno/MSIX
coexistence and acceptance of the Store-signed package remain separate release
gates. Prior acceptance evidence applies only to its identified candidate.
