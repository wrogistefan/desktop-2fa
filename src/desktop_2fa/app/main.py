"""Optional desktop entry point; importing this module does not load Qt."""


def main() -> int:
    import sys

    try:
        from PySide6.QtWidgets import QApplication
    except ModuleNotFoundError as error:
        if error.name is None or not error.name.startswith("PySide6"):
            raise
        print("Desktop GUI requires the 'gui' installation extra.", file=sys.stderr)
        return 1

    from .branding import application_icon, set_windows_app_identity
    from .config import GuiPreferences, GuiPreferencesError
    from .localization import Localization, TranslationError
    from .vault_window import VaultWindow

    set_windows_app_identity()
    app = QApplication(sys.argv)
    app.setWindowIcon(application_icon())
    localization = Localization(app, GuiPreferences())
    startup_error = False
    try:
        localization.restore()
    except (GuiPreferencesError, TranslationError, OSError):
        startup_error = True
    window = VaultWindow(localization)
    if startup_error:
        window.navigate(2)
        window.set_notice("Could not read language preference.")
    window.show()
    try:
        return app.exec()
    finally:
        localization.close()
