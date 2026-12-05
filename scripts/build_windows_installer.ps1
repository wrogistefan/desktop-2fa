param(
    [Parameter(Mandatory = $true)][string]$Compiler,
    [ValidateSet(0, 1, 2)][int]$LifecycleTestRevision = 0
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
New-Item -ItemType Directory -Force -Path 'build' | Out-Null
# Hold the lock through preparation, compilation and evidence publication.
# An overlapping supported build fails before it can touch shared staging.
$buildLock = [IO.File]::Open(
    (Join-Path (Get-Location) 'build/windows-installer.lock'),
    [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None
)
try {
$outputPattern = 'Desktop2FA-*-win11-x64-setup.exe'
if ($LifecycleTestRevision -ne 0) {
    $outputPattern = 'Desktop2FA-LIFECYCLE-TEST-*.' + $LifecycleTestRevision + '.exe'
}
if (Test-Path -LiteralPath 'dist/windows') {
    foreach ($pattern in @($outputPattern, ($outputPattern + '.json'))) {
        foreach ($previous in @(Get-ChildItem -LiteralPath 'dist/windows' -Filter $pattern -File)) {
            Remove-Item -LiteralPath $previous.FullName
        }
    }
}
if (-not (Test-Path -LiteralPath $Compiler -PathType Leaf)) {
    throw 'Specify the installed Inno Setup ISCC.exe path with -Compiler.'
}
$compilerVersion = (& $Compiler --version 2>&1 | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $compilerVersion -ne '7.1.1') {
    throw 'This build requires Inno Setup 7.1.1.'
}
if (-not (Test-Path -LiteralPath '.venv/Scripts/python.exe' -PathType Leaf)) {
    throw 'Virtual environment not found at .venv/Scripts/python.exe. Follow docs/development.md before building.'
}
& .venv/Scripts/python.exe scripts/windows_installer.py
if ($LASTEXITCODE -ne 0) { throw 'Installer payload preparation failed.' }
$payloadManifest = Get-Content -Raw build/windows-installer/payload-manifest.json | ConvertFrom-Json
$installerPath = 'dist/windows/Desktop2FA-' + $payloadManifest.build.version + '-win11-x64-setup.exe'
$installerVersion = $payloadManifest.build.version
$compilerArguments = @('--quiet')
if ($LifecycleTestRevision -ne 0) {
    $installerVersion += '.' + $LifecycleTestRevision
    $installerPath = 'dist/windows/Desktop2FA-LIFECYCLE-TEST-' + $installerVersion + '.exe'
    $compilerArguments += ('--define=LifecycleTestRevision=' + $LifecycleTestRevision)
}
$evidencePath = $installerPath + '.json'
foreach ($previousOutput in @($installerPath, $evidencePath)) {
    if (Test-Path -LiteralPath $previousOutput) {
        Remove-Item -LiteralPath $previousOutput -Force
    }
}
& $Compiler @compilerArguments scripts/windows_installer.iss
if ($LASTEXITCODE -ne 0) { throw 'Installer compilation failed.' }
$evidence = [ordered]@{
    compiler = $compilerVersion
    compiler_sha256 = (Get-FileHash -LiteralPath $Compiler -Algorithm SHA256).Hash
    installer_sha256 = (Get-FileHash -LiteralPath $installerPath -Algorithm SHA256).Hash
    payload_manifest_sha256 = (Get-FileHash -LiteralPath 'build/windows-installer/payload-manifest.json' -Algorithm SHA256).Hash
    payload_source_commit = $payloadManifest.build.source_commit
    installer_version = $installerVersion
    product_version = $payloadManifest.build.version
    lifecycle_test_only = ($LifecycleTestRevision -ne 0)
    installer_script_sha256 = (Get-FileHash -LiteralPath 'scripts/windows_installer.iss' -Algorithm SHA256).Hash
    signed = $false
}
$evidence | ConvertTo-Json | Set-Content -LiteralPath $evidencePath -Encoding UTF8
Write-Output $installerPath
} finally {
    $buildLock.Dispose()
}
