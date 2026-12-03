"""Clipboard utilities for the Desktop 2FA GUI application."""


def copy_code(code: str) -> bool:
    """Call in a worker. Do not log inputs or expose platform error details."""
    try:
        import pyperclip

        pyperclip.copy(code)
    except Exception:
        return False
    return True
