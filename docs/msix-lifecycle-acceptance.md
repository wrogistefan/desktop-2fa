# Synthetic MSIX lifecycle rehearsal

Run only on a disposable Windows 11 account/VM using synthetic vaults. This
procedure does not install the Store identity or submit anything to Microsoft.
It uses the verified fdb4009 synthetic candidate and the SDK already included in
its acceptance bundle. Keep that bundle intact; copy the reviewed
`scripts/prepare_msix_lifecycle.ps1` into its `scripts` directory.

The baseline has package version 1.0.99.0 but **the same application payload** as
1.1.0.0. It is a deployment fixture, not a released historical app. Updating it
tests Windows deployment and data survival, not a historical data migration.
About displays application version 1.1.0 in both fixtures.

## Prepare and install the baseline

From elevated Windows PowerShell in the extracted kilo-fdb4009 bundle:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\prepare_msix_lifecycle.ps1 -Package .\synthetic\Desktop2FA-TEST-ONLY-1.1.0.0-x64.msix -DisposableHost
```

Preparation pins the original candidate SHA256, creates both signed fixtures
with one temporary non-exportable certificate, and prints a unique work directory.
It leaves that certificate trusted for the rehearsal; it does not install an app.
Set `$work` to the **printed absolute directory**, then run:

```powershell
$work = 'REPLACE_WITH_PRINTED_WORK_DIRECTORY'
$name = 'Desktop2FA.Synthetic.MsixAcceptance'
Add-AppxPackage -Path (Join-Path $work 'baseline-1.0.99.0.msix')
Get-AppxPackage -Name $name | Select-Object Name, Version, Publisher
```

Expect version 1.0.99.0 and publisher `CN=Desktop2FA Synthetic MSIX Acceptance`.
Launch **Desktop-2FA TEST ONLY** normally from Start, never from the administrator
shell. Create a synthetic vault and encrypted backup under the work directory's
`external-data`. Close and reopen both successfully. Close the app.

```powershell
$data = Join-Path $work 'external-data'
$before = @(Get-ChildItem -LiteralPath $data -File | Get-FileHash -Algorithm SHA256)
if ($before.Count -lt 2) { throw 'Create a synthetic vault and encrypted backup first.' }
$before | Select-Object Path, Hash | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $work 'external-before.json') -Encoding UTF8
```

## Failed deployment, then closed-app update

```powershell
$failedAsExpected = $false
try { Add-AppxPackage -Path (Join-Path $work 'invalid-update.msix') -ErrorAction Stop }
catch { $failedAsExpected = $true }
if (-not $failedAsExpected) { throw 'Invalid package was unexpectedly accepted.' }
if ([string](Get-AppxPackage -Name $name).Version -ne '1.0.99.0') { throw 'Baseline did not remain installed.' }
```

Reopen the baseline normally and verify the synthetic vault still opens. Close
it. This is invalid-package rejection, **not an interrupted update**.

```powershell
Add-AppxPackage -Path (Join-Path $work 'target-1.1.0.0.msix')
if ([string](Get-AppxPackage -Name $name).Version -ne '1.1.0.0') { throw 'Target version not installed.' }
foreach ($file in $before) {
    if ((Get-FileHash -LiteralPath $file.Path -Algorithm SHA256).Hash -ne $file.Hash) { throw 'External file changed.' }
}
```

Launch from Start and open the vault, reject a wrong password, then open with the
correct password. Confirm entries, lock and reopen. Do not edit the vault while
comparing the original hashes. Record the observed results without passwords,
codes, entry contents or personal paths.

## Uninstall, reinstall and backup recovery

Close the app. In the same PowerShell session:

```powershell
$installed = Get-AppxPackage -Name $name
if ($installed.Publisher -ne 'CN=Desktop2FA Synthetic MSIX Acceptance') { throw 'Unexpected publisher.' }
Remove-AppxPackage -Package $installed.PackageFullName
if (@(Get-AppxPackage -Name $name).Count -ne 0) { throw 'Package remains installed.' }
foreach ($file in $before) {
    if ((Get-FileHash -LiteralPath $file.Path -Algorithm SHA256).Hash -ne $file.Hash) { throw 'External file missing or changed after uninstall.' }
}
Add-AppxPackage -Path (Join-Path $work 'target-1.1.0.0.msix')
```

Launch normally, open the retained vault and restore the encrypted backup into
a **new file** under external-data. Verify it opens. Do not overwrite the source.
This verifies the selected external directory only, not package-private storage.

## Inno coexistence and locking

On the disposable account, use the separately verified official Inno installer;
record its version and SHA256. Do not download an arbitrary replacement.

1. Keep both channels installed. Launch them separately and confirm both work.
2. With both apps closed, make a synthetic vault copy for this scenario.
3. Open and unlock that copy in one channel. Attempt opening/unlocking the exact
   same path in the other channel. Record whether it safely refuses access; do
   not force a write or assume simultaneous editing is supported.
4. Close the first app and open in the second. Make one synthetic edit, close,
   reopen in the first, and confirm the edit persists. Repeat in reverse.
5. Uninstall only the synthetic MSIX. Confirm Inno and the external vault remain
   usable. Record this separately from any Inno uninstallation test.

Any unexpected concurrent writable access or data loss is a failure requiring
investigation; do not mark #162 complete solely because both apps launch.

## Open-app updates and interruption: separate VM snapshots

Take a VM snapshot of the installed baseline with the synthetic external vault
and backup. Use separate restores for each scenario, retaining the same signing
certificate. Never simulate power loss on a personal host.

- Launch/unlock the baseline, complete a synthetic write, and update using
  `Add-AppxPackage -Path <target> -DeferRegistrationWhenPackagesAreInUse`.
  Close and relaunch normally. Record registered version and vault readability.
- Restore the baseline snapshot. Launch it, then use
  `Add-AppxPackage -Path <target> -ForceTargetApplicationShutdown`.
  Record process shutdown and verify the last completed write after relaunch.
  This does not prove interruption during an active write.
- Restore again. Cancel an actual deployment while it is still running, or use
  controlled VM interruption during deployment. Record the observed phase and
  registered version after recovery. If deployment already finished, record
  **NOT EXERCISED**, not PASS. Verify the vault and backup, then retry deployment.
  A four-byte invalid package or Ctrl+C after completion is not this scenario.

These are documented [Add-AppxPackage update options](https://learn.microsoft.com/en-us/powershell/module/appx/add-appxpackage?view=windows-11).
Sideload rehearsal does not replace a Store-signed flight.

## Cleanup and return evidence

Close the synthetic app. From the extracted bundle root, as administrator:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\cleanup_msix_test.ps1 -RecoveryFile (Join-Path $work 'recovery.json') -DisposableHost
```

Run the same cleanup after an interrupted preparation/session using its exact
recovery record. Preserve preparation.json and synthetic test results; never
share the signing key, vaults, backups, passwords or generated codes. Return a
scenario table containing PASS/FAIL/NOT RUN, host build, candidate checksum,
baseline/target package versions, Inno version/checksum and the observed failure
or interruption phase. Preparation alone is not acceptance. Keep #162/#164 open
for any unexercised required scenarios.
