"""Create a versioned candidate only from verified build and smoke evidence."""

import hashlib
import json
import os
import re
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidate(root: Path, manifest: dict, run: dict) -> Path:
    folder = root / "dist/windows"
    build = manifest["build"]
    version = build["version"]
    if (
        build["tracked_changes"] is not False
        or run["checkout_sha"] != build["source_commit"]
    ):
        raise ValueError("Candidate source revision mismatch or uncommitted inputs")
    # Version comes from project_version/verify in the CLI; reject path syntax too.
    if len(version.split(".")) != 3 or not all(
        p.isdecimal() for p in version.split(".")
    ):
        raise ValueError("Invalid candidate version")
    setup_name = f"Desktop2FA-{version}-win11-x64-setup.exe"
    evidence_path = folder / (setup_name + ".json")
    evidence = json.loads(evidence_path.read_text(encoding="utf-8-sig"))
    expected = {
        "compiler": "7.1.1",
        "compiler_sha256": sha256(root / "build/tooling/InnoSetup/ISCC.exe"),
        "installer_sha256": sha256(folder / setup_name),
        "payload_manifest_sha256": sha256(folder / "Desktop2FA-manifest.json"),
        "payload_source_commit": build["source_commit"],
        "installer_version": version,
        "product_version": version,
        "lifecycle_test_only": False,
        "installer_script_sha256": sha256(root / "scripts/windows_installer.iss"),
        "signed": False,
    }
    for key, value in expected.items():
        actual = evidence.get(key)
        # PowerShell Get-FileHash emits uppercase; hexadecimal case is not data.
        if key.endswith("_sha256") and isinstance(actual, str):
            actual = actual.lower()
        if actual != value:
            raise ValueError("Installer evidence mismatch: " + key)
    smoke_path = root / "build/windows-executable/smoke-report.json"
    smoke = json.loads(smoke_path.read_text(encoding="utf-8"))
    if (
        smoke.get("version") != version
        or smoke.get("languages") != 5
        or smoke.get("image_formats") != 2
        or smoke.get("installed_site_packages") is not False
        or any(
            smoke.get(key) is not True
            for key in (
                "synthetic_vault_roundtrip",
                "wrong_password_preserves_file",
                "locked_startup_and_manual_lock",
            )
        )
    ):
        raise ValueError("Packaged smoke evidence missing or unsuccessful")
    installed_path = root / "build/windows-installer/installed-smoke.json"
    installed = json.loads(installed_path.read_text(encoding="utf-8-sig"))
    if installed.get("version") != version or any(
        installed.get(key) is not True
        for key in (
            "installed_inventory",
            "exe_window",
            "running_app_guards",
            "same_version_repair",
            "uninstall_preserves_unknown_file",
        )
    ):
        raise ValueError("Installed smoke evidence missing or unsuccessful")
    files = {
        setup_name: folder / setup_name,
        evidence_path.name: evidence_path,
        "Desktop2FA-manifest.json": folder / "Desktop2FA-manifest.json",
        "smoke-report.json": smoke_path,
        "installed-smoke.json": installed_path,
    }
    inventory = manifest["files_sha256"]
    if not inventory or "Desktop2FA.exe" not in inventory:
        raise ValueError("Missing EXE inventory")
    for relative, expected_hash in inventory.items():
        path = PurePosixPath(relative)
        if (
            path.is_absolute()
            or path.as_posix() != relative
            or any(part in {".", ".."} for part in path.parts)
            or any(char in relative for char in "\\:\r\n")
        ):
            raise ValueError("Invalid candidate inventory path")
        source = folder / "Desktop2FA" / relative
        if not source.resolve().is_relative_to((folder / "Desktop2FA").resolve()):
            raise ValueError("Candidate inventory escapes payload")
        if sha256(source) != expected_hash:
            raise ValueError("Candidate payload changed after verification")
        files["Desktop2FA/" + relative] = source
    if any(not re.fullmatch(r"[0-9]+", run[key]) for key in ("run_id", "run_attempt")):
        raise ValueError("Invalid candidate run identity")
    candidates = folder / "candidates"
    candidates.mkdir(exist_ok=True)
    output_directory = candidates / f"{run['run_id']}-{run['run_attempt']}"
    if output_directory.exists():
        raise FileExistsError("Candidate attempt is already committed")
    archive_name = f"Desktop2FA-{version}-win11-x64-candidate.zip"
    # Publish an immutable directory, so ZIP and checksum become visible together.
    # A new attempt gets a separate directory; previous complete pairs survive.
    with tempfile.TemporaryDirectory(dir=candidates, prefix=".candidate-") as temporary:
        staging = Path(temporary)
        output = staging / archive_name
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, path in sorted(files.items()):
                archive.write(path, name)
            archive.writestr(
                "provenance.json",
                json.dumps(
                    {
                        "candidate_only": True,
                        "signed": False,
                        "build": build,
                        "ci": run,
                        "files_sha256": {
                            name: sha256(path) for name, path in sorted(files.items())
                        },
                    },
                    indent=2,
                ),
            )
        output.with_suffix(".zip.sha256").write_text(
            f"{sha256(output)}  {output.name}\n", encoding="utf-8"
        )
        staging.rename(output_directory)
    return output_directory / archive_name


def main() -> None:
    from gui_windows_build import verify

    root = Path(__file__).resolve().parents[1]
    event = json.loads(
        Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
    )
    run = {
        "checkout_sha": os.environ["GITHUB_SHA"],
        "repository": os.environ["GITHUB_REPOSITORY"],
        "run_id": os.environ["GITHUB_RUN_ID"],
        "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "event": os.environ["GITHUB_EVENT_NAME"],
        "pull_request_head_sha": event.get("pull_request", {})
        .get("head", {})
        .get("sha"),
        "runner_os": os.environ["RUNNER_OS"],
        "runner_image": os.environ.get("ImageVersion"),
    }
    output = candidate(root, verify(root), run)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
        stream.write(f"directory={output.parent.as_posix()}\n")
    print(output)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Windows candidate validation failed: {error}") from None
