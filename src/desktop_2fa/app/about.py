"""Local product metadata and offline license resources; no host inspection."""

from importlib.resources import files

from desktop_2fa import __version__

PRODUCT_NAME = "Desktop-2FA"
PRODUCT_VERSION = __version__
AUTHOR = "Łukasz Perek"
LICENSE_NAME = "Apache License 2.0"


class LegalTextUnavailable(RuntimeError):
    """Fixed error; never display raw resource errors or filesystem paths."""


def legal_text() -> str:
    try:
        resource = files("desktop_2fa.app").joinpath("legal")
        documents = []
        for name in ("LICENSE", "NOTICE"):
            with resource.joinpath(name).open("rb") as stream:
                data = stream.read(64 * 1024 + 1)
            if not data or len(data) > 64 * 1024:
                raise LegalTextUnavailable
            documents.append(name + "\n\n" + data.decode("utf-8"))
        return "\n\n".join(documents)
    except Exception:
        # Resource providers can raise import/loader errors beyond ordinary I/O.
        # Keep the GUI boundary fixed and path-free for every read failure.
        raise LegalTextUnavailable from None
