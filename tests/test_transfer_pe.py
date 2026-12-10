"""Synthetic negatives for the opt-in PE export inspector; never load a DLL."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

pefile = pytest.importorskip("pefile")

spec = importlib.util.spec_from_file_location(
    "transfer_pe_verifier", Path(__file__).parents[1] / "native/tools/verify.py"
)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


@pytest.mark.parametrize(
    "machine,flags,name,forwarder",
    [
        (0x14C, 0x2000, b"d2fa_create", None),
        (0x8664, 0, b"d2fa_create", None),
        (0x8664, 0x2000, None, None),
        (0x8664, 0x2000, b"d2fa_create", b"synthetic.redirect"),
        (0x8664, 0x2000, b"d2fa_\xff", None),
    ],
)
def test_pe_inspector_rejects_wrong_architecture_exe_ordinals_and_forwarders(
    monkeypatch, machine, flags, name, forwarder
):
    class Image:
        FILE_HEADER = SimpleNamespace(Machine=machine, Characteristics=flags)
        DIRECTORY_ENTRY_EXPORT = SimpleNamespace(
            symbols=[SimpleNamespace(name=name, forwarder=forwarder)]
        )

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def parse_data_directories(self, **kwargs):
            pass

    monkeypatch.setattr(pefile, "PE", lambda *args, **kwargs: Image())
    with pytest.raises(ValueError) as caught:
        verifier.inspect_windows_pe(Path("synthetic-not-loaded.dll"))
    assert type(caught.value) is ValueError


@pytest.mark.parametrize("present", [False, True])
def test_pe_export_directory_required_and_ascii_names_accepted(monkeypatch, present):
    class Image:
        FILE_HEADER = SimpleNamespace(Machine=0x8664, Characteristics=0x2000)

        def __enter__(self):
            if present:
                self.DIRECTORY_ENTRY_EXPORT = SimpleNamespace(
                    symbols=[SimpleNamespace(name=b"d2fa_create", forwarder=None)]
                )
            return self

        def __exit__(self, *args):
            pass

        def parse_data_directories(self, **kwargs):
            pass

    monkeypatch.setattr(pefile, "PE", lambda *args, **kwargs: Image())
    if present:
        assert verifier.inspect_windows_pe(Path("synthetic-not-loaded.dll")) == {
            "d2fa_create"
        }
    else:
        with pytest.raises(ValueError, match="Missing native export directory"):
            verifier.inspect_windows_pe(Path("synthetic-not-loaded.dll"))


def test_gui_build_does_not_search_for_native_input(monkeypatch):
    from tests.test_gui_windows_build import ROOT, build

    monkeypatch.delenv("D2FA_NATIVE_ARTIFACT", raising=False)
    assert build.transfer_artifact(ROOT) == {}
    monkeypatch.setenv("D2FA_NATIVE_ARTIFACT", "")
    with pytest.raises(ValueError, match="D2FA_NATIVE_ARTIFACT"):
        build.transfer_artifact(ROOT)
