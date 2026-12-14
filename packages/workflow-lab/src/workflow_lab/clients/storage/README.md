---
requires_integration_tests: false  # talks to an API, website or database
---

# storage

## Description

Read, write and list files through one interface, rooted at a local path now and an `s3://` or
`gs://` URL later. Switching is a config change. Rules are in [SPEC.md](SPEC.md).

## Use cases

- Keep a run's raw inputs, such as fetched pages and API responses, so a run can be replayed or
  debugged.
- Write outputs such as Markdown reports and digests, and list or load the latest one.
- Start in a local folder and move to S3 or GCS by changing only the root URL.

## Interface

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
| `exists()` | True if ``path`` is an existing file (False for a missing path or a directory). |
| `list()` | Files matching a glob, as sorted paths relative to the root. |
| `latest()` | Match with the newest YYYY-MM-DD in its filename, or None if there is no match. |

| Error | Raised when |
| --- | --- |
| `PathEscapesRootError` | A path or pattern resolves outside the storage root. |

<!-- interface:end -->

Paths are relative to the root. Anything that escapes it (`..`, absolute paths) raises
`PathEscapesRootError`.

## Dependencies

- **Install:** `uv sync --extra storage`
- **Packages:** `fsspec`
- **Env vars and services:** none for local paths. Cloud backends (`s3fs`, `gcsfs`) and their
  credentials are yours to add; integration tests come with cloud backend support.

## Example

```python
from workflow_lab.clients.storage import Storage

store = Storage("data")  # later: Storage("s3://my-bucket/health-tech")
store.write_text("snapshots/vc/a16z_2026-11-20.md", "# a16z portfolio\n...")

store.list("snapshots/vc/*.md")  # ["snapshots/vc/a16z_2026-11-20.md"]
path = store.latest("research/incumbents_*.md")
report = store.read_text(path) if path else ""
```

## Using it in LangGraph

Built once on the workflow's `Context` from its settings, then used by any node through
`runtime.context`. Never put the client in graph state.

```python
from functools import cached_property

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from workflow_lab.clients.storage import Storage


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
