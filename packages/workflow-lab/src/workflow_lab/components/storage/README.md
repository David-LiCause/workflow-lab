---
requires_integration_tests: false  # talks to an API, website or database
requires_evals: false  # an AI model produces the output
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

```python
Storage(root: str | os.PathLike)          # local path or URL

read_text(path) -> str                    # UTF-8; FileNotFoundError if missing
write_text(path, text) -> None            # creates parent folders, overwrites
read_bytes(path) -> bytes
write_bytes(path, data) -> None
exists(path) -> bool                      # files only
list(pattern="**/*") -> list[str]         # sorted, relative to root, files only
latest(pattern) -> str | None             # newest YYYY-MM-DD in the filename
```

Paths are relative to the root. Anything that escapes it (`..`, absolute paths) raises
`PathEscapesRootError`.

A class with several methods, so it doesn't use the one-input `Result` interface yet.

## Dependencies

- **Install:** `uv sync --extra storage`
- **Packages:** `fsspec`
- **Components:** none
- **Env vars and services:** none for local paths. Cloud backends (`s3fs`, `gcsfs`) and their
  credentials are yours to add; integration tests come with cloud backend support.

## Example

```python
from workflow_lab.components.storage import Storage

store = Storage("data")  # later: Storage("s3://my-bucket/health-tech")
store.write_text("snapshots/vc/a16z_2026-11-20.md", "# a16z portfolio\n...")

store.list("snapshots/vc/*.md")  # ["snapshots/vc/a16z_2026-11-20.md"]
path = store.latest("research/incumbents_*.md")
report = store.read_text(path) if path else ""
```

## Using it in LangGraph

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from workflow_lab.components.storage import Storage


class State(TypedDict, total=False):
    storage_root: str
    report_path: str | None
    report: str


def load_latest_report(state: State) -> dict:
    store = Storage(state["storage_root"])
    path = store.latest("research/incumbents_*.md")
    return {"report_path": path, "report": store.read_text(path) if path else ""}


graph = StateGraph(State)
graph.add_node("load_latest_report", load_latest_report)
```
