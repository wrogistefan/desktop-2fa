# Repeatable onedir build; final installer/release pipeline are separate issues.
param([string]$NativeArtifact)
$ErrorActionPreference = 'Stop'
if ($NativeArtifact) {
    $env:D2FA_NATIVE_ARTIFACT = (Resolve-Path -LiteralPath $NativeArtifact).Path
}
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
& .venv/Scripts/python.exe scripts/gui_windows_build.py invalidate
if ($LASTEXITCODE -ne 0) { throw 'Could not invalidate previous artifact manifest.' }
& .venv/Scripts/python.exe scripts/runtime_legal.py --fetch
if ($LASTEXITCODE -ne 0) { throw 'Runtime legal materials/source preparation failed.' }
& .venv/Scripts/python.exe scripts/compile_gui_translations.py
if ($LASTEXITCODE -ne 0) { throw 'Catalog compilation failed.' }
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean `
    --workpath build/windows-executable/work --distpath dist/windows `
    scripts/gui_windows.spec
if ($LASTEXITCODE -ne 0) { throw 'Windows executable build failed.' }
& .venv/Scripts/python.exe scripts/gui_windows_build.py verify
if ($LASTEXITCODE -ne 0) { throw 'Windows artifact verification failed.' }
