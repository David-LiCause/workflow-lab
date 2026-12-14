---
requires_integration_tests: true  # talks to an API, website or database
---

# database

## Description

Store and read Pydantic rows in a SQL database through one small interface. SQLite today;
Postgres later by changing only the URL. Rules are in [SPEC.md](SPEC.md).

## Use cases

- Save the rows a workflow produces (companies, papers, events) in a table keyed on a natural ID, so a
  rerun updates rows instead of duplicating them.
- Read those rows back in later nodes, in reports, or in this app's Tables view.
- Start on a local SQLite file and move to Postgres by changing only `DATABASE_URL`.

## Interface

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

```python
class Database:
    def __init__(self, url: str | None = None) -> None: ...
    def ensure_table(self, name: str, model: type[BaseModel], key: str | Sequence[str]) -> None: ...
    def upsert(self, name: str, rows: Iterable[BaseModel]) -> UpsertResult: ...
    def read(
        self,
        name: str,
        model: type[T],
        where: Mapping[str, Any] | None = None,
    ) -> list[T]: ...
    def close(self) -> None: ...
```

Pydantic rows in a SQL database (SQLite now, Postgres later).

| Method | Description |
| --- | --- |
| `ensure_table()` | Create table ``name`` from ``model`` if missing; ``key`` field(s) are the primary key. |
| `upsert()` | Insert new rows and update existing ones by key, in one transaction. |
| `read()` | Return rows of ``name`` as ``model`` instances, optionally filtered by equality. |
| `close()` | Release database connections. |

**`UpsertResult`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `inserted` | `int` | required | Rows that were new. |
| `updated` | `int` | required | Existing rows whose values changed. |

| Error | Raised when |
| --- | --- |
| `RowMismatchError` | A row does not match the table's model. |
| `SchemaMismatchError` | An existing table's columns or primary key differ from the model. |
| `UnknownTableError` | The table was not set up with ``Database.ensure_table``. |

<!-- interface:end -->

- Lists, dicts and nested models are stored as JSON and come back as the same type.
- Dates round-trip. Datetimes are stored in UTC and come back timezone-aware (naive in = UTC).
- Upserting unchanged rows returns `UpsertResult(inserted=0, updated=0)`.
- Call `ensure_table` on every `Database` before `upsert` or `read`. It is cheap and does nothing if the table exists.
- `where` can't filter on JSON fields (lists, dicts, nested models).

## Dependencies

- **Install:** `uv sync --extra db`
- **Packages:** `sqlalchemy`, `pydantic`
- **Env vars and services:** `DATABASE_URL` (or pass a URL). Integration tests need
  `TEST_DATABASE_URL`, a dedicated test database (see `.env.example`).

No Postgres driver is included. To move to Postgres, add one (for example
`uv add "psycopg[binary]"`) and set `DATABASE_URL` to
`postgresql+psycopg://user:pass@host:5432/dbname`. Name the driver in the URL: a plain
`postgresql://` or `postgres://` URL (Supabase) makes SQLAlchemy look for `psycopg2` instead.

## Example

```python
from pydantic import BaseModel, Field

from workflow_lab.clients.database import Database


class Company(BaseModel):
    domain: str
    name: str
    status: str = "new"
    sources: list[str] = Field(default_factory=list)


db = Database("sqlite:///data/companies.db")  # later: Database() with DATABASE_URL set
db.ensure_table("companies", Company, key="domain")

db.upsert("companies", [Company(domain="acme.com", name="Acme", sources=["vc"])])
# UpsertResult(inserted=1, updated=0)
db.upsert("companies", [Company(domain="acme.com", name="Acme", sources=["vc"])])
# UpsertResult(inserted=0, updated=0)

new = db.read("companies", Company, where={"status": "new"})
```

## Using it in LangGraph

Built once on the workflow's `Context` from its settings, then used by any node through
`runtime.context`. Never put the client in graph state.

```python
from functools import cached_property

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from workflow_lab.clients.database import Database


class Context(BaseModel):
    database_url: str = Field(description="SQLAlchemy URL for the companies table")

    @cached_property
    def database(self) -> Database:
        return Database(self.database_url)


def save_companies(state: State, runtime: Runtime[Context]) -> dict:
    database = runtime.context.database
    database.ensure_table("companies", Company, key="domain")
    result = database.upsert("companies", state["companies"])
    return {"inserted": result.inserted, "updated": result.updated}
```
