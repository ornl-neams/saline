"""Run Python functional tests against a wheel in a fresh virtual environment."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv


def run_tests(wheel_directory, test_file, hdf5_file=None):
    wheels = sorted(Path(wheel_directory).glob("*.whl"))
    if len(wheels) != 1:
        raise ValueError(f"Expected exactly one wheel in {wheel_directory}; build SalinePy_wheel first")
    with tempfile.TemporaryDirectory() as temporary:
        venv.create(temporary, with_pip=True)
        python = Path(temporary) / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run(
            [str(python), "-I", "-m", "pip", "install", "--no-index", "--no-deps", str(wheels[0].resolve())],
            check=True,
        )
        subprocess.run(
            [str(python), "-I", str(Path(test_file).resolve())],
            cwd=temporary,
            check=True,
        )
        if hdf5_file:
            subprocess.run(
                [str(python), "-I", "-c",
                 "import sys, SalinePy; data = SalinePy.Default_Data_Store(); "
                 "data.load(sys.argv[1]); assert data.size() == 2",
                 str(Path(hdf5_file).resolve())],
                cwd=temporary,
                check=True,
            )


if __name__ == "__main__":
    run_tests(*sys.argv[1:])
