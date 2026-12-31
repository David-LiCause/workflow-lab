"""File storage behind one interface. See ``SPEC.md`` for the rules."""

from __future__ import annotations

import os
import posixpath
import re
from datetime import date

_DATE_RE = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")

_S3_PROTOCOLS = ("s3", "s3a")
_S3_SETTINGS = (
    "STORAGE_S3_ENDPOINT_URL",
    "STORAGE_S3_REGION",
    "STORAGE_S3_ACCESS_KEY_ID",
    "STORAGE_S3_SECRET_ACCESS_KEY",
)


class PathEscapesRootError(ValueError):
    """A path or pattern resolves outside the storage root."""


class MissingSettingsError(ValueError):
    """An ``s3://`` root was given without all the ``STORAGE_S3_*`` env vars."""


def _s3_options() -> dict[str, object]:
    """How to connect to S3 or an S3-compatible service, from the ``STORAGE_S3_*`` env vars."""
    missing = [name for name in _S3_SETTINGS if not os.environ.get(name)]
    if missing:
        # Names only: the values include keys.
        raise MissingSettingsError(f"An s3:// root needs these env vars: {', '.join(missing)}")
    try:
        import s3fs  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            "An s3:// root needs s3fs. Install the 'storage' extra: uv sync --extra storage"
        ) from exc

    endpoint, region, key, secret = (os.environ[name] for name in _S3_SETTINGS)
    return {
        "endpoint_url": endpoint,
        "key": key,
        "secret": secret,
        "client_kwargs": {"region_name": region},
        # Supabase needs the bucket in the path, not in the host name.
        "config_kwargs": {"s3": {"addressing_style": "path"}},
        # Cached listings would hide files that something else has just written.
        "use_listings_cache": False,
    }


def _normalize(path: str) -> str:
    """Return ``path`` normalized and relative to the root, or raise PathEscapesRootError."""
    if path.startswith("/"):
        raise PathEscapesRootError(f"Absolute path not allowed: {path!r}")
    norm = posixpath.normpath(path) if path else "."
    if norm == ".." or norm.startswith("../"):
        raise PathEscapesRootError(f"Path escapes the storage root: {path!r}")
    if norm == ".":
        raise PathEscapesRootError(f"Path must name something under the root, got {path!r}")
    return norm


def _filename_date(path: str) -> date | None:
    """First valid YYYY-MM-DD in the file's name (not its folders), or None."""
    for match in _DATE_RE.finditer(posixpath.basename(path)):
        try:
            return date.fromisoformat(match.group(1))
        except ValueError:
            continue
    return None


class Storage:
    """Read, write and list files relative to a root path or URL."""

    def __init__(self, root: str | os.PathLike[str]) -> None:
        """Open the storage at ``root``.

        Args:
            root: The folder files are kept in: a local path or a URL such as
                `s3://bucket/folder`. An `s3://` root is reached with the `STORAGE_S3_*` env
                vars.
        """
        try:
            import fsspec.core
            from fsspec.utils import get_protocol
        except ImportError as exc:
            raise ImportError(
                "Storage needs fsspec. Install the 'storage' extra: uv sync --extra storage"
            ) from exc

        self._root = os.fspath(root)
        location = self._root if "://" in self._root else os.path.expanduser(self._root)
        self._is_s3 = get_protocol(location) in _S3_PROTOCOLS
        options = _s3_options() if self._is_s3 else {}
        self._fs, base = fsspec.core.url_to_fs(location, **options)
        self._base: str = base.rstrip("/")

    @property
    def root(self) -> str:
        """The root as given."""
        return self._root

    def _full(self, path: str) -> str:
        return f"{self._base}/{_normalize(path)}"

    def _is_file(self, full: str) -> bool:
        if not self._is_s3:
            return bool(self._fs.isfile(full))
        # isfile answers False to any error, which would pass off refused access as a missing file.
        try:
            return self._fs.info(full)["type"] == "file"
        except FileNotFoundError:
            return False

    def read_bytes(self, path: str) -> bytes:
        """Read a file's bytes. Raises FileNotFoundError if it is missing."""
        full = self._full(path)
        if not self._is_file(full):
            raise FileNotFoundError(f"No such file {path!r} under storage root {self._root!r}")
        return self._fs.cat_file(full)

    def read_text(self, path: str) -> str:
        """Read a UTF-8 text file. Raises FileNotFoundError if it is missing."""
        return self.read_bytes(path).decode("utf-8")

    def write_bytes(self, path: str, data: bytes) -> None:
        """Write bytes, creating parent folders and overwriting any existing file."""
        full = self._full(path)
        # S3 has no folders to make, and s3fs's makedirs would create a missing bucket.
        if not self._is_s3:
            self._fs.makedirs(posixpath.dirname(full), exist_ok=True)
        self._fs.pipe_file(full, data)

    def write_text(self, path: str, text: str) -> None:
        """Write UTF-8 text, creating parent folders and overwriting any existing file."""
        self.write_bytes(path, text.encode("utf-8"))

    def exists(self, path: str) -> bool:
        """Check whether a file exists. False for a folder."""
        return self._is_file(self._full(path))

    def list(self, pattern: str = "**/*") -> list[str]:
        """List the files matching a glob pattern, sorted, as paths relative to the root."""
        prefix = f"{self._base}/"
        found = self._fs.glob(self._full(pattern), detail=True)
        return sorted(
            p.removeprefix(prefix)
            for p, info in found.items()
            if info.get("type") == "file" and p.startswith(prefix)
        )

    def latest(self, pattern: str) -> str | None:
        """Find the file with the newest date (YYYY-MM-DD) in its name. None if no file matches."""
        dated = [(d, p) for p in self.list(pattern) if (d := _filename_date(p)) is not None]
        return max(dated)[1] if dated else None
