# Build with scripts/build_gui_windows.ps1; Windows x64 only.
from pathlib import Path
import sys

from PyInstaller.utils.hooks import copy_metadata

# PyInstaller defines SPECPATH as the directory containing this spec (scripts/).
root = Path(SPECPATH).parent
sys.path.insert(0, str(root / "scripts"))
from gui_windows_build import RUNTIME_DISTRIBUTIONS, prepare, keep_qt_data, transfer_artifact
from runtime_legal import source_files

work = root / "build/windows-executable"
prepare(root, work)
native = transfer_artifact(root)
datas = [(source, str(Path(relative).parent)) for source, relative in native.items() if not source.endswith(".dll")]
binaries = [(source, str(Path(relative).parent)) for source, relative in native.items() if source.endswith(".dll")]
for distribution in RUNTIME_DISTRIBUTIONS:
    datas += copy_metadata(distribution, recursive=True)
for suffix in ("ts", "qm"):
    datas.append((str(root / f"src/desktop_2fa/app/translations/*.{suffix}"), "desktop_2fa/app/translations"))
for name in ("LICENSE", "NOTICE"):
    datas.append((str(root / name), "desktop_2fa/app/legal"))
datas.append((str(root / "packaging/legal/runtime"), "desktop_2fa/app/legal/third-party"))
for source_archive in source_files(root):
    datas.append((str(source_archive), "desktop_2fa/app/legal/third-party/sources"))
datas.append((str(work / "BUILD-INFO.json"), "."))
icon = root / "src/desktop_2fa/app/resources/desktop2fa.ico"
datas.append((str(icon), "desktop_2fa/app/resources"))

analysis = Analysis(
    [str(root / "scripts/gui_shell.py")],
    pathex=[str(root / "src")],
    datas=datas,
    binaries=binaries,
    hookspath=[str(work / "hooks")],
    excludes=["desktop_2fa.ui_textual", "desktop_2fa.cli",
              "textual", "mypy", "pydantic.mypy", "pydantic.v1.mypy",
              "pytest", "black", "ruff", "PyInstaller", "rich", "pygments",
              "markdown_it", "linkify_it", "PySide6.QtNetwork",
              "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf",
              "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets"],
    noarchive=False,
)
analysis.datas = [item for item in analysis.datas if keep_qt_data(item[0])]
pyz = PYZ(analysis.pure)
exe = EXE(pyz, analysis.scripts, [], exclude_binaries=True, name="Desktop2FA",
          console=False, debug=False, strip=False, upx=False,
          version=str(work / "version-info.txt"), icon=str(icon),
          manifest=str(root / "scripts/gui_windows.manifest"))
collection = COLLECT(exe, analysis.binaries, analysis.datas, strip=False,
                     upx=False, name="Desktop2FA")
