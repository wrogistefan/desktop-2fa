"""Scope selection must never silently omit required validation."""

import pytest

from scripts.ci_scope import select_scope, validate_selected_gate, validation_matrix


@pytest.mark.parametrize(
    "paths, expected",
    [
        (["README.md", "docs/design/gui-foundation.html"], "docs"),
        (["src/desktop_2fa/app/window.py", "CHANGELOG.md"], "gui"),
        (["tests/test_gui_shell.py", "tests/test_windows_language.py"], "gui"),
        (["scripts/compile_gui_translations.py"], "gui"),
        (["src/desktop_2fa/vault/durability.py", "README.md"], "full"),
        (["src/desktop_2fa/app/window.py", "src/desktop_2fa/totp.py"], "full"),
        (["pyproject.toml"], "full"),
        (["docs/example.py"], "full"),
        ([".github/workflows/ci.yml"], "full"),
        (["unknown.file"], "full"),
        (["src/desktop_2fa/app/help.md"], "gui"),
        (["src/desktop_2fa/app/README.md"], "gui"),
        (["tests/fixtures/vaults/README.md"], "docs"),
        (["tests/fixtures/input.md"], "full"),
        (["src/desktop_2fa/resources/help.rst"], "full"),
        ([".github/README.md"], "full"),
        (["docs/user_manual.md"], "docs"),
        ([], "full"),
    ],
)
def test_scope(paths: list[str], expected: str) -> None:
    assert select_scope(paths) == expected


def test_release_always_requires_full_validation() -> None:
    assert select_scope(["README.md"], release=True) == "full"


def graph(scope: str) -> dict:
    results = {"changes": {"result": "success"}, "docs": {"result": "success"}}
    for job in ("quality", "tests", "package", "cli-minimum", "gui", "windows-release"):
        required = scope == "full" or (
            scope == "gui" and job in {"quality", "gui", "windows-release"}
        )
        results[job] = {"result": "success" if required else "skipped"}
    return results


@pytest.mark.parametrize("scope", ["docs", "gui", "full"])
def test_only_complete_selected_graph_is_accepted(scope: str) -> None:
    validate_selected_gate(graph(scope), scope)
    for job in graph(scope):
        for status in ("failure", "cancelled", "pending", "skipped", "success"):
            needs = graph(scope)
            if needs[job]["result"] == status:
                continue
            needs[job]["result"] = status
            with pytest.raises(ValueError):
                validate_selected_gate(needs, scope)
        needs = graph(scope)
        del needs[job]
        with pytest.raises(ValueError):
            validate_selected_gate(needs, scope)


@pytest.mark.parametrize("scope", ["docs", "gui", "", "unknown"])
def test_release_cannot_use_reduced_or_invalid_plan(scope: str) -> None:
    with pytest.raises(ValueError):
        validate_selected_gate(graph(scope), scope, release=True)


@pytest.mark.parametrize("release", [False, True])
def test_selector_reads_git_diff_and_emits_plan(tmp_path, monkeypatch, release):
    import json
    import subprocess

    from scripts.ci_scope import main

    event = tmp_path / "event.json"
    event.write_text(json.dumps({"before": "a" * 40}))
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_SHA", "b" * 40)
    monkeypatch.setenv("GITHUB_REF_TYPE", "tag" if release else "branch")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.delenv("NEEDS_JSON", raising=False)
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=b"README.md\0")

    monkeypatch.setattr(subprocess, "run", run)
    main()
    lines = output.read_text().splitlines()
    assert lines[0] == ("scope=full" if release else "scope=docs")
    assert json.loads(lines[1].removeprefix("test_matrix=")) == validation_matrix(
        pull_request=not release
    )
    assert bool(calls) is not release
    if calls:
        assert "--no-renames" in calls[0]


def test_unavailable_diff_falls_back_to_full(tmp_path, monkeypatch):
    import json
    import subprocess

    from scripts.ci_scope import main

    event = tmp_path / "event.json"
    event.write_text(json.dumps({"before": "a" * 40}))
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_SHA", "b" * 40)
    monkeypatch.setenv("GITHUB_REF_TYPE", "branch")
    monkeypatch.delenv("NEEDS_JSON", raising=False)

    def run(command, **kwargs):
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(subprocess, "run", run)
    main()
    assert output.read_text().splitlines()[0] == "scope=full"


def test_gate_error_identifies_all_divergent_jobs() -> None:
    needs = graph("gui")
    needs["gui"]["result"] = "failure"
    del needs["quality"]
    needs["unexpected"] = {"result": "success"}
    with pytest.raises(ValueError) as error:
        validate_selected_gate(needs, "gui")
    message = str(error.value)
    assert "gui: expected success, got failure" in message
    assert "quality: expected success, got missing" in message
    assert "unexpected: unexpected job" in message


@pytest.mark.parametrize("pull_request, count", [(True, 7), (False, 9)])
def test_validation_matrix_preserves_release_and_primary_platforms(pull_request, count):
    combinations = validation_matrix(pull_request=pull_request)["include"]
    assert len(combinations) == count
    assert len({(item["os"], item["python"]) for item in combinations}) == count
    for os_name in ("windows-latest", "ubuntu-latest"):
        assert {item["python"] for item in combinations if item["os"] == os_name} == {
            "3.11",
            "3.12",
            "3.13",
        }
    assert {
        item["python"] for item in combinations if item["os"] == "macos-latest"
    } == ({"3.11"} if pull_request else {"3.11", "3.12", "3.13"})
