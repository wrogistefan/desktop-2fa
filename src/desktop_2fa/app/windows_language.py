"""Read Windows UI preferences without consulting regional formatting settings."""

import ctypes
import sys
from collections.abc import Callable
from ctypes import wintypes
from typing import cast


class LanguageDetectionError(RuntimeError):
    """Display-language preferences could not be read."""


def _query_languages(api: Callable[..., int]) -> tuple[str, ...]:
    for _ in range(3):
        count, size = wintypes.ULONG(), wintypes.ULONG()
        if not api(8, ctypes.byref(count), None, ctypes.byref(size)):
            break
        allocated = size.value
        if not 2 <= allocated <= 65536:
            break
        buffer = ctypes.create_unicode_buffer(allocated)
        if not api(8, ctypes.byref(count), buffer, ctypes.byref(size)):
            # Preferences can change between the sizing and data calls.
            continue
        if not 2 <= size.value <= allocated:
            break
        text = "".join(buffer[: size.value])
        if not text.endswith("\0\0"):
            break
        tags = tuple(text[:-2].split("\0")) if text[:-2] else ()
        if len(tags) != count.value or any(not tag for tag in tags):
            break
        return tags
    raise LanguageDetectionError("Windows display-language detection unavailable")


def windows_ui_languages() -> tuple[str, ...]:
    if sys.platform != "win32":
        return ()
    try:
        api = ctypes.WinDLL("kernel32", use_last_error=True).GetUserPreferredUILanguages
        api.argtypes = [
            wintypes.DWORD,
            ctypes.POINTER(wintypes.ULONG),
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.ULONG),
        ]
        api.restype = wintypes.BOOL
        return _query_languages(cast(Callable[..., int], api))
    except (OSError, AttributeError):
        raise LanguageDetectionError(
            "Windows display-language detection unavailable"
        ) from None
