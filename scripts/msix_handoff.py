"""Bundle verified Store/synthetic MSIX candidates for Python-free acceptance."""

import argparse
import json
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree.ElementTree import ParseError

from gui_windows_build import source_state
from manifest_xml import parse_manifest
from windows_msix import FOUNDATION, SDK_HASH, TEST_IDENTITY, sha256, validate_identity


def bundle(root: Path, store: Path, synthetic: Path) -> Path:
    state = source_state(root)
    if state["tracked_changes"]:
        raise ValueError("Handoff requires committed reviewed sources")
    files = {}
    builds = []
    for label, directory, test_identity in (
        ("store", store, False),
        ("synthetic", synthetic, True),
    ):
        provenance = json.loads(
            (directory / "provenance.json").read_text(encoding="utf-8")
        )
        if (
            not isinstance(provenance, dict)
            or not {"identity", "test_identity", "signed", "build", "files_sha256"}
            <= provenance.keys()
        ):
            raise ValueError("Missing candidate provenance fields")
        if (
            not isinstance(provenance["files_sha256"], dict)
            or not isinstance(provenance["build"], dict)
            or not {"version", *state} <= provenance["build"].keys()
        ):
            raise ValueError("Invalid candidate provenance structure")
        if (
            provenance["test_identity"] is not test_identity
            or provenance["signed"] is not False
        ):
            raise ValueError("Candidate identity/signing mode mismatch")
        package_names = [
            name for name in provenance["files_sha256"] if name.endswith(".msix")
        ]
        if len(package_names) != 1 or set(provenance["files_sha256"]) != {
            "AppxManifest.xml",
            "payload-manifest.json",
            *package_names,
        }:
            raise ValueError("Unexpected candidate file inventory")
        for name, digest in provenance["files_sha256"].items():
            if (
                not isinstance(name, str)
                or name in {".", ".."}
                or name.endswith((".", " "))
                or Path(name).name != name
                or any(char in name for char in "/\\:")
            ):
                raise ValueError("Unsafe candidate filename")
            if sha256(directory / name) != digest:
                raise ValueError("Candidate hash mismatch")
        expected = (
            TEST_IDENTITY
            if test_identity
            else json.loads(
                (root / "packaging/msix/store-identity.json").read_text(
                    encoding="utf-8"
                )
            )
        )
        if (
            validate_identity(provenance["identity"], test_only=test_identity)
            != expected
        ):
            raise ValueError("Candidate identity differs from reviewed mode identity")
        xml = (directory / "AppxManifest.xml").read_bytes()
        with zipfile.ZipFile(directory / package_names[0]) as package:
            if package.read("AppxManifest.xml") != xml:
                raise ValueError("Candidate and packaged manifest differ")
        identity = parse_manifest(xml).find(f"{{{FOUNDATION}}}Identity")
        if identity is None or any(
            identity.get(field) != expected[key]
            for field, key in (("Name", "name"), ("Publisher", "publisher"))
        ):
            raise ValueError("Packaged identity differs from reviewed mode identity")
        builds.append(provenance["build"])
        for name, digest in provenance["files_sha256"].items():
            if Path(name).name != name or any(char in name for char in "/\\:"):
                raise ValueError("Unsafe candidate filename")
            path = directory / name
            if sha256(path) != digest:
                raise ValueError("Candidate hash mismatch")
            files[f"{label}/{name}"] = path
        for name in ("provenance.json", "SHA256SUMS.txt"):
            files[f"{label}/{name}"] = directory / name
    if builds[0] != builds[1] or any(builds[0][key] != state[key] for key in state):
        raise ValueError("Candidates and handoff must share the same source identity")
    for name in (
        "scripts/bootstrap_msix_tools.ps1",
        "scripts/test_msix_installed.ps1",
        "scripts/msix_wack_report.ps1",
        "scripts/cleanup_msix_test.ps1",
        "pyproject.toml",
        "LICENSE",
        "NOTICE",
        "build/tooling/msix-download/sdk.nupkg",
    ):
        files[name] = root / name
    if sha256(files["build/tooling/msix-download/sdk.nupkg"]) != SDK_HASH:
        raise ValueError("SDK hash mismatch")
    # This is the standalone bundle's acceptance README, not the repository README.
    files["README.md"] = root / "packaging/msix/ACCEPTANCE.md"
    for name in ("synthetic-file.png", "synthetic-file.jpg", "synthetic-clipboard.png"):
        files[f"fixtures/{name}"] = root / "tests/fixtures/release/windows-v1" / name
    output = root / "dist/msix-handoff"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".handoff-", dir=output) as temporary:
        staging = Path(temporary)
        launcher = staging / "Run-Acceptance.ps1"
        synthetic_provenance = json.loads(
            (synthetic / "provenance.json").read_text(encoding="utf-8")
        )
        package_name = next(
            name
            for name in synthetic_provenance["files_sha256"]
            if name.endswith(".msix")
        )
        digest = synthetic_provenance["files_sha256"][package_name]
        quoted_package = package_name.replace("'", "''")
        launcher.write_text(
            "param([switch]$RunWack, [switch]$ManualAcceptance, [string]$WackPath)\n"
            "$ErrorActionPreference = 'Stop'\n"
            "Set-Location -LiteralPath $PSScriptRoot\n"
            "$wackOptions = @{}\n"
            "if ($WackPath) { $wackOptions.WackPath = $WackPath }\n"
            "& ./scripts/test_msix_installed.ps1 "
            f"-Package 'synthetic/{quoted_package}' -PackageSha256 '{digest}' "
            "-DisposableHost -RunWack:$RunWack -ManualAcceptance:$ManualAcceptance @wackOptions\n",
            encoding="utf-8",
        )
        files["Run-Acceptance.ps1"] = launcher
        archive = staging / f"Desktop2FA-{builds[0]['version']}-msix-acceptance.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
            hashes = {name: sha256(path) for name, path in sorted(files.items())}
            for name, path in sorted(files.items()):
                zipped.write(path, name)
            zipped.writestr(
                "HANDOFF.json",
                json.dumps(
                    {
                        "acceptance_only": True,
                        "release_ready": False,
                        "build": builds[0],
                        "files_sha256": hashes,
                    },
                    indent=2,
                ),
            )
            zipped.writestr(
                "SHA256SUMS.txt",
                "".join(f"{digest}  {name}\n" for name, digest in hashes.items()),
            )
        (staging / (archive.name + ".sha256")).write_text(
            f"{sha256(archive)}  {archive.name}\n", encoding="utf-8"
        )
        destination = output / staging.name.removeprefix(".")
        staging.rename(destination)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--synthetic", type=Path, required=True)
    args = parser.parse_args()
    try:
        output = bundle(Path(__file__).resolve().parents[1], args.store, args.synthetic)
    except (ValueError, OSError, zipfile.BadZipFile, ParseError) as error:
        print(f"MSIX handoff failed: {error}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
