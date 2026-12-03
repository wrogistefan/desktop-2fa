# Run from repository root with the approved GUI/build tools installed.
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
& .venv/Scripts/python.exe scripts/compile_gui_translations.py
if ($LASTEXITCODE -ne 0) { throw 'Catalog compilation failed.' }
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name Desktop2FA-Languages --paths src --specpath build/gui-languages `
    --workpath build/gui-languages/work --distpath dist/gui-languages `
    --collect-data desktop_2fa.app.translations `
    --exclude-module desktop_2fa.transfer --exclude-module desktop_2fa.ui_textual `
    --exclude-module desktop_2fa.cli --exclude-module PySide6.QtNetwork `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets `
    scripts/gui_language_preview.py
if ($LASTEXITCODE -ne 0) { throw 'Language preview build failed.' }
