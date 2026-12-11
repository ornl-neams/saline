"""Validate stable release tags against the CMake project version."""

import os
from pathlib import Path
import re


def release_version():
    tag = os.environ.get("CI_COMMIT_TAG", "")
    if not re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", tag):
        raise ValueError("Release tags must have the form vX.Y.Z (for example v0.4.1)")
    source = Path(__file__).resolve().parents[1] / "CMakeLists.txt"
    match = re.search(r"project\(saline\s+VERSION\s+(\d+\.\d+\.\d+)\b", source.read_text())
    if not match or match[1] != tag[1:]:
        raise ValueError(f"Tag {tag} must match project(saline VERSION ...) in CMakeLists.txt")
    return tag[1:]


if __name__ == "__main__":
    print(release_version())
