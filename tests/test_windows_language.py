"""Synthetic Win32 responses; never change the user's Windows language."""

import pytest

from desktop_2fa.app import windows_language
from desktop_2fa.app.windows_language import LanguageDetectionError, _query_languages


def fake_api(tags, *, fail_query=False, resize_once=False, malformed=False):
    text = "\0".join(tags) + "\0\0"
    reads = 0

    def api(flags, count, buffer, size):
        nonlocal reads
        assert flags == 8
        count._obj.value = len(tags)
        size._obj.value = len(text)
        if buffer is None:
            return not fail_query
        reads += 1
        if resize_once and reads == 1:
            return False
        buffer[: len(text)] = text
        if malformed:
            count._obj.value += 1
        return True

    return api


def test_windows_api_preserves_order_and_retries_changed_buffer():
    assert _query_languages(fake_api(["fr-FR", "ja-JP"], resize_once=True)) == (
        "fr-FR",
        "ja-JP",
    )


def test_empty_windows_preference_list_is_explicit():
    assert _query_languages(fake_api([])) == ()


@pytest.mark.parametrize("options", [{"fail_query": True}, {"malformed": True}])
def test_windows_api_failure_has_fixed_diagnostic(options):
    with pytest.raises(
        LanguageDetectionError, match="^Windows display-language detection unavailable$"
    ):
        _query_languages(fake_api(["synthetic-private-tag"], **options))


def test_unbounded_windows_buffer_is_rejected():
    def api(flags, count, buffer, size):
        size._obj.value = 65537
        return True

    with pytest.raises(LanguageDetectionError):
        _query_languages(api)


def test_continuously_changing_buffer_is_bounded():
    calls = []

    def api(flags, count, buffer, size):
        calls.append(True)
        size._obj.value = 20
        return buffer is None

    with pytest.raises(LanguageDetectionError):
        _query_languages(api)
    assert len(calls) == 6


def test_non_windows_host_does_not_load_win32(monkeypatch):
    monkeypatch.setattr(windows_language.sys, "platform", "linux")
    assert windows_language.windows_ui_languages() == ()
