"""Select validation conservatively; unknown files always require full CI."""

import json
import os
import subprocess
from pathlib import Path


def select_scope(paths: list[str], *, release: bool = False) -> str:
    if release or not paths:
        return "full"
    scopes = set()
    for name in paths:
        path = Path(name)
        # Runtime Markdown assets must follow their code's validation scope.
        # Conventional README files outside the GUI remain documentation.
        documentation_location = (
            path.parent == Path(".")
            or name.startswith("docs/")
            or (
                path.name.lower() in {"readme.md", "readme.rst"}
                and not name.startswith(("src/desktop_2fa/app/", ".github/"))
            )
        )
        if (path.suffix.lower() in {".md", ".rst"} and documentation_location) or (
            name.startswith("docs/")
            and path.suffix.lower() in {".html", ".css", ".png", ".jpg", ".svg"}
        ):
            scopes.add("docs")
        elif (
            name.startswith("src/desktop_2fa/app/")
            or (name.startswith("tests/test_gui") and name.endswith(".py"))
            or name == "tests/test_windows_language.py"
            or (name.startswith("scripts/") and "gui" in path.name)
        ):
            scopes.add("gui")
        else:
            return "full"
    return "gui" if "gui" in scopes else "docs"


def validation_matrix(*, pull_request: bool) -> dict[str, list[dict[str, str]]]:
    """Keep every declared combination for main/tags; PRs use minimum macOS."""
    return {
        "include": [
            {"os": os_name, "python": version}
            for os_name in ("ubuntu-latest", "macos-latest", "windows-latest")
            for version in ("3.11", "3.12", "3.13")
            if not (pull_request and os_name == "macos-latest" and version != "3.11")
        ]
    }


def validate_selected_gate(needs: dict, scope: str, *, release: bool = False) -> None:
    if scope not in {"docs", "gui", "full"} or (release and scope != "full"):
        raise ValueError("Invalid validation scope")
    expected = {"changes": "success", "docs": "success"}
    for job in ("quality", "tests", "package", "cli-minimum", "gui", "windows-release"):
        required = (scope == "full") or (
            scope == "gui" and job in {"quality", "gui", "windows-release"}
        )
        expected[job] = "success" if required else "skipped"
    problems = []
    for name, result in expected.items():
        actual = needs.get(name, {}).get("result", "missing")
        if actual != result:
            problems.append(f"{name}: expected {result}, got {actual}")
    for name in sorted(set(needs) - set(expected)):
        problems.append(f"{name}: unexpected job")
    if problems:
        raise ValueError(
            f"Validation results do not match the {scope} CI plan: "
            + "; ".join(problems)
        )


def main() -> None:
    release = os.getenv("GITHUB_REF_TYPE") == "tag"
    if os.getenv("NEEDS_JSON"):
        needs = json.loads(os.environ["NEEDS_JSON"])
        scope = needs.get("changes", {}).get("outputs", {}).get("scope", "")
        validate_selected_gate(needs, scope, release=release)
        return
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    base = event.get("pull_request", {}).get("base", {}).get("sha") or event.get(
        "before"
    )
    head = (
        event.get("pull_request", {}).get("head", {}).get("sha")
        or os.environ["GITHUB_SHA"]
    )
    scope = "full"
    if base and set(base) != {"0"} and not release:
        try:
            # No rename detection: both the deleted and added paths must be classified.
            result = subprocess.run(
                ["git", "diff", "--no-renames", "--name-only", "-z", base, head, "--"],
                check=True,
                capture_output=True,
            )
            paths = result.stdout.decode("utf-8").rstrip("\0").split("\0")
            scope = select_scope(paths)
        except (subprocess.CalledProcessError, UnicodeDecodeError):
            scope = "full"
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:
        stream.write(f"scope={scope}\n")
        matrix = validation_matrix(
            pull_request=os.getenv("GITHUB_EVENT_NAME") == "pull_request"
            and not release
        )
        stream.write(f"test_matrix={json.dumps(matrix)}\n")
    print(f"Validation scope: {scope}")


if __name__ == "__main__":
    main()
