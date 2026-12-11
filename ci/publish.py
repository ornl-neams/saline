"""Publish release artifacts to this project's GitLab package registries.

Preflight all files before uploading. Retries skip byte-identical registry files
and reject different content under an existing name/version.
"""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from check_wheels import check_metadata
from release import release_version


ARCHIVES = {
    "linux": Path("linux_x86.tar.gz"),
    "windows": Path("windows_x86.tar.gz"),
    "macos": Path("darwin_arm.tar.gz"),
}


def digest(stream):
    sha256 = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        sha256.update(block)
    return sha256.hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        return digest(stream)


def require_same(path, sha256):
    if file_digest(path) != sha256:
        raise ValueError(f"Registry already contains different content for {path.name}; use a new release version")
    print(f"Already published (identical): {path.name}", flush=True)


class Registry:
    def __init__(self):
        self.base = f"{os.environ['CI_API_V4_URL']}/projects/{os.environ['CI_PROJECT_ID']}/packages"
        self.token = os.environ["CI_JOB_TOKEN"]

    def request(self, path, data=None):
        headers = {"JOB-TOKEN": self.token}
        if data is not None:
            headers["Content-Type"] = "application/octet-stream"
        request = Request(self.base + path, data=data, headers=headers,
                          method="PUT" if data is not None else "GET")
        return urlopen(request, timeout=120)

    def pages(self, path, **query):
        page = 1
        while True:
            with self.request(path + "?" + urlencode(dict(query, page=page, per_page=100))) as response:
                yield from json.load(response)
                next_page = response.headers.get("X-Next-Page")
            if not next_page:
                break
            page = int(next_page)


def publish_generic(registry, version):
    pending = []
    for platform, archive in ARCHIVES.items():
        # Validate the archive without extracting untrusted paths into the job.
        with tarfile.open(archive, "r:gz") as contents:
            if not contents.getmembers():
                raise ValueError(f"Empty archive: {archive}")
        path = f"/generic/{platform}/{version}/{archive.name}"
        try:
            with registry.request(path) as response:
                require_same(archive, digest(response))
        except HTTPError as error:
            if error.code != 404:
                raise
            error.close()
            pending.append((archive, path))
    for archive, path in pending:
        with registry.request(path, data=archive.read_bytes()) as response:
            response.read()
        print(f"Published: {archive.name}", flush=True)


def publish_python(registry, version):
    wheels = []
    for platform in ARCHIVES:
        platform_wheels = sorted(Path("release-wheels", platform).glob("*.whl"))
        if not platform_wheels:
            raise ValueError(f"Missing repaired wheels for {platform}")
        wheels.extend(platform_wheels)
    if len({wheel.name for wheel in wheels}) != len(wheels):
        raise ValueError("Duplicate wheel filenames across platforms")
    for wheel in wheels:
        check_metadata(wheel, version)
    subprocess.run([sys.executable, "-m", "twine", "check", *map(str, wheels)], check=True)

    existing = {}
    for package in registry.pages("", package_type="pypi", package_version=version):
        if package["name"].lower().replace("_", "-") != "salinepy" or package["version"] != version:
            continue
        for entry in registry.pages(f"/{package['id']}/package_files"):
            name = entry["file_name"]
            checksum = entry["file_sha256"]
            if name in existing and existing[name] != checksum:
                raise ValueError(f"Conflicting registry files: {name}")
            existing[name] = checksum
    pending = []
    for wheel in wheels:
        if wheel.name in existing:
            require_same(wheel, existing[wheel.name])
        else:
            pending.append(str(wheel))
    if pending:
        env = dict(os.environ, TWINE_USERNAME="gitlab-ci-token", TWINE_PASSWORD=registry.token)
        subprocess.run([sys.executable, "-m", "twine", "upload", "--non-interactive",
                        "--repository-url", registry.base + "/pypi", *pending], check=True, env=env)


if __name__ == "__main__":
    version = release_version()
    registry = Registry()
    {"generic": publish_generic, "python": publish_python}[sys.argv[1]](registry, version)
