param(
    [Parameter(Mandatory = $true, ParameterSetName = 'Store')][string]$IdentityFile,
    [Parameter(Mandatory = $true, ParameterSetName = 'Test')][switch]$TestIdentity
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) { throw 'Run from repository root.' }
& "$PSScriptRoot/../../scripts/bootstrap_msix_tools.ps1"
Write-Output 'MSIX phase: verify identity, tools and payload; stage; validate and pack.'
if ($TestIdentity) {
    & .venv/Scripts/python.exe scripts/windows_msix.py --test-identity
} else {
    & .venv/Scripts/python.exe scripts/windows_msix.py --identity $IdentityFile
}
if ($LASTEXITCODE -ne 0) { throw 'MSIX packaging failed; see validation/tool output above.' }
