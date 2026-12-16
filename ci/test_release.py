"""Offline checks for release tags and wheel metadata."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from check_wheels import check_metadata, check_wheels
from release import release_version


class ReleaseTests(unittest.TestCase):
    @patch("release.Path.read_text", return_value="project(saline\n VERSION 1.2.3\n)")
    def test_matching_tag(self, _read_text):
        with patch.dict(os.environ, CI_COMMIT_TAG="v1.2.3"):
            self.assertEqual(release_version(), "1.2.3")

    def test_invalid_tags(self):
        for tag in ("", "1.2.3", "v01.2.3", "v1.2.3rc1"):
            with self.subTest(tag=tag), patch.dict(os.environ, CI_COMMIT_TAG=tag):
                with self.assertRaises(ValueError):
                    release_version()

    @patch("release.Path.read_text", return_value="project(saline\n VERSION 1.2.3\n)")
    def test_mismatched_tag(self, _read_text):
        with patch.dict(os.environ, CI_COMMIT_TAG="v1.2.4"):
            with self.assertRaises(ValueError):
                release_version()

    def test_wheel_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            wheel = Path(temporary) / "salinepy.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr(
                    "salinepy-1.2.3.dist-info/METADATA",
                    "Metadata-Version: 2.1\nName: SalinePy\nVersion: 1.2.3\n",
                )
                archive.writestr("salinepy-1.2.3.dist-info/WHEEL", "Tag: cp38-abi3-linux_x86_64\n")
                archive.writestr("salinepy-1.2.3.dist-info/licenses/LICENSE", "Test license\n")
                archive.writestr("_SalinePy.abi3.so", b"")
            check_metadata(wheel, "1.2.3")
            with self.assertRaises(ValueError):
                check_metadata(wheel, "1.2.4")

    def test_wheel_abi_tag(self):
        for tag in ("py3-none-any", "cp39-cp39-linux_x86_64", "cp39-abi3-linux_x86_64"):
            with self.subTest(tag=tag), tempfile.TemporaryDirectory() as temporary:
                wheel = Path(temporary) / "salinepy.whl"
                with zipfile.ZipFile(wheel, "w") as archive:
                    archive.writestr("salinepy-1.2.3.dist-info/METADATA",
                                     "Name: SalinePy\nVersion: 1.2.3\n")
                    archive.writestr("salinepy-1.2.3.dist-info/WHEEL", f"Tag: {tag}\n")
                    archive.writestr("salinepy-1.2.3.dist-info/licenses/LICENSE", "Test license\n")
                    archive.writestr("_SalinePy.abi3.so", b"")
                with self.assertRaisesRegex(ValueError, "cp38-abi3"):
                    check_metadata(wheel, "1.2.3")

    def test_wheel_license(self):
        with tempfile.TemporaryDirectory() as temporary:
            wheel = Path(temporary) / "salinepy.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("salinepy-1.2.3.dist-info/METADATA",
                                 "Name: SalinePy\nVersion: 1.2.3\n")
                archive.writestr("salinepy-1.2.3.dist-info/WHEEL", "Tag: cp38-abi3-linux_x86_64\n")
                archive.writestr("_SalinePy.abi3.so", b"")
            with self.assertRaisesRegex(ValueError, "license"):
                check_metadata(wheel, "1.2.3")

    def test_wheel_extension_filename(self):
        for module in ("_SalinePy.abi3-darwin.so", "_SalinePy.abi3-x86_64-linux-gnu.so"):
            with self.subTest(module=module), tempfile.TemporaryDirectory() as temporary:
                wheel = Path(temporary) / "salinepy.whl"
                with zipfile.ZipFile(wheel, "w") as archive:
                    archive.writestr("salinepy-1.2.3.dist-info/METADATA",
                                     "Name: SalinePy\nVersion: 1.2.3\n")
                    archive.writestr("salinepy-1.2.3.dist-info/WHEEL", "Tag: cp38-abi3-linux_x86_64\n")
                    archive.writestr("salinepy-1.2.3.dist-info/licenses/LICENSE", "Test license\n")
                    archive.writestr(module, b"")
                with self.assertRaisesRegex(ValueError, "extension filename"):
                    check_metadata(wheel, "1.2.3")

    def test_missing_wheels(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                check_wheels(temporary)


if __name__ == "__main__":
    unittest.main()
