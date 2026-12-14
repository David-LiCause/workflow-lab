# Clients

A client is a long-lived connection to an outside system (a database, file storage, an LLM API, a
browser) that many workflow nodes share. It is plain Python in `packages/workflow-lab`. New clients
start from the template in [`../templates/client/`](../templates/client/).

## Client or component?

| | Client | Component |
| --- | --- | --- |
| Is | A class holding a connection | A function |
| Holds state between calls | Yes: a connection, credentials, a session | No: input in, output out |
| Built | Once per run, on the workflow's `Context` | Not built; just called |
| Called | Many times, by many nodes | Once per piece of work |
| Example | `Database`, `Storage`, `LLM` | `web_scraper`, `text_to_structured_data` |

The test: if it needs to stay open or connected between calls, it's a client. If it turns input
into output, it's a component. Components take clients as keyword-only parameters
(`llm: LLM`); see [`component.md`](component.md).

## Rules

- **Plain Python.** Clients never import `langgraph`.
- **Public API in `__init__.py`.** Everything callers use is exported there and listed in
  `__all__`.
- **One folder per client.** Code, README and tests live together.
- **Thin.** A client talks to its outside system and nothing else. Logic that turns inputs into
  outputs belongs in a component.
- **Built once, shared.** Workflows build each client once, on `Context`, and nodes reach it
  through `runtime.context`. Clients never go in graph state or in a component's input model.

## Interface

The interface is defined once, in code: the client class, its constructor and its public methods.
Nothing else defines it. The README's Interface section is generated from it.

```python
# database/database.py
class Database:
    """Pydantic rows in a SQL database (SQLite locally, Postgres in production)."""

    def __init__(self, url: str | None = None) -> None:
        # the url, or the DATABASE_URL env var when None
        ...

    def upsert(self, name: str, rows: Iterable[BaseModel]) -> UpsertResult:
        """Insert new rows and update existing ones by key, in one transaction."""

    def close(self) -> None:
        """Release database connections."""
```

- **One class in `__all__`.** The other exports are Pydantic models and exceptions only.
- **Named after the client.** The class is the folder name in PascalCase, acronyms in capitals:
  `database` → `Database`, `storage` → `Storage`, `llm` → `LLM`.
- **Constructor: configuration only.** URLs, credentials, model names and paths, each falling back
  to an env var when not passed. Open the connection here, once; every method reuses it.
- **Public methods: typed, with docstrings.** They take and return plain data or Pydantic models.
  No third-party objects (SQLAlchemy rows, SDK responses) leak out.
- **`close()`** if the client holds a connection.
- **Writes are idempotent** where the outside system allows it (upsert by key), so a retried node
  is harmless.
- **Errors:** raise exceptions the client exports, named for what went wrong
  (`UnknownTableError`). Translate third-party errors at the boundary.
- **Safe to share.** Parallel nodes may call the same client at once.

Generate the README's Interface section (constructor and method stubs, a table of methods, and the
fields of exported models and errors) between its markers:

```bash
uv run python standards/conformance-tests/client_interface.py
```

The conformance tests fail when it is out of date.

## Layout

```
packages/workflow-lab/src/workflow_lab/clients/<name>/
  __init__.py      # public API
  <name>.py        # the client class
  README.md        # header + sections below
  tests/
    unit/          # always
    integration/   # only when requires_integration_tests: true
```

A client too large for `<name>.py` splits the same way a component does: flat modules by job
first, a subfolder when a group forms. See
[Splitting a large component](component.md#splitting-a-large-component).

## README

The README header says whether integration tests apply. Clients have no evals.

```yaml
---
requires_integration_tests: true   # talks to an API, website or database
---
```

Sections, in order: **Description** (2–3 sentences), **Use cases**, **Interface** (generated,
between markers), **Dependencies**, **Example**, **Using it in LangGraph**.

## Dependencies

- Third-party packages go in an optional extra in `packages/workflow-lab/pyproject.toml`, e.g.
  `workflow-lab[db]`.
- Import optional packages inside the client, and raise `ImportError` naming the extra to install
  if missing.
- The README's Dependencies section lists the extra, its packages, and env vars or services
  needed.

## Tests

See [`testing.md`](testing.md) for the rules for each type.

- **Unit tests** run the real class against something local: in-memory SQLite, a `tmp_path`
  folder. No network or API keys.
- When there is nothing local to run against (an LLM API), the client keeps a stand-in class in its
  own `tests/` folder, for its tests and for the unit tests of components and workflows that use
  it. The stand-in is not exported from `__init__.py`.
- **Integration tests** run the real class against the real service, marked `integration`.
- **No evals.** Evals belong to the components that use the client.

## Status

None of the three clients (`db`, `llm`, `storage`) meets this standard yet; the client conformance
tests list what each needs.
