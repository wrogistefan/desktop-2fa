"""GUI language selection, independent of Qt, settings and vault state."""

import re
from collections.abc import Sequence
from typing import Literal, cast

Language = Literal["en", "pl", "de", "it", "ja"]
SUPPORTED_LANGUAGES: tuple[Language, ...] = ("en", "pl", "de", "it", "ja")
_LANGUAGE_TAG = re.compile(r"[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{1,8})*")


def resolve_language(
    preference: str = "auto", windows_languages: Sequence[str] = ()
) -> Language:
    """Use manual choice, first supported UI-language preference, then English.

    The caller supplies ordered Windows display-language preferences, not the
    regional formatting locale. This pure function does not read the OS or any
    user file. Regional/script subtags do not change the supported base language.
    Underscores are accepted for adapters that expose locale-style tags.
    """
    for language in SUPPORTED_LANGUAGES:
        if preference == language:
            return language
    if preference != "auto":
        raise ValueError("Unsupported GUI language preference")

    for language_tag in windows_languages:
        tag = language_tag.strip()
        if not _LANGUAGE_TAG.fullmatch(tag):
            continue
        base = re.split("[-_]", tag, maxsplit=1)[0].lower()
        if base in SUPPORTED_LANGUAGES:
            return cast(Language, base)
    return "en"
