# workflow-lab

Reusable building blocks for composing agentic **workflows**: graphs that mix deterministic steps
with AI steps. LangGraph (or similar) does the wiring; this library provides the pieces that
workflow nodes call. It's one package in the
[workflow-lab workspace](../../README.md).

## Layout

```
src/workflow_lab/
  clients/      # shared connections to outside systems, built once per run
  components/   # reusable building blocks that workflow nodes call
```

| Folder | Holds | Status |
| --- | --- | --- |
| `clients/` | `database` (SQL rows), `llm` (Claude), `storage` (file read/write) | Done |
| `components/` | `text_to_structured_data` (text → structured rows), `web_scraper` (page fetching) | Done |

### Clients

| Client | What it does | Extra |
| --- | --- | --- |
| [`database`](src/workflow_lab/clients/database/README.md) | Store and read Pydantic rows in a SQL database: SQLite now, Postgres later by changing the URL | `db` |
| [`llm`](src/workflow_lab/clients/llm/README.md) | Claude through the Anthropic API: text and structured replies | `llm` |
| [`storage`](src/workflow_lab/clients/storage/README.md) | Read, write and list files under one root: local path now, `s3://` / `gs://` later | `storage` |

### Components

| Component | What it does | Extra |
| --- | --- | --- |
| [`text_to_structured_data`](src/workflow_lab/components/text_to_structured_data/README.md) | Turn Markdown or plain text into validated Pydantic rows with an LLM; bad or low-confidence rows are returned as rejected, with the reason | `llm` |
| [`web_scraper`](src/workflow_lab/components/web_scraper/README.md) | Fetch a page (including JavaScript-rendered content) as Markdown, HTML or a screenshot; escalates from a local browser (Crawl4AI) to Bright Data when blocked | `scraper` |

Components are plain Python with no workflow-framework imports, so they stay reusable and testable
on their own. Each project's workflow nodes are thin wrappers that call them.

## Planned later (not included yet)

- `nodes/`: LangGraph node factories, once node wrappers start repeating across projects
- `evals/`: run tracing and golden-case tests
- `examples/`: small runnable example workflows

## Develop

Run from the workspace root:

```bash
uv sync
uv run pytest && uv run ruff check .
```

## Testing

| Tier | Where | Runs | Needs |
| --- | --- | --- | --- |
| Unit | `src/workflow_lab/{components,clients}/<name>/tests/unit/` | By default | Nothing: fakes, temp files, local SQLite |
| Integration | `src/workflow_lab/{components,clients}/<name>/tests/integration/` | Only with `-m integration` | Real services and keys from `.env` |

```bash
uv run pytest                                      # unit only (default)
uv run pytest -m integration                       # all integration tests
uv run pytest -m integration packages/workflow-lab/src/workflow_lab/clients/database   # one client
```

- Copy the root `.env.example` to `.env` (workspace root) and fill in what you need.
- `ANTHROPIC_API_KEY` is optional locally: if you are signed in with `ant auth login`, the
  Anthropic SDK uses that sign-in. Set the key for unattended runs (CI or cloud jobs). Claude tests
  use the `require_anthropic_credentials` fixture, which **fails** if neither is available.
- Other integration tests call `require_env("VAR")` (from `packages/workflow-lab/conftest.py`), which **fails** the test
  when a variable is missing, so an unrun test is visible.
- Use dedicated test resources, unique names or prefixes per run, and clean up afterwards.

### Local Postgres for `database` integration tests

```bash
docker run -d --rm --name workflow-lab-test-db -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=workflow_lab_test -p 5432:5432 postgres:17
```

Then put this in `.env` and run
`uv run pytest -m integration packages/workflow-lab/src/workflow_lab/clients/database`:

```
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/workflow_lab_test
```

Stop it with `docker stop workflow-lab-test-db` (`--rm` deletes the container). The tests
create `it_*` tables with a random suffix and drop them afterwards.
