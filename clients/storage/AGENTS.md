# storage: working notes

Details for using and changing this client. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra storage`
- **Packages:** `fsspec`, `s3fs`
- **Env vars and services:** none for local paths. An `s3://` root needs `STORAGE_S3_ENDPOINT_URL`,
  `STORAGE_S3_REGION`, `STORAGE_S3_ACCESS_KEY_ID`, `STORAGE_S3_SECRET_ACCESS_KEY` and an existing
  bucket on S3 or an S3-compatible service such as Supabase Storage. The integration test also
  needs `TEST_STORAGE_ROOT`. Other backends (`gcsfs`) and their credentials are yours to add.

## Using it in LangGraph

Built once on the workflow's `Context` from its settings, then used by any node through
`runtime.context`. Never put the client in graph state.

```python
from functools import cached_property

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from clients.storage import Storage


class Context(BaseModel):
    storage_root: str = Field("data", description="Local path or bucket URL for run files")

    @cached_property
    def storage(self) -> Storage:
        return Storage(self.storage_root)


def load_latest_report(state: State, runtime: Runtime[Context]) -> dict:
    storage = runtime.context.storage
    path = storage.latest("research/incumbents_*.md")
    return {"report_path": path, "report": storage.read_text(path) if path else ""}
```

## Notes

Paths are relative to the root. Anything that escapes it (`..`, absolute paths) raises
`PathEscapesRootError`.

S3 differs from a local disk, so `storage.py` handles it apart:

- **No `makedirs`:** `s3fs` creates a missing bucket there.
- **No `isfile`:** it answers `False` to any error, including refused access, so `info` is used.
- **No listing cache:** it would hide files that something else has just written.

The `STORAGE_S3_*` variables are read when `Storage` is created, and `.env` isn't loaded here:
workflow entry points and tests load it. The S3 keys give access to every bucket in a Supabase
project, so never log them or put them in a `Context` field or graph state.

The integration test is free on Supabase's free plan, takes about 10 seconds, and deletes its files
through `s3fs`, as the client has no delete method.

## Reference

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

```python
class Storage:
    def __init__(self, root: str | PathLike[str]) -> None: ...
    def read_bytes(self, path: str) -> bytes: ...
    def read_text(self, path: str) -> str: ...
    def write_bytes(self, path: str, data: bytes) -> None: ...
    def write_text(self, path: str, text: str) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list(self, pattern: str = "**/*") -> list[str]: ...
    def latest(self, pattern: str) -> str | None: ...
```

Read, write and list files relative to a root path or URL.

| Method | Description |
| --- | --- |
| `read_bytes()` | Read a file's bytes. Raises FileNotFoundError if it is missing. |
| `read_text()` | Read a UTF-8 text file. Raises FileNotFoundError if it is missing. |
| `write_bytes()` | Write bytes, creating parent folders and overwriting any existing file. |
| `write_text()` | Write UTF-8 text, creating parent folders and overwriting any existing file. |
| `exists()` | Check whether a file exists. False for a folder. |
| `list()` | List the files matching a glob pattern, sorted, as paths relative to the root. |
| `latest()` | Find the file with the newest date (YYYY-MM-DD) in its name. None if no file matches. |

| Error | Raised when |
| --- | --- |
| `MissingSettingsError` | An ``s3://`` root was given without all the ``STORAGE_S3_*`` env vars. |
| `PathEscapesRootError` | A path or pattern resolves outside the storage root. |

<!-- interface:end -->
