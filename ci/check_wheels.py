"""Check wheel metadata and import each repaired wheel in a clean environment."""

from email.parser import BytesParser
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv
import zipfile

from release import release_version


def check_metadata(wheel, expected):
    with zipfile.ZipFile(wheel) as archive:
        metadata_files = [
            name for name in archive.namelist()
            if name.endswith(".dist-info/METADATA")
        ]
        if len(metadata_files) != 1:
            raise ValueError(f"Expected one METADATA file in {wheel}")
        metadata = BytesParser().parsebytes(archive.read(metadata_files[0]))
    if (metadata["Name"] or "").lower() != "salinepy":
        raise ValueError(f"Unexpected package name in {wheel}: {metadata['Name']}")
    if expected and metadata["Version"] != expected:
        raise ValueError(f"Expected version {expected} in {wheel}, got {metadata['Version']}")


def check_wheels(directory):
    wheels = sorted(Path(directory).glob("*.whl"))
    if not wheels:
        raise ValueError(f"No repaired wheels found in {directory}")
    expected = release_version() if os.environ.get("CI_COMMIT_TAG") else None
    for wheel in wheels:
        check_metadata(wheel, expected)
        with tempfile.TemporaryDirectory() as temporary:
            venv.create(temporary, with_pip=True)
            python = Path(temporary) / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            subprocess.run(
                [str(python), "-m", "pip", "install", "--no-index", "--no-deps", str(wheel.resolve())],
                check=True,
            )
            subprocess.run(
                [str(python), "-I", "-c", "import SalinePy; assert callable(SalinePy.Default_Data_Store)"],
                check=True,
                cwd=temporary,
            )


if __name__ == "__main__":
    check_wheels(sys.argv[1])
