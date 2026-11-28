"""Synthetic in-memory selection; no vault I/O or actual account data."""

import pytest

from desktop_2fa.transfer.protocol.codec import ErrorCode, ProtocolError
from desktop_2fa.ui_textual.transfer_source import Source, visible
from desktop_2fa.vault.models import TotpEntry


def entry(name="synthetic", **values):
    return TotpEntry(
        account_name=name,
        issuer="Synthetic",
        secret=values.pop("secret", "JBSWY3DPEHPK3PXP"),
        **values,
    )


def test_filter_keeps_original_identity_and_source_copy():
    entries = [entry("first"), entry("second", secret="MZXQ")]
    before = [item.model_dump() for item in entries]
    source = Source(entries)
    row = source.rows("second")[0]
    source.select(row.identity, True)
    entries[1].account_name = "edited outside source"
    offer = source.freeze()
    assert len(offer.accounts) == 1 and offer.accounts[0].account == "second"
    assert source.rows()[1].identity == row.identity
    source.clear()
    assert source.count == 0 and not source.selected
    assert entries[0].model_dump() == before[0]


@pytest.mark.parametrize(
    "values", [{"digits": 7}, {"period": 86401}, {"account_name": None}, {"secret": ""}]
)
def test_legacy_rows_stay_visible_unchanged_but_ineligible(values):
    original = entry()
    for key, value in values.items():
        setattr(original, key, value)
    before = original.model_dump()
    source = Source([original])
    assert source.rows()[0].issue is not None
    with pytest.raises(ProtocolError):
        source.select(0, True)
    assert original.model_dump() == before and source.count == 1


@pytest.mark.parametrize(
    "mark",
    [
        "\u200e",
        "\u200f",
        "\u202a",
        "\u202b",
        "\u202c",
        "\u2066",
        "\u2067",
        "\u2068",
        "\u2069",
        "\u200b",
        "\u2028",
        "\u2029",
    ],
)
def test_display_escapes_formatting_but_preserves_allowed_wire_names(mark):
    name = "synthetic" + mark + "name"
    source = Source([entry(name)])
    source.select(0, True)
    assert mark not in source.rows()[0].label
    assert f"\\u{ord(mark):04x}" in source.rows()[0].label
    assert source.freeze().accounts[0].account == name


@pytest.mark.parametrize("mark", ["\u202d", "\u202e", "\x00", "\n"])
def test_forbidden_controls_are_not_made_wire_eligible_by_display_escape(mark):
    source = Source([entry("synthetic" + mark)])
    assert source.rows()[0].issue == ErrorCode.INVALID_ACCOUNT
    assert mark not in visible(mark)


def test_temporary_append_and_preview_do_not_allocate_ids(monkeypatch):
    def unexpected(*args):
        pytest.fail("Validation/preview must not generate wire IDs")

    monkeypatch.setattr(
        "desktop_2fa.transfer.protocol.source.secrets.token_hex", unexpected
    )
    source = Source()
    source.append(entry())
    source.validate()
    assert source.selected == {0}
    with pytest.raises(ProtocolError):
        source.append(entry("different name"))
    assert source.count == 1
    source.remove(0)
    source.append(entry("replacement"))
    assert source.selected == {1}  # Removed identities are never reassigned.


def test_selection_limit_and_parameters_are_preserved():
    import base64

    entries = [
        entry(
            str(index),
            secret=base64.b32encode(bytes([index + 1])).decode(),
            algorithm="SHA512",
            digits=8,
            period=86400,
        )
        for index in range(51)
    ]
    source = Source(entries)
    for identity in range(50):
        source.select(identity, True)
    with pytest.raises(ProtocolError):
        source.select(50, True)
    offer = source.freeze()
    assert len(offer.accounts) == 50
    assert all(
        account.algorithm == "SHA512"
        and account.digits == 8
        and account.period == 86400
        for account in offer.accounts
    )
    assert "JBSWY3DPEHPK3PXP" not in repr(source) + repr(source.rows()[0])


def test_duplicate_selected_rows_report_failure_without_arbitrary_choice():
    source = Source([entry("duplicate"), entry("duplicate", secret="MZXQ")])
    source.select(0, True)
    source.select(1, True)
    with pytest.raises(ProtocolError):
        source.freeze()
    assert source.selected == {0, 1}


def test_literal_escape_cannot_impersonate_an_escaped_directional_mark():
    assert visible(r"\u2066") != visible("\u2066")
