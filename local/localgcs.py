"""Directory-backed stand-in for the slice of google.cloud.storage the Augur workers use.

Object gs://<bucket>/<name> lives at $LOCAL_STORAGE_ROOT/<bucket>/<name>. Workers pick this
module with `import localgcs as storage` when LOCAL_STORAGE_ROOT is set.
"""
import contextlib
import os
import shutil
import tempfile
import time
from pathlib import Path


class NotFound(FileNotFoundError):
    """Missing object, raised where google.api_core.exceptions.NotFound would be."""


def _inside(base: Path, name: str) -> Path:
    path = (base / name).resolve()
    if base not in path.parents:
        raise ValueError(f"storage name escapes its root: {name!r}")
    return path


def _replace(temp: str, path: Path) -> None:
    for attempt in range(100):
        try:
            return os.replace(temp, path)
        except PermissionError:
            # ponytail: Windows refuses to replace a file another process has open (the server
            # polling status.json); retry for ~1 s. Linux/WSL2 never takes this branch.
            if os.name != "nt" or attempt == 99:
                raise
            time.sleep(0.01)


def _atomic_write(path: Path, source) -> None:
    """Write through a temp file in the same directory so readers never see a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as stream:
            if isinstance(source, bytes):
                stream.write(source)
            else:
                shutil.copyfileobj(source, stream)
        _replace(temp, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temp)
        raise


class Client:
    def __init__(self, project=None, **kwargs):
        self.project = project

    def bucket(self, name):
        return Bucket(self, name)


class Bucket:
    def __init__(self, client, name):
        root = Path(os.environ["LOCAL_STORAGE_ROOT"]).resolve()
        self.client, self.name = client, name
        self.path = _inside(root, name)
        if self.path.parent != root:
            raise ValueError(f"bucket name must be one path segment: {name!r}")

    def blob(self, name):
        return Blob(name, self)

    def copy_blob(self, blob, destination_bucket, new_name=None, **kwargs):
        target = destination_bucket.blob(new_name or blob.name)
        target.upload_from_filename(blob._existing())
        return target


class Blob:
    def __init__(self, name, bucket):
        self.name, self.bucket = name, bucket
        self.path = _inside(bucket.path, name)

    def _existing(self) -> Path:
        if not self.path.is_file():
            raise NotFound(f"No such object: {self.bucket.name}/{self.name}")
        return self.path

    def exists(self, *args, **kwargs):
        return self.path.is_file()

    # ponytail: content_type is accepted and dropped; the server derives it from the extension.
    def upload_from_string(self, data, content_type=None):
        _atomic_write(self.path, data.encode("utf-8") if isinstance(data, str) else bytes(data))

    def upload_from_filename(self, filename, content_type=None):
        with open(filename, "rb") as source:
            _atomic_write(self.path, source)

    def download_as_bytes(self):
        return self._existing().read_bytes()

    def download_as_text(self, encoding="utf-8"):
        return self.download_as_bytes().decode(encoding)

    def download_to_filename(self, filename):
        shutil.copyfile(self._existing(), filename)

    def delete(self):
        self._existing().unlink()
