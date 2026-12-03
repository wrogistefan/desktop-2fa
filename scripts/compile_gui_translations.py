"""Compile reviewed/versioned TS sources to bundled QM files; no network access."""

import subprocess
import sys
import sysconfig
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    tool = Path(sysconfig.get_path("scripts")) / (
        "pyside6-lrelease.exe" if sys.platform == "win32" else "pyside6-lrelease"
    )
    if not tool.is_file():
        raise SystemExit("Install the GUI extra to compile Qt catalogs")
    for language in ("en", "pl", "de", "it", "ja"):
        source = root / "src/desktop_2fa/app/translations" / f"{language}.ts"
        subprocess.run(
            [
                str(tool),
                "-nounfinished",
                str(source),
                "-qm",
                str(source.with_suffix(".qm")),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
