param(
    [Parameter(Mandatory = $true, ParameterSetName = 'Store')][string]$IdentityFile,
    [Parameter(Mandatory = $true, ParameterSetName = 'Test')][switch]$TestIdentity
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) { throw 'Run from repository root.' }
& "$PSScriptRoot/../../scripts/bootstrap_msix_tools.ps1"
if ($TestIdentity) {
    & .venv/Scripts/python.exe scripts/windows_msix.py --test-identity
} else {
    & .venv/Scripts/python.exe scripts/windows_msix.py --identity $IdentityFile
}
if ($LASTEXITCODE -ne 0) { throw 'MSIX build failed.' }
