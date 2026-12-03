# Run from repository root with the approved GUI/build tools installed.
param(
    [ValidateSet('Vault', 'Accounts')]
    [string]$Preview = 'Vault'
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
& .venv/Scripts/python.exe scripts/compile_gui_translations.py
if ($LASTEXITCODE -ne 0) { throw 'Catalog compilation failed.' }
$previewName = "Desktop2FA-$Preview"
$previewBuild = "build/gui-$($Preview.ToLowerInvariant())"
$previewDist = "dist/gui-$($Preview.ToLowerInvariant())"
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name $previewName --paths src --specpath $previewBuild `
    --workpath "$previewBuild/work" --distpath $previewDist `
    --collect-data desktop_2fa.app.translations `
    --exclude-module desktop_2fa.transfer --exclude-module desktop_2fa.ui_textual `
    --exclude-module desktop_2fa.cli --exclude-module PySide6.QtNetwork `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets `
    scripts/gui_shell.py
if ($LASTEXITCODE -ne 0) { throw 'Vault GUI build failed.' }
