"""Compiler discovery must work in venv and regular Python installations."""

import pytest

from scripts import compile_gui_translations


@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_catalog_compiler_uses_interpreter_scripts_directory(
    tmp_path, monkeypatch, platform
):
    scripts = tmp_path / "scripts directory"
    scripts.mkdir()
    tool = scripts / (
        "pyside6-lrelease.exe" if platform == "win32" else "pyside6-lrelease"
    )
    tool.write_bytes(b"synthetic tool; never executed")
    # CI's ordinary Windows Python keeps python.exe outside Scripts.
    monkeypatch.setattr(
        compile_gui_translations.sys, "executable", str(tmp_path / "python.exe")
    )
    monkeypatch.setattr(compile_gui_translations.sys, "platform", platform)
    monkeypatch.setattr(
        compile_gui_translations.sysconfig, "get_path", lambda scheme: str(scripts)
    )
    calls = []
    monkeypatch.setattr(
        compile_gui_translations.subprocess,
        "run",
        lambda command, **kwargs: calls.append((command, kwargs)),
    )
    compile_gui_translations.main()
    assert len(calls) == 5
    assert {
        command[2].rsplit("/", 1)[-1].rsplit("\\", 1)[-1] for command, _ in calls
    } == {"en.ts", "pl.ts", "de.ts", "it.ts", "ja.ts"}
    for command, options in calls:
        assert command[0] == str(tool)
        assert options["check"] is True


def test_missing_compiler_is_explicit_without_searching_global_path(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        compile_gui_translations.sysconfig, "get_path", lambda scheme: str(tmp_path)
    )
    with pytest.raises(SystemExit, match="Install the GUI extra"):
        compile_gui_translations.main()
