"""GUI language policy: no Qt dependency, OS mutation or real user files."""

import pytest

from desktop_2fa.app.language import SUPPORTED_LANGUAGES, resolve_language


@pytest.mark.parametrize("language", SUPPORTED_LANGUAGES)
def test_manual_language_overrides_windows_preferences(language):
    assert resolve_language(language, ["fr-FR", "ja-JP", "en-US"]) == language


@pytest.mark.parametrize(
    ("preferences", "expected"),
    [
        (["en-GB"], "en"),
        (["pl-PL"], "pl"),
        (["de-AT"], "de"),
        (["it-CH"], "it"),
        (["ja-JP"], "ja"),
        (["PL-pl"], "pl"),
        ([" de_AT "], "de"),
        (["ja-Jpan-JP"], "ja"),
        (["fr-FR", "de-DE", "pl-PL"], "de"),
        (["ja-JP", "en-US"], "ja"),
        (["fr-FR", "es-ES"], "en"),
        ([], "en"),
        (["", " ", "ja--JP", "de-", "pl/PL", "it.???"], "en"),
        (["ja--JP", "de-DE"], "de"),
    ],
)
def test_automatic_language_uses_ordered_supported_windows_ui_languages(
    preferences, expected
):
    assert resolve_language("auto", preferences) == expected


@pytest.mark.parametrize("invalid", ["fr", "pl-PL", "", "AUTO", "unexpected"])
def test_invalid_manual_preference_is_explicit_and_does_not_echo_input(invalid):
    with pytest.raises(ValueError, match="^Unsupported GUI language preference$"):
        resolve_language(invalid, ["de-DE"])


def test_return_to_automatic_recomputes_language_without_retaining_manual_choice():
    assert resolve_language("it", ["ja-JP"]) == "it"
    assert resolve_language("auto", ["ja-JP"]) == "ja"
    assert resolve_language("auto", ["pl-PL"]) == "pl"


def test_default_is_english_when_no_windows_preferences_are_available():
    assert resolve_language() == "en"
