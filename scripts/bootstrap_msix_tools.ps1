# Official SDK tools, local to this checkout. No machine-wide SDK installation.
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) { throw 'Run from repository root.' }
$version = '10.0.26100.9457'
$expected = '4c2e0d85f3490e7f7c065c35b4c47fe913b1bc9627e9711ae349b2cdc7edc791'
$download = Join-Path (Get-Location) 'build/tooling/msix-download'
$destination = Join-Path (Get-Location) ('build/tooling/windows-sdk-' + $version)
New-Item -ItemType Directory -Force -Path $download | Out-Null
$bootstrapLock = [IO.File]::Open(
    (Join-Path $download 'bootstrap.lock'),
    [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None
)
try {
$archive = Join-Path $download 'sdk.nupkg'
if (-not (Test-Path -LiteralPath $archive) -or
    (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) {
    $temporary = Join-Path $download ([guid]::NewGuid().ToString('N') + '.nupkg')
    Invoke-WebRequest -UseBasicParsing -Uri "https://api.nuget.org/v3-flatcontainer/microsoft.windows.sdk.buildtools/$version/microsoft.windows.sdk.buildtools.$version.nupkg" -OutFile $temporary
    if ((Get-FileHash -LiteralPath $temporary -Algorithm SHA256).Hash -ne $expected) {
        throw 'Microsoft SDK download checksum mismatch.'
    }
    Move-Item -LiteralPath $temporary -Destination $archive -Force
}
$toolsToCheck = $destination
if (-not (Test-Path -LiteralPath $destination)) {
    $toolsToCheck = $destination + '.staging-' + [guid]::NewGuid().ToString('N')
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($archive, $toolsToCheck)
}
foreach ($tool in @('makeappx.exe', 'signtool.exe')) {
    $path = Join-Path $toolsToCheck ('bin/10.0.26100.0/x64/' + $tool)
    $signature = Get-AuthenticodeSignature -LiteralPath $path
    if ($signature.Status -ne 'Valid' -or
        $signature.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation(,|$)') {
        throw 'Microsoft SDK executable signature validation failed.'
    }
}
if ($toolsToCheck -ne $destination) {
    # Publish only a fully extracted and signature-checked SDK directory.
    [IO.Directory]::Move($toolsToCheck, $destination)
}
Write-Output (Join-Path $destination 'bin/10.0.26100.0/x64/makeappx.exe')
Write-Output (Join-Path $destination 'bin/10.0.26100.0/x64/signtool.exe')
} finally {
    $bootstrapLock.Dispose()
}
