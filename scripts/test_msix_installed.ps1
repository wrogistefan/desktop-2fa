# Elevated active PowerShell on a disposable account/VM only; synthetic identity.
param(
    [Parameter(Mandatory = $true)][string]$Package,
    [switch]$RunWack,
    [switch]$ManualAcceptance,
    [switch]$DisposableHost
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (-not $DisposableHost) { throw 'Use -DisposableHost only on a disposable Windows account/VM.' }
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Test certificate trust and WACK require an elevated active session.'
}
if (-not (Test-Path -LiteralPath 'pyproject.toml')) { throw 'Run from repository root.' }
$syntheticName = 'Desktop2FA.Synthetic.MsixAcceptance'
$syntheticPublisher = 'CN=Desktop2FA Synthetic MSIX Acceptance'
if (@(Get-AppxPackage -Name $syntheticName).Count -ne 0) { throw 'Synthetic package already installed.' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class MsixSyntheticProcessIdentity {
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    public static extern int GetPackageFullName(IntPtr process, ref uint length, StringBuilder name);
}
'@
$packagePath = (Resolve-Path -LiteralPath $Package).Path
$archive = [IO.Compression.ZipFile]::OpenRead($packagePath)
try {
    $reader = New-Object IO.StreamReader($archive.GetEntry('AppxManifest.xml').Open())
    try { [xml]$manifest = $reader.ReadToEnd() } finally { $reader.Dispose() }
} finally { $archive.Dispose() }
if ($manifest.Package.Identity.Name -ne $syntheticName -or
    $manifest.Package.Identity.Publisher -ne $syntheticPublisher) {
    throw 'Refusing to install or sign a non-synthetic package.'
}
$root = (Get-Location).Path
$work = Join-Path $root ('build/msix-installed/' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work -Force | Out-Null
$signedPackage = Join-Path $work 'synthetic-signed.msix'
Copy-Item -LiteralPath $packagePath -Destination $signedPackage
$signTool = Join-Path $root 'build/tooling/windows-sdk-10.0.26100.9457/bin/10.0.26100.0/x64/signtool.exe'
$cert = $null
$installed = $null
$packageInstalled = $false
$application = $null
$wackResult = $null
$wackSummary = $null
$manualAccepted = $false
try {
    $cert = New-SelfSignedCertificate -Type Custom -Subject $syntheticPublisher `
        -CertStoreLocation Cert:/CurrentUser/My -KeyUsage DigitalSignature `
        -KeyExportPolicy NonExportable -HashAlgorithm SHA256 `
        -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')
    $publicCertificate = Join-Path $work 'synthetic-public.cer'
    Export-Certificate -Cert $cert -FilePath $publicCertificate | Out-Null
    Import-Certificate -FilePath $publicCertificate -CertStoreLocation Cert:/LocalMachine/TrustedPeople | Out-Null
    & $signTool sign /fd SHA256 /sha1 $cert.Thumbprint $signedPackage
    if ($LASTEXITCODE -ne 0) { throw 'Synthetic signing failed.' }
    Add-AppxPackage -Path $signedPackage
    $packageInstalled = $true
    $installed = Get-AppxPackage -Name $syntheticName
    if ($null -eq $installed -or $installed.Publisher -ne $syntheticPublisher) { throw 'Installed identity mismatch.' }
    if ([string]$installed.Version -ne $manifest.Package.Identity.Version) { throw 'Installed version mismatch.' }
    $inventory = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path (Split-Path $packagePath) 'payload-manifest.json') | ConvertFrom-Json
    foreach ($entry in $inventory.files_sha256.PSObject.Properties) {
        $file = [IO.Path]::GetFullPath((Join-Path $installed.InstallLocation $entry.Name))
        if (-not $file.StartsWith($installed.InstallLocation + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Inventory escapes installation.' }
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $entry.Value) { throw 'Installed payload hash mismatch.' }
    }
    $application = Start-Process -FilePath (Join-Path $installed.InstallLocation 'Desktop2FA.exe') -PassThru
    $null = $application.Handle
    $deadline = [DateTime]::UtcNow.AddSeconds(30)
    do {
        Start-Sleep -Milliseconds 250
        $application.Refresh()
        if ($application.HasExited) { throw 'Installed synthetic GUI exited at startup.' }
    } while ($application.MainWindowHandle -eq 0 -and [DateTime]::UtcNow -lt $deadline)
    if ($application.MainWindowHandle -eq 0) { throw 'Installed synthetic GUI did not create a window.' }
    [uint32]$identityLength = 0
    $identityResult = [MsixSyntheticProcessIdentity]::GetPackageFullName($application.Handle, [ref]$identityLength, $null)
    if ($identityResult -ne 122 -or $identityLength -eq 0) { throw 'Installed process has no package identity.' }
    $processIdentity = New-Object Text.StringBuilder([int]$identityLength)
    if ([MsixSyntheticProcessIdentity]::GetPackageFullName($application.Handle, [ref]$identityLength, $processIdentity) -ne 0 -or
        $processIdentity.ToString() -ne $installed.PackageFullName) { throw 'Installed process identity mismatch.' }
    $manualData = Join-Path $work 'manual-data'
    New-Item -ItemType Directory -Path $manualData | Out-Null
    if ($ManualAcceptance) {
        Write-Output ('Synthetic vault/backup test directory: ' + $manualData)
        Write-Output 'Complete the README checklist using synthetic data only. Do not enter real secrets.'
        $manualAccepted = (Read-Host 'Type ACCEPTED after all manual checks pass, or anything else to record incomplete acceptance') -ceq 'ACCEPTED'
    }
    $application.Refresh()
    if (-not $application.HasExited) {
        $null = $application.CloseMainWindow()
        if (-not $application.WaitForExit(10000)) { throw 'Installed synthetic GUI did not close.' }
    }
    $externalHashes = @(Get-ChildItem -LiteralPath $manualData -File | Get-FileHash -Algorithm SHA256)
    if ($RunWack) {
        $appCert = 'C:/Program Files (x86)/Windows Kits/10/App Certification Kit/appcert.exe'
        & $appCert reset
        if ($LASTEXITCODE -ne 0) { throw 'WACK reset failed.' }
        & $appCert test -packagefullname $installed.PackageFullName -reportoutputpath (Join-Path $work 'wack-report.xml')
        $wackResult = $LASTEXITCODE
        . (Join-Path $PSScriptRoot 'msix_wack_report.ps1')
        $wackSummary = Read-MsixWackReport -Path (Join-Path $work 'wack-report.xml')
        Write-Output ('WACK XML summary: ' + ($wackSummary | ConvertTo-Json -Compress))
        if ($wackSummary.overall_result -ne 'PASS' -or $wackSummary.warnings -gt 0 -or
            $wackSummary.optional_failures -gt 0) {
            Write-Warning 'WACK XML is not a clean pass. Review all warnings and optional failures.'
        }
    }
    Remove-AppxPackage -Package $installed.PackageFullName
    $packageInstalled = $false
    $installed = $null
    if (@(Get-AppxPackage -Name $syntheticName).Count -ne 0) { throw 'Synthetic uninstall failed.' }
    foreach ($entry in $externalHashes) {
        if (-not (Test-Path -LiteralPath $entry.Path) -or
            (Get-FileHash -LiteralPath $entry.Path -Algorithm SHA256).Hash -ne $entry.Hash) { throw 'External synthetic data changed during uninstall.' }
    }
    @{
        synthetic_only = $true
        windows_version = [Environment]::OSVersion.Version.ToString()
        version = $manifest.Package.Identity.Version
        source_package_sha256 = (Get-FileHash -LiteralPath $packagePath -Algorithm SHA256).Hash
        signed_test_sha256 = (Get-FileHash -LiteralPath $signedPackage -Algorithm SHA256).Hash
        installed_inventory = $true
        gui_window = $true
        process_package_identity = $true
        manual_acceptance_confirmed = $manualAccepted
        external_synthetic_files_preserved = $externalHashes.Count
        uninstall = $true
        wack_exit_code = $wackResult
        wack_report = $wackSummary
        clean_host_without_python = $false
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $work 'installed-report.json') -Encoding UTF8
    if ($RunWack -and ($wackResult -ne 0 -or $wackSummary.overall_result -eq 'FAIL' -or
        $wackSummary.required_failures -gt 0)) { throw 'WACK did not pass; inspect report.' }
    Write-Output $work
} finally {
    if ($null -ne $application) {
        $application.Refresh()
        if (-not $application.HasExited) { $application.Kill(); $application.WaitForExit() }
        $application.Dispose()
    }
    if ($packageInstalled) {
        Get-AppxPackage -Name $syntheticName | Remove-AppxPackage -ErrorAction Continue
    }
    if ($null -ne $cert) {
        Remove-Item -LiteralPath ('Cert:/LocalMachine/TrustedPeople/' + $cert.Thumbprint) -ErrorAction Continue
        Remove-Item -LiteralPath ('Cert:/CurrentUser/My/' + $cert.Thumbprint) -ErrorAction Continue
    }
}
