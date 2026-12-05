"""Per-user Windows startup/installer handshake; no vault or Qt access."""

from __future__ import annotations

import ctypes
import hashlib
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol


class InstallationBusy(RuntimeError):
    pass


class MutexAPI(Protocol):
    def create(self, name: str) -> tuple[int, bool]: ...
    def exists(self, name: str) -> bool: ...
    def close(self, handle: int) -> None: ...


def mutex_names(local_app_data: str) -> tuple[str, str]:
    identity = hashlib.sha256(local_app_data.encode("utf-8")).hexdigest()
    prefix = "Global\\Desktop2FA." + identity
    return prefix + ".Application", prefix + ".Installer"


class WindowsMutexAPI:
    def __init__(self) -> None:
        if sys.platform != "win32":
            raise OSError("Windows installation guard is unavailable")
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateMutexW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_wchar_p,
        ]
        self.kernel.CreateMutexW.restype = ctypes.c_void_p
        self.kernel.OpenMutexW.argtypes = [
            ctypes.c_uint32,
            ctypes.c_int,
            ctypes.c_wchar_p,
        ]
        self.kernel.OpenMutexW.restype = ctypes.c_void_p
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        self.kernel.CloseHandle.restype = ctypes.c_int

    def create(self, name: str) -> tuple[int, bool]:
        if sys.platform != "win32":
            raise OSError("Windows installation guard is unavailable")
        ctypes.set_last_error(0)
        handle = self.kernel.CreateMutexW(None, 0, name)
        error = ctypes.get_last_error()
        if not handle:
            raise OSError("Could not register installation guard")
        return int(handle), error == 183  # ERROR_ALREADY_EXISTS

    def exists(self, name: str) -> bool:
        if sys.platform != "win32":
            raise OSError("Windows installation guard is unavailable")
        ctypes.set_last_error(0)
        handle = self.kernel.OpenMutexW(0x00100000, 0, name)  # SYNCHRONIZE
        error = ctypes.get_last_error()
        if handle:
            self.close(int(handle))
            return True
        if error != 2:  # ERROR_FILE_NOT_FOUND; access errors must fail closed.
            raise OSError("Could not inspect installation guard")
        return False

    def close(self, handle: int) -> None:
        if sys.platform != "win32":
            raise OSError("Windows installation guard is unavailable")
        if not self.kernel.CloseHandle(handle):
            raise OSError("Could not close installation guard")


@contextmanager
def registration(
    api: MutexAPI, names: tuple[str, str], *, installer: bool = False
) -> Iterator[None]:
    application_name, installer_name = names
    own, other = (installer_name, application_name) if installer else names
    handle, existed = api.create(own)
    try:
        # Register BEFORE checking the other marker. Both sides cannot observe
        # absence: a simultaneous attempt may reject both, but never admit both.
        if (installer and existed) or api.exists(other):
            raise InstallationBusy("Installation or application already active")
        yield
    finally:
        api.close(handle)


@contextmanager
def application_guard() -> Iterator[None]:
    if sys.platform != "win32":
        yield
        return
    buffer = ctypes.create_unicode_buffer(32768)
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    folder = shell.SHGetFolderPathW
    folder.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_wchar_p,
    ]
    folder.restype = ctypes.c_long
    if folder(None, 0x001C, None, 0, buffer) != 0 or not buffer.value:
        raise OSError("Could not determine installation guard identity")
    with registration(WindowsMutexAPI(), mutex_names(buffer.value)):
        yield


def show_guard_error() -> None:
    """Fixed startup error before Qt/preferences can be loaded during removal."""
    if sys.platform != "win32":
        return
    messages = {
        0x15: "Nie można teraz uruchomić Desktop-2FA. Poczekaj na zakończenie instalacji lub usuwania i spróbuj ponownie.",
        0x07: "Desktop-2FA kann derzeit nicht gestartet werden. Warten Sie, bis die Installation oder Deinstallation abgeschlossen ist, und versuchen Sie es erneut.",
        0x10: "Impossibile avviare Desktop-2FA. Attendi il termine dell'installazione o della disinstallazione e riprova.",
        0x11: "Desktop-2FA を起動できません。インストールまたはアンインストールが完了してから、もう一度お試しください。",
    }
    fallback = "Desktop-2FA cannot start now. Wait for installation or removal to finish and try again."
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    language = int(kernel.GetUserDefaultUILanguage()) & 0x3FF
    user.MessageBoxW.argtypes = [
        ctypes.c_void_p,
        ctypes.c_wchar_p,
        ctypes.c_wchar_p,
        ctypes.c_uint32,
    ]
    user.MessageBoxW.restype = ctypes.c_int
    user.MessageBoxW(None, messages.get(language, fallback), "Desktop-2FA", 0x10)
