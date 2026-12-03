# Run from repository root with the approved GUI/build tools installed.
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
& .venv/Scripts/python.exe scripts/compile_gui_translations.py
if ($LASTEXITCODE -ne 0) { throw 'Catalog compilation failed.' }
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name Desktop2FA-Vault --paths src --specpath build/gui-vault `
    --workpath build/gui-vault/work --distpath dist/gui-vault `
    --collect-data desktop_2fa.app.translations `
    --exclude-module desktop_2fa.transfer --exclude-module desktop_2fa.ui_textual `
    --exclude-module desktop_2fa.cli --exclude-module PySide6.QtNetwork `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets `
    scripts/gui_shell.py
if ($LASTEXITCODE -ne 0) { throw 'Vault GUI build failed.' }
