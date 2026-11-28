"""Load only the installation's private native component, on explicit request."""

import sys
from pathlib import Path

from .native import NativeError, NativeLibrary


def load_installed() -> NativeLibrary:
    """No PATH/environment/build-directory search, download, compile or fallback.

    Platform distribution/installed-artifact verification is tracked in T07.
    Source/pure-Python installations without this component remain usable for
    ordinary vault/TOTP operations and fail closed when transfer is requested.
    """
    filename = {
        "win32": "d2fa_transfer.dll",
        "darwin": "libd2fa_transfer.dylib",
        "linux": "libd2fa_transfer.so",
    }.get(sys.platform)
    if filename is None:
        raise NativeError("Native transfer library unavailable")
    path = Path(__file__).resolve().parent / "_native" / filename
    if path.parent.is_symlink() or path.is_symlink():
        raise NativeError("Native transfer library unavailable")
    return NativeLibrary(path)


async def load_installed_async() -> NativeLibrary:
    # Joining cancellation prevents a library-load worker being abandoned during
    # screen teardown. No native session handle is created by loading alone.
    from .pairing import _worker

    return await _worker(load_installed)
