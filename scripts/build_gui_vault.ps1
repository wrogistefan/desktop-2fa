# Run from repository root with the approved GUI/build tools installed.
param(
    [ValidateSet('Vault', 'Accounts', 'AddAccount')]
    [string]$Preview = 'Vault'
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
& .venv/Scripts/python.exe scripts/compile_gui_translations.py
if ($LASTEXITCODE -ne 0) { throw 'Catalog compilation failed.' }
$previewName = "Desktop2FA-$Preview"
$previewSlug = if ($Preview -eq 'AddAccount') { 'add-account' } else { $Preview.ToLowerInvariant() }
$previewBuild = "build/gui-$previewSlug"
$previewDist = "dist/gui-$previewSlug"
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name $previewName --paths src --specpath $previewBuild `
    --workpath "$previewBuild/work" --distpath $previewDist `
    --add-data "src/desktop_2fa/app/translations/*.qm:desktop_2fa/app/translations" `
    --add-data "src/desktop_2fa/app/translations/*.ts:desktop_2fa/app/translations" `
    --exclude-module desktop_2fa.transfer --exclude-module desktop_2fa.ui_textual `
    --exclude-module desktop_2fa.cli --exclude-module PySide6.QtNetwork `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets `
    scripts/gui_shell.py
if ($LASTEXITCODE -ne 0) { throw 'Vault GUI build failed.' }
