"""Approved offline desktop icon and stable Windows taskbar identity."""

import sys
from importlib.resources import files

from PySide6.QtGui import QIcon


def application_icon() -> QIcon:
    return QIcon(str(files("desktop_2fa.app").joinpath("resources/desktop2fa.ico")))


def set_windows_app_identity() -> None:
    if sys.platform != "win32":
        return
    import ctypes

    from .package_identity import has_package_identity

    try:
        # Packaged apps must retain the Windows-assigned PFN!ApplicationId.
        # On detection failure, leave the shell identity alone as well.
        if has_package_identity():
            return
        # Stable for the unpackaged/Inno channel; no file association.
        setter = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        setter.argtypes = [ctypes.c_wchar_p]
        setter.restype = ctypes.c_long
        setter("Desktop2FA.Desktop")
    except (AttributeError, OSError):
        # A shell identity failure must not stop offline vault access.
        pass
