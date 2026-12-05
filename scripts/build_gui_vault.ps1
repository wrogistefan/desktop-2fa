# Run from repository root with the approved GUI/build tools installed.
param(
    [ValidateSet('Vault', 'Accounts', 'AddAccount', 'EditAccount', 'QrImport', 'Backups', 'Settings', 'SessionErrors')]
    [string]$Preview = 'Vault'
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
& .venv/Scripts/python.exe scripts/compile_gui_translations.py
if ($LASTEXITCODE -ne 0) { throw 'Catalog compilation failed.' }
$catalogDirectory = (Resolve-Path -LiteralPath 'src/desktop_2fa/app/translations').Path
$legalDirectory = (Resolve-Path -LiteralPath 'src/desktop_2fa/app/legal').Path
$iconPath = (Resolve-Path -LiteralPath 'src/desktop_2fa/app/resources/desktop2fa.ico').Path
$previewName = "Desktop2FA-$Preview"
$previewSlug = if ($Preview -eq 'SessionErrors') { 'session-errors' } elseif ($Preview -eq 'Backups') { 'backups' } elseif ($Preview -eq 'QrImport') { 'qr-import' } elseif ($Preview -eq 'AddAccount') { 'add-account' } elseif ($Preview -eq 'EditAccount') { 'edit-account' } else { $Preview.ToLowerInvariant() }
$previewBuild = "build/gui-$previewSlug"
$previewDist = "dist/gui-$previewSlug"
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name $previewName --paths src --specpath $previewBuild `
    --icon $iconPath --add-data "${iconPath}:desktop_2fa/app/resources" `
    --workpath "$previewBuild/work" --distpath $previewDist `
    --add-data "$catalogDirectory/*.qm:desktop_2fa/app/translations" `
    --add-data "$catalogDirectory/*.ts:desktop_2fa/app/translations" `
    --add-data "$legalDirectory/LICENSE:desktop_2fa/app/legal" `
    --add-data "$legalDirectory/NOTICE:desktop_2fa/app/legal" `
    --copy-metadata zxing-cpp `
    --exclude-module desktop_2fa.transfer --exclude-module desktop_2fa.ui_textual `
    --exclude-module desktop_2fa.cli --exclude-module PySide6.QtNetwork `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets `
    scripts/gui_shell.py
if ($LASTEXITCODE -ne 0) { throw 'Vault GUI build failed.' }
