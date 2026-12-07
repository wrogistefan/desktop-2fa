# Explicit, idempotent recovery for a known interrupted synthetic acceptance run.
param(
    [Parameter(Mandatory = $true, ParameterSetName = 'Record')][string]$RecoveryFile,
    [Parameter(Mandatory = $true, ParameterSetName = 'Thumbprint')][string]$CertificateThumbprint,
    [switch]$DisposableHost
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (-not $DisposableHost) { throw 'Recovery is only for a disposable test host.' }
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Run recovery as administrator.' }
$thumbprint = $CertificateThumbprint
if ($PSCmdlet.ParameterSetName -eq 'Record') {
    $record = Get-Content -LiteralPath $RecoveryFile -Raw -Encoding UTF8 | ConvertFrom-Json
    $thumbprint = $record.certificate_thumbprint
}
if ($thumbprint -notmatch '^[A-Fa-f0-9]{40}$') { throw 'Invalid recovery certificate thumbprint.' }
$subject = 'CN=Desktop2FA Synthetic MSIX Acceptance'
$failures = @()
$packages = @(Get-AppxPackage -Name 'Desktop2FA.Synthetic.MsixAcceptance')
foreach ($package in $packages) {
    try {
        if ($package.Publisher -ne $subject) { throw 'Refusing to remove an unexpected publisher.' }
        Remove-AppxPackage -Package $package.PackageFullName -ErrorAction Stop
    } catch { $failures += $_.Exception.Message }
}
foreach ($store in @('Cert:/LocalMachine/TrustedPeople/', 'Cert:/CurrentUser/My/')) {
    $path = $store + $thumbprint
    try {
        if (Test-Path -LiteralPath $path) {
            if ((Get-Item -LiteralPath $path).Subject -ne $subject) { throw 'Unexpected certificate subject.' }
            Remove-Item -LiteralPath $path -ErrorAction Stop
        }
        if (Test-Path -LiteralPath $path) { throw 'Certificate remains after cleanup.' }
    } catch { $failures += $_.Exception.Message }
}
if (@(Get-AppxPackage -Name 'Desktop2FA.Synthetic.MsixAcceptance').Count -ne 0) {
    $failures += 'Synthetic package remains installed.'
}
if ($failures.Count -gt 0) { throw ('Synthetic cleanup failed: ' + ($failures -join '; ')) }
Write-Output 'Synthetic package and both recorded certificate entries are absent.'
