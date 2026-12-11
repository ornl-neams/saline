"""Offline checks for release validation and partial-publication recovery."""

import io
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
import zipfile

import publish
from check_wheels import check_metadata, check_wheels
from release import release_version


class ReleaseTests(unittest.TestCase):
    def test_tag_validation(self):
        with patch("release.Path.read_text", return_value="project(saline\n VERSION 1.2.3\n)"):
            with patch.dict(os.environ, CI_COMMIT_TAG="v1.2.3"):
                self.assertEqual(release_version(), "1.2.3")
            for tag in ("", "1.2.3", "v01.2.3", "v1.2.3rc1", "v1.2.4"):
                with self.subTest(tag=tag), patch.dict(os.environ, CI_COMMIT_TAG=tag):
                    with self.assertRaises(ValueError):
                        release_version()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.previous = Path.cwd()
        os.chdir(self.temporary.name)
        self.addCleanup(self.temporary.cleanup)
        self.addCleanup(os.chdir, self.previous)

    def archives(self):
        for archive in publish.ARCHIVES.values():
            with tarfile.open(archive, "w:gz") as contents:
                member = tarfile.TarInfo("install/library")
                member.size = 7
                contents.addfile(member, io.BytesIO(b"library"))

    def wheels(self, version="1.2.3"):
        wheels = []
        for platform in publish.ARCHIVES:
            directory = Path("release-wheels", platform)
            directory.mkdir(parents=True)
            wheel = directory / f"salinepy-{version}-cp38-abi3-{platform}.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr(f"salinepy-{version}.dist-info/METADATA",
                                 f"Metadata-Version: 2.1\nName: SalinePy\nVersion: {version}\n")
            wheels.append(wheel)
        return wheels

    def test_metadata_mismatch_and_missing_wheels(self):
        wheel = self.wheels()[0]
        check_metadata(wheel, "1.2.3")
        with self.assertRaises(ValueError):
            check_metadata(wheel, "1.2.4")
        with self.assertRaises(ValueError):
            check_wheels("missing")

    def test_generic_partial_retry(self):
        self.archives()
        registry = Mock()
        existing = publish.ARCHIVES["linux"].read_bytes()
        registry.request.side_effect = [io.BytesIO(existing),
                                        HTTPError("url", 404, "missing", {}, io.BytesIO()),
                                        HTTPError("url", 404, "missing", {}, io.BytesIO()),
                                        io.BytesIO(b"created"), io.BytesIO(b"created")]
        publish.publish_generic(registry, "1.2.3")
        uploads = [call for call in registry.request.call_args_list if "data" in call.kwargs]
        self.assertEqual(len(uploads), 2)
        self.assertTrue(all("/linux/" not in call.args[0] for call in uploads))

    def test_generic_conflict_prevents_all_uploads(self):
        self.archives()
        registry = Mock()
        registry.request.side_effect = [HTTPError("url", 404, "missing", {}, io.BytesIO()), io.BytesIO(b"different")]
        with self.assertRaises(ValueError):
            publish.publish_generic(registry, "1.2.3")
        self.assertFalse(any("data" in call.kwargs for call in registry.request.call_args_list))

    def test_generic_permission_error_is_not_missing(self):
        self.archives()
        registry = Mock()
        error = HTTPError("url", 403, "denied", {}, io.BytesIO())
        self.addCleanup(error.close)
        registry.request.side_effect = error
        with self.assertRaises(HTTPError):
            publish.publish_generic(registry, "1.2.3")

    @patch("publish.subprocess.run")
    def test_python_partial_retry(self, run):
        wheels = self.wheels()
        registry = Mock(base="https://example.invalid/packages", token="test-token")
        registry.pages.side_effect = [[{"name": "SalinePy", "version": "1.2.3", "id": 1}],
                                      [{"file_name": wheels[0].name, "file_sha256": publish.file_digest(wheels[0])}]]
        publish.publish_python(registry, "1.2.3")
        upload = run.call_args_list[-1]
        self.assertIn("upload", upload.args[0])
        self.assertNotIn(str(wheels[0]), upload.args[0])
        self.assertIn(str(wheels[1]), upload.args[0])
        self.assertEqual(upload.kwargs["env"]["TWINE_USERNAME"], "gitlab-ci-token")

    @patch("publish.subprocess.run")
    def test_python_conflict_prevents_upload(self, run):
        wheels = self.wheels()
        registry = Mock()
        registry.pages.side_effect = [[{"name": "salinepy", "version": "1.2.3", "id": 1}],
                                      [{"file_name": wheels[0].name, "file_sha256": "different"}]]
        with self.assertRaises(ValueError):
            publish.publish_python(registry, "1.2.3")
        self.assertEqual(run.call_count, 1)  # twine check only

    @patch("publish.subprocess.run")
    def test_python_identical_retry_needs_no_upload(self, run):
        wheels = self.wheels()
        registry = Mock()
        registry.pages.side_effect = [[{"name": "salinepy", "version": "1.2.3", "id": 1}],
                                      [{"file_name": wheel.name, "file_sha256": publish.file_digest(wheel)} for wheel in wheels]]
        publish.publish_python(registry, "1.2.3")
        self.assertEqual(run.call_count, 1)

    def test_registry_pagination(self):
        with patch.dict(os.environ, CI_API_V4_URL="https://example.invalid/api/v4", CI_PROJECT_ID="1", CI_JOB_TOKEN="token"):
            registry = publish.Registry()
        first = io.BytesIO(b'[{"id": 1}]')
        first.headers = {"X-Next-Page": "2"}
        second = io.BytesIO(b'[{"id": 2}]')
        second.headers = {}
        with patch.object(registry, "request", side_effect=[first, second]) as request:
            self.assertEqual(list(registry.pages("", package_type="pypi")), [{"id": 1}, {"id": 2}])
            self.assertIn("page=2", request.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
