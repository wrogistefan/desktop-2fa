"""Synthetic startup markers; no preferences, vaults or installed applications."""

import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from desktop_2fa.app.installation_guard import (
    InstallationBusy,
    WindowsMutexAPI,
    mutex_names,
    registration,
)


class MemoryMutexAPI:
    def __init__(self):
        self.handles = {}
        self.counter = 0
        self.fail_check = False

    def create(self, name):
        existed = name in self.handles.values()
        self.counter += 1
        self.handles[self.counter] = name
        return self.counter, existed

    def exists(self, name):
        if self.fail_check:
            raise OSError("SYNTHETIC inspection failure")
        return name in self.handles.values()

    def close(self, handle):
        del self.handles[handle]


@pytest.mark.parametrize("first_installer", [False, True])
def test_opposite_role_is_blocked_until_owner_exits(first_installer):
    api = MemoryMutexAPI()
    names = mutex_names("SYNTHETIC profile")
    with registration(api, names, installer=first_installer):
        with pytest.raises(InstallationBusy):
            with registration(api, names, installer=not first_installer):
                pytest.fail("Opposite role entered guarded section")
        assert len(api.handles) == 1
    assert not api.handles
    with registration(api, names, installer=not first_installer):
        assert len(api.handles) == 1


def test_multiple_apps_remain_allowed_but_multiple_installers_do_not():
    api = MemoryMutexAPI()
    names = mutex_names("SYNTHETIC profile")
    with registration(api, names), registration(api, names):
        assert len(api.handles) == 2
    with registration(api, names, installer=True):
        with pytest.raises(InstallationBusy):
            with registration(api, names, installer=True):
                pytest.fail("Overlapping installers admitted")
    assert not api.handles


def test_inspection_failure_releases_marker_and_fails_closed():
    api = MemoryMutexAPI()
    api.fail_check = True
    with pytest.raises(OSError, match="SYNTHETIC"):
        with registration(api, mutex_names("SYNTHETIC profile")):
            pytest.fail("Failed inspection admitted startup")
    assert not api.handles


def test_other_profile_does_not_block_installation():
    api = MemoryMutexAPI()
    with registration(api, mutex_names("SYNTHETIC other profile")):
        with registration(
            api, mutex_names("SYNTHETIC current profile"), installer=True
        ):
            assert len(api.handles) == 2


@pytest.mark.parametrize("first_installer", [False, True])
def test_opposite_start_during_check_cannot_enter(first_installer):
    names = mutex_names("SYNTHETIC interleaved profile")

    class InterleavedAPI(MemoryMutexAPI):
        interrupted = False

        def exists(self, name):
            if not self.interrupted:
                self.interrupted = True
                with pytest.raises(InstallationBusy):
                    with registration(self, names, installer=not first_installer):
                        pytest.fail("Interleaved startup entered guarded section")
            return super().exists(name)

    api = InterleavedAPI()
    with registration(api, names, installer=first_installer):
        assert api.interrupted
    assert not api.handles


def test_entry_point_blocks_before_loading_gui(monkeypatch):
    from contextlib import contextmanager

    from desktop_2fa.app import installation_guard, main

    notices = []

    @contextmanager
    def blocked():
        raise InstallationBusy("SYNTHETIC installation active")
        yield  # pragma: no cover

    monkeypatch.setattr(installation_guard, "application_guard", blocked)
    monkeypatch.setattr(
        installation_guard, "show_guard_error", lambda: notices.append(True)
    )
    monkeypatch.setattr(
        main, "_run_gui", lambda: pytest.fail("GUI loaded while blocked")
    )
    assert main.main() == 2
    assert notices == [True]


def test_entry_point_holds_registration_for_gui_lifetime(monkeypatch):
    from desktop_2fa.app import installation_guard, main

    api = MemoryMutexAPI()
    names = mutex_names("SYNTHETIC profile")
    monkeypatch.setattr(
        installation_guard, "application_guard", lambda: registration(api, names)
    )

    def run():
        assert api.exists(names[0])
        return 7

    monkeypatch.setattr(main, "_run_gui", run)
    assert main.main() == 7
    assert not api.handles


def test_gui_io_error_is_not_misreported_as_installation_error(monkeypatch):
    from desktop_2fa.app import installation_guard, main

    api = MemoryMutexAPI()
    monkeypatch.setattr(
        installation_guard,
        "application_guard",
        lambda: registration(api, mutex_names("SYNTHETIC")),
    )
    monkeypatch.setattr(
        installation_guard,
        "show_guard_error",
        lambda: pytest.fail("Unrelated GUI error masked"),
    )

    def fail():
        raise OSError("SYNTHETIC GUI failure")

    monkeypatch.setattr(main, "_run_gui", fail)
    with pytest.raises(OSError, match="SYNTHETIC GUI"):
        main.main()
    assert not api.handles


@pytest.mark.skipif(sys.platform != "win32", reason="Windows kernel object probe")
def test_native_markers_are_visible_to_an_independent_api_instance():
    names = mutex_names("SYNTHETIC " + uuid.uuid4().hex)
    first, second = WindowsMutexAPI(), WindowsMutexAPI()
    with registration(first, names):
        assert second.exists(names[0])
        with pytest.raises(InstallationBusy):
            with registration(second, names, installer=True):
                pytest.fail("Native installer ignored active app marker")
    assert not second.exists(names[0])
    with registration(second, names, installer=True):
        with pytest.raises(InstallationBusy):
            with registration(first, names):
                pytest.fail("Native app ignored installer marker")
    assert not first.exists(names[1])


@pytest.mark.skipif(sys.platform != "win32", reason="Windows/Inno integration probe")
def test_actual_inno_handshake_matches_python_unicode_identity(tmp_path):
    root = Path(__file__).resolve().parents[1]
    compiler = root / "build/tooling/InnoSetup/ISCC.exe"
    if not compiler.exists():
        pytest.skip("Optional local Inno Setup compiler is not installed")
    source = (root / "scripts/windows_installer.iss").read_text(encoding="utf-8")
    messages = source.split("[CustomMessages]\n")[1].split("[Code]\n")[0]
    code = source.split("[Code]\n")[1].split("function InitializeSetup()")[0]
    assert code.count("ExpandConstant('{localappdata}')") == 1
    identity = "SYNTHETIC profile Ł日本 " + uuid.uuid4().hex
    code = code.replace("ExpandConstant('{localappdata}')", "'" + identity + "'")
    probe = tmp_path / "probe.iss"
    probe.write_text(
        '#define DisplayName "SYNTHETIC probe"\n'
        "[Setup]\nAppName=SYNTHETIC probe\nAppVersion=0.0.0\n"
        "DefaultDirName={tmp}\\SYNTHETIC-unused\nCreateAppDir=no\n"
        "Uninstallable=no\nPrivilegesRequired=lowest\n"
        "[Languages]\n"
        + source.split("[Languages]\n")[1].split("[Tasks]\n")[0]
        + "[CustomMessages]\n"
        + messages
        + "[Code]\n"
        + code
        + "function InitializeSetup(): Boolean;\nvar Allowed: Boolean;\nbegin\n"
        "  Allowed := AcquireInstallationGuard();\n"
        "  if Allowed then SaveStringToFile(ExpandConstant('{src}\\probe-result.txt'), 'yes', False)\n"
        "  else SaveStringToFile(ExpandConstant('{src}\\probe-result.txt'), 'no', False);\n"
        "  if InstallationHandle <> 0 then NativeCloseHandle(InstallationHandle);\n"
        "  Result := False; { Probe NEVER installs anything. }\nend;\n",
        encoding="utf-8-sig",
    )
    subprocess.run(
        [
            str(compiler),
            "--quiet",
            "--no-compression",
            "--output-dir=" + str(tmp_path),
            "--output-filename=probe",
            str(probe),
        ],
        check=True,
        timeout=30,
    )

    def run_probe():
        subprocess.run(
            [
                str(tmp_path / "probe.exe"),
                "/VERYSILENT",
                "/SUPPRESSMSGBOXES",
                "/NORESTART",
            ],
            check=False,
            timeout=15,
        )
        return (tmp_path / "probe-result.txt").read_text()

    assert run_probe() == "yes"
    api = WindowsMutexAPI()
    names = mutex_names(identity)
    with registration(api, names):
        assert run_probe() == "no"
        assert not api.exists(names[1])
    with registration(api, names, installer=True):
        assert run_probe() == "no"
        assert api.exists(names[1])
    assert run_probe() == "yes"
