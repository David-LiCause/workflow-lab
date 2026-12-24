# workflow-lab

A workspace for building agentic workflows: reusable components, and LangGraph workflows built
from them.

## Layout

```
clients/      # shared connections to outside systems: database, LLM, file storage
components/   # reusable functions that workflow nodes call, plus metrics.py (Result, Metrics)
workflows/    # LangGraph workflows built from the components, one package per project
apps/         # web app: workflow results and component catalog (see apps/README.md)
dev/          # developer tools: marimo notebooks for querying workflow data (dev/notebooks/)
data/         # git-ignored: workflow data from local runs (see "Workflow data")
```

| Part | Status | What it holds |
| --- | --- | --- |
| [`clients/`, `components/`](#clients-and-components) | Done | Plain Python with no LangGraph imports, so they can be reused and tested on their own |
| [`workflows/health-ai-research-digest`](workflows/health-ai-research-digest/README.md) | In progress | Weekly digest of new health AI research: fetches arXiv papers, structures each abstract with an LLM, and writes a summary by clinical area |
| [`workflows/healthtech-news-events`](workflows/healthtech-news-events/README.md) | Done | Tracks health tech industry news (funding rounds, acquisitions, IPOs, layoffs) scraped from news sites into a database |
| [`workflows/irl-events-digest`](workflows/irl-events-digest/README.md) | In progress | Collects the next 7 days of events from 12 Boston-area calendars into a database; the email comes later |
| [`apps/`](apps/README.md) | In progress | Read-only web app: each workflow's results (dashboards, tables, graph) and the component catalog. Runs come later; until then, use LangGraph Studio (see "View and debug workflows") |

Each folder under `workflows/` and `apps/` is a uv workspace member with its own
`pyproject.toml` (except `apps/web`, a Node project). Adding one is just creating the folder; they share one `uv.lock` and `.env`.

## Clients and components

### Clients

| Client | What it does | Extra |
| --- | --- | --- |
| [`database`](clients/database/README.md) | Store and read Pydantic rows in a SQL database: SQLite now, Postgres later by changing the URL | `db` |
| [`llm`](clients/llm/README.md) | Claude through the Anthropic API: text and structured replies | `llm` |
| [`storage`](clients/storage/README.md) | Read, write and list files under one root: local path now, `s3://` / `gs://` later | `storage` |

### Components

| Component | What it does | Extra |
| --- | --- | --- |
| [`email_sender`](components/email_sender/README.md) | Send one email, plain text and optional HTML, to one recipient over SMTP (Gmail by default) | none |
| [`text_to_structured_data`](components/text_to_structured_data/README.md) | Turn Markdown or plain text into validated Pydantic rows with an LLM; bad or low-confidence rows are returned as rejected, with the reason | `llm` |
| [`web_scraper`](components/web_scraper/README.md) | Fetch a page (including JavaScript-rendered content) as Markdown, HTML or a screenshot; escalates from a local browser (Crawl4AI) to Bright Data when blocked | `scraper` |

Import them by folder from anywhere in the workspace, e.g. `from clients.llm import LLM`. This works
because `uv sync` installs the root project, which is only for local use and is never published. The
extras are in the root `pyproject.toml`; each workflow lists the ones it needs, e.g.
`workflow-lab[db,llm]`.

## Workflows

Each project under `workflows/` is one package with one LangGraph graph per workflow:

```
workflows/<project>/
  src/<package>/
    context.py        # Context: plain settings (storage root, db URL, ...) → storage, db
    models.py         # row models and tables shared by the project's workflows
    <workflow>/       # e.g. discovery/, later enrichment/
      state.py        # typed state; lists written by parallel nodes get a reducer
      nodes.py        # one function per node: read state, call a component, return an update
      graph.py        # wires the nodes; exports the compiled `graph`
      __main__.py     # run entry point
  tests/
```

- Nodes get their services from LangGraph's runtime context (`runtime.context`), not globals, so
  tests point them at temp folders.
- Run a workflow from the workspace root: `uv run python -m <package>.<workflow>`.
- Code that becomes useful across projects moves into `components/` or `clients/`.

## View and debug workflows

LangGraph Studio is the tool for now. From the workspace root:

```bash
make studio        # runs `uv run langgraph dev --allow-blocking` on http://127.0.0.1:2024
```

Studio shows each graph registered in `langgraph.json`, runs it, and shows the state after each
node. Its web UI needs a free LangSmith login; graphs still run locally, against the same `data/`
folder as the CLI. Runs started in Studio use the `Context` defaults (env vars, then `data/`)
unless you set context values in Studio's assistant settings.

To add a workflow to Studio, add its package to `dependencies` and its graph to `graphs` in
`langgraph.json`, as `"<package>.<workflow>.graph:graph"`. Context must stay JSON-serializable:
plain settings, with nodes opening services from them.

To print a graph without Studio:

```bash
uv run python -c "from <package>.<workflow>.graph import graph; print(graph.get_graph().draw_mermaid())"
```

## Browse results in the app

```bash
npm --prefix apps/web install   # once
make app                        # API on :8000, web app on http://127.0.0.1:5173
```

## Query workflow data

```bash
make notebook      # opens dev/notebooks/explore.py in marimo
```

The notebook attaches every workflow's database read-only to marimo's built-in DuckDB engine,
one database per workflow: SQLite files in `data/db/<workflow>/`, plus any
`<WORKFLOW>_DATABASE_URL` in `.env` (SQLite or Postgres). Browse tables in marimo's Data Sources
panel and query them in SQL cells as `<database>.<table>`; tables from different workflows can be
joined. Add notebooks alongside it; they're plain `.py` files and hold no data.

## Workflow data

Workflow code is committed. The data a workflow reads and writes is not: locally it lives in the
git-ignored `data/` folder, split by type so it maps onto cloud storage and a cloud database.

```
data/
  storage/<workflow>/     # files: reports, snapshots, extraction cache, run logs → later a bucket
  db/<workflow>/<name>.db # SQLite database → later Postgres
```

Each workflow gets two settings, with these local defaults:

| Setting | Default | Used by |
| --- | --- | --- |
| `<WORKFLOW>_STORAGE_ROOT` | `data/storage/<workflow>` | `Storage(root)` |
| `<WORKFLOW>_DATABASE_URL` | `sqlite:///data/db/<workflow>/<name>.db` | `Database(url)` |

To move a workflow to the cloud, set both in `.env` (for example `s3://my-bucket/<workflow>` and a
Supabase URL). The code does not change. The defaults are relative paths, so run workflows from the
workspace root. `data/` exists only in this clone, so back it up if you need it.

## Develop

```bash
uv sync --all-packages           # all members + dev tools
cp .env.example .env             # then fill in what you need
uv run pytest                    # unit tests (integration: add -m integration)
uv run ruff check . && uv run ruff format .
```

### Testing

| Tier | Where | Runs | Needs |
| --- | --- | --- | --- |
| Unit | `{components,clients}/<name>/tests/unit/` | By default | Nothing: fakes, temp files, local SQLite |
| Integration | `{components,clients}/<name>/tests/integration/` | Only with `-m integration` | Real services and keys from `.env` |

```bash
uv run pytest                                      # unit only (default)
uv run pytest -m integration                       # all integration tests
uv run pytest -m integration clients/database   # one client
```

- Copy the root `.env.example` to `.env` (workspace root) and fill in what you need.
- `ANTHROPIC_API_KEY` is optional locally: if you are signed in with `ant auth login`, the
  Anthropic SDK uses that sign-in. Set the key for unattended runs (CI or cloud jobs). Claude tests
  use the `require_anthropic_credentials` fixture, which **fails** if neither is available.
- Other integration tests call `require_env("VAR")` (from `conftest.py`), which **fails** the test
  when a variable is missing, so an unrun test is visible.
- Use dedicated test resources, unique names or prefixes per run, and clean up afterwards.

#### Local Postgres for `database` integration tests

```bash
docker run -d --rm --name workflow-lab-test-db -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=workflow_lab_test -p 5432:5432 postgres:17
```

Then put this in `.env` and run
`uv run pytest -m integration clients/database`:

```
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/workflow_lab_test
```

Stop it with `docker stop workflow-lab-test-db` (`--rm` deletes the container). The tests
create `it_*` tables with a random suffix and drop them afterwards.

### Pull request checks

| Workflow | Runs | Does |
| --- | --- | --- |
| [`ci.yml`](.github/workflows/ci.yml) | Every pull request | Lint, unit tests, conformance tests |
| [`standards-gate.yml`](.github/workflows/standards-gate.yml) | Every pull request to `main` | Waits for manual approval when `standards/`, `.github/`, `.agents/` or `.claude/` changes |
| [`integration.yml`](.github/workflows/integration.yml) | By hand, from the Actions tab | Integration tests, which call live and paid services |

### Skills

Work on this repo goes through these skills (`.agents/skills/`). Clients are created by hand, from
their [template](standards/templates/client/README.md).

| Skill | Does |
| --- | --- |
| `create-prd-and-tdd` | Turns an idea into a PRD, then a technical design doc (TDD) and GitHub issues |
| `create-component`, `create-workflow` | Build a new one from its template, tests first |
| `revise-component`, `revise-workflow` | Change what one does, or improve its eval results |
| `build-next-issue` | Runs daily: makes the changes you requested on its open pull requests or, if there are none, builds the oldest `[AI]` issue and opens a pull request for it |

Issue titles start with who does the work. `[AI]` means scoped and OK to build now; everything else
is `[Human]`. The daily pull requests stack, each on the one before, so merge them from the bottom
up with merge commits. To request a change, comment on the pull request. If an issue gets a
`blocked` label, answer the question in its comments and remove the label.
