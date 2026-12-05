"""Collect only the native Qt plugins used by the offline Widgets application."""

from pathlib import PurePath

from PyInstaller.utils.hooks.qt import add_qt6_dependencies

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
allowed_plugins = {"qwindows.dll", "qjpeg.dll", "qico.dll", "qmodernwindowsstyle.dll"}
binaries = [
    item
    for item in binaries
    if "/plugins/" not in item[0].replace("\\", "/").lower()
    or PurePath(item[0]).name.lower() in allowed_plugins
]
