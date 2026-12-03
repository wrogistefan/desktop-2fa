# Run from repository root after installing scripts/gui-spike-requirements.txt.
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath 'pyproject.toml')) {
    throw 'Run this script from the repository root.'
}
& .venv/Scripts/python.exe -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name Desktop2FA-Spike --paths src --specpath build/gui-spike `
    --workpath build/gui-spike/work --distpath dist/gui-spike `
    --exclude-module desktop_2fa.transfer --exclude-module desktop_2fa.ui_textual `
    --exclude-module desktop_2fa.cli --exclude-module PySide6.QtNetwork `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets `
    scripts/gui_spike.py
if ($LASTEXITCODE -ne 0) { throw 'GUI spike build failed.' }
