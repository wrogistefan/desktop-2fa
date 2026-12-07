"""Detect Windows package identity without loading Qt or touching user data."""

import ctypes
import sys


def has_package_identity() -> bool:
    """Use the OS, not environment variables, to distinguish MSIX from Inno.

    Unexpected failures propagate so callers can avoid assigning an incompatible
    unpackaged identity when package detection is unavailable.
    """
    if sys.platform != "win32":
        return False
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    query = kernel.GetCurrentPackageFullName
    query.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_wchar_p]
    query.restype = ctypes.c_long
    length = ctypes.c_uint32(0)
    result = int(query(ctypes.byref(length), None))
    if result == 15700:  # APPMODEL_ERROR_NO_PACKAGE
        return False
    if result == 122 and length.value > 0:  # ERROR_INSUFFICIENT_BUFFER
        return True
    raise OSError("Could not determine Windows package identity")
