# Prepare synthetic deployment rehearsal packages; never a Store submission.
param(
    [Parameter(Mandatory = $true)][string]$Package,
    [switch]$DisposableHost
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (-not $DisposableHost) { throw 'Use only on a disposable Windows account/VM.' }
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Run preparation as administrator.' }
$name = 'Desktop2FA.Synthetic.MsixAcceptance'
$publisher = 'CN=Desktop2FA Synthetic MSIX Acceptance'
if (@(Get-AppxPackage -Name $name).Count -ne 0) { throw 'Clean up the previous synthetic installation first.' }
# Independently verified fdb4009 synthetic candidate; no arbitrary package signing.
$expected = '50FA8039D65EFF331DC338BAC550C91D8EB8B54D636E70D135D467D307A8BFB9'
$source = (Resolve-Path -LiteralPath $Package).Path
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $expected) { throw 'Not the approved fdb4009 synthetic package.' }
$root = (Get-Location).Path
if (-not (Test-Path -LiteralPath 'pyproject.toml')) { throw 'Run from the extracted acceptance bundle root.' }
& (Join-Path $root 'scripts/bootstrap_msix_tools.ps1')
$tools = Join-Path $root 'build/tooling/windows-sdk-10.0.26100.9457/bin/10.0.26100.0/x64'
$work = Join-Path $root ('build/msix-lifecycle/' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
$target = Join-Path $work 'target-1.1.0.0.msix'
Copy-Item -LiteralPath $source -Destination $target
if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -ne $expected) { throw 'Copied candidate hash mismatch.' }
$payload = Join-Path $work 'baseline-payload'
& (Join-Path $tools 'makeappx.exe') unpack /p $target /d $payload
if ($LASTEXITCODE -ne 0) { throw 'Unpacking synthetic candidate failed.' }
$manifestPath = Join-Path $payload 'AppxManifest.xml'
$settings = New-Object System.Xml.XmlReaderSettings
$settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
$settings.XmlResolver = $null
$settings.MaxCharactersInDocument = 1048576
$reader = [System.Xml.XmlReader]::Create($manifestPath, $settings)
try {
    $manifest = New-Object System.Xml.XmlDocument
    $manifest.XmlResolver = $null
    $manifest.Load($reader)
} finally { $reader.Dispose() }
if ($manifest.Package.Identity.Name -ne $name -or $manifest.Package.Identity.Publisher -ne $publisher -or
    $manifest.Package.Identity.Version -ne '1.1.0.0') { throw 'Unexpected synthetic identity/version.' }
# Deployment-only fixture: identical application bytes, lower package version.
$manifest.Package.Identity.Version = '1.0.99.0'
$manifest.Save($manifestPath)
$baseline = Join-Path $work 'baseline-1.0.99.0.msix'
& (Join-Path $tools 'makeappx.exe') pack /d $payload /p $baseline /h SHA256
if ($LASTEXITCODE -ne 0) { throw 'Packing baseline rehearsal failed.' }
$cert = $null
$recovery = Join-Path $work 'recovery.json'
try {
    $cert = New-SelfSignedCertificate -Type Custom -Subject $publisher `
        -CertStoreLocation Cert:/CurrentUser/My -KeyUsage DigitalSignature `
        -KeyExportPolicy NonExportable -HashAlgorithm SHA256 `
        -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')
    @{ certificate_thumbprint = $cert.Thumbprint } | ConvertTo-Json | Set-Content -LiteralPath $recovery -Encoding UTF8
    $public = Join-Path $work 'synthetic-public.cer'
    Export-Certificate -Cert $cert -FilePath $public | Out-Null
    Import-Certificate -FilePath $public -CertStoreLocation Cert:/LocalMachine/TrustedPeople | Out-Null
    foreach ($candidate in @($baseline, $target)) {
        & (Join-Path $tools 'signtool.exe') sign /fd SHA256 /sha1 $cert.Thumbprint $candidate
        if ($LASTEXITCODE -ne 0) { throw 'Synthetic signing failed.' }
    }
    # Deliberately invalid fixture: failure coverage, never interruption coverage.
    [IO.File]::WriteAllBytes((Join-Path $work 'invalid-update.msix'), [byte[]](0, 1, 2, 3))
    New-Item -ItemType Directory -Path (Join-Path $work 'external-data') | Out-Null
    @{
        source_package_sha256 = $expected
        fixture_only = $true
        baseline_is_historical_application = $false
        baseline_version = '1.0.99.0'
        target_version = '1.1.0.0'
        baseline_sha256 = (Get-FileHash -LiteralPath $baseline -Algorithm SHA256).Hash
        target_signed_sha256 = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
        acceptance = 'NOT RUN'
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $work 'preparation.json') -Encoding UTF8
} catch {
    if ($null -ne $cert) {
        & (Join-Path $root 'scripts/cleanup_msix_test.ps1') -CertificateThumbprint $cert.Thumbprint -DisposableHost
    }
    throw
}
Write-Output ('WORK DIRECTORY: ' + $work)
Write-Output ('RECOVERY RECORD: ' + $recovery)
Write-Output 'Preparation only. No package was installed and no lifecycle test passed yet.'
Write-Output 'Follow docs/msix-lifecycle-acceptance.md. Remove the recorded certificate after testing.'
