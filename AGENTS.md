# workflow-factory

A workspace for building agentic workflows: reusable components, and LangGraph workflows built
from them.

## Layout

```
clients/      # shared connections to outside systems: database, LLM, file storage
components/   # reusable functions that workflow nodes call, plus metrics.py (Result, Metrics)
workflows/    # LangGraph workflows built from the components, one package per project
apps/         # web app: workflow results, component and client catalogs (see apps/README.md)
standards/    # written standards, templates and conformance tests (see standards/AGENTS.md)
utils/        # the repo's own tooling: the scripts behind `make coverage`, `make integration-test`,
              #   `make evals` and `make run-workflow`, and metrics/, which saves their results
infrastructure/  # settings for hosted services: supabase/ (settings and database migrations)
dev/          # marimo notebooks for querying workflow data (dev/notebooks/)
data/         # git-ignored: workflow data from local runs (see "Workflow data")
```

| Part | Status | What it holds |
| --- | --- | --- |
| [`clients/`, `components/`](#clients-and-components) | Done | Plain Python with no LangGraph imports, so they can be reused and tested on their own |
| [`workflows/health-ai-research-digest`](workflows/health-ai-research-digest/README.md) | In progress | Weekly digest of new health AI research: fetches arXiv papers, structures each abstract with an LLM, and writes a summary by clinical area |
| [`workflows/healthtech-news-events`](workflows/healthtech-news-events/README.md) | Done | Tracks health tech industry news (funding rounds, acquisitions, IPOs, layoffs) scraped from news sites into a database |
| [`workflows/irl-events-digest`](workflows/irl-events-digest/README.md) | In progress | Emails the next 7 days of events from 12 Boston-area calendars, and saves them to a database |
| [`apps/`](apps/README.md) | In progress | Read-only web app: each workflow's results (dashboards, tables, graph) and the component and client catalogs. Runs come later; until then, use LangGraph Studio (see "View and debug workflows") |

Each folder under `workflows/` and `apps/` is a uv workspace member with its own
`pyproject.toml` (except `apps/web`, a Node project). Adding one is just creating the folder; they share one `uv.lock` and `.env`.

## Clients and components

### Clients

| Client | What it does | Extra |
| --- | --- | --- |
| [`database`](clients/database/README.md) | Store and read Pydantic rows in a SQL database: SQLite now, Postgres later by changing the URL | `db` |
| [`llm`](clients/llm/README.md) | Claude, OpenAI, Gemini and other models, through OpenRouter: text, structured and web-search replies | `llm` |
| [`storage`](clients/storage/README.md) | Read, write and list files under one root: a local path or `s3://` (such as Supabase Storage) now, `gs://` later | `storage` |

### Components

| Component | What it does | Extra |
| --- | --- | --- |
| [`email_sender`](components/email_sender/README.md) | Send one email, plain text and optional HTML, to one recipient through AgentMail | `email` |
| [`fda_device_clearances`](components/fda_device_clearances/README.md) | Find the medical devices the FDA has cleared or approved for a company, with a match confidence for each | `fda` |
| [`sec_form_d`](components/sec_form_d/README.md) | Find a company's SEC Form D filings, its notices of money raised privately, with a match confidence for each | `sec` |
| [`text_to_structured_data`](components/text_to_structured_data/README.md) | Turn Markdown or plain text into validated Pydantic rows with an LLM; bad or low-confidence rows are returned as rejected, with the reason | `llm` |
| [`web_research`](components/web_research/README.md) | Answer a question from the web, with the sources of the answer; says why when none is found | `llm` |
| [`web_scraper`](components/web_scraper/README.md) | Fetch a page (including JavaScript-rendered content) as Markdown, HTML or a screenshot; escalates from a local browser (Crawl4AI) to Bright Data when blocked | `scraper` |

Import them by folder from anywhere in the workspace, e.g. `from clients.llm import LLM`. This works
because `uv sync` installs the root project, which is only for local use and is never published. The
extras are in the root `pyproject.toml`; each workflow lists the ones it needs, e.g.
`workflow-factory[db,llm]`.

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
| Integration | `{components,clients,workflows}/<name>/tests/integration/` | Only with `-m integration` | Real services and keys from `.env` |
| Evals | `{components,workflows}/<name>/evals/` | By hand | `OPENROUTER_API_KEY`; each run costs money |

```bash
uv run pytest                                      # unit only (default)
uv run pytest -m integration                       # all integration tests
make coverage                                      # unit tests; saves results and coverage per folder
make coverage name=llm                             # the same, for one (a workflow includes what it uses)
make integration-test name=database                # one client, component or workflow
make evals name=web_research                       # one component or workflow
make run-workflow name=irl-events-digest           # one whole workflow, with its default settings
```

The last three call real, often paid services, and save their results, time and cost. `make evals` prints each case, then the number of cases, average scores and total cost. Targets are read from the tables in each README. `make run-workflow` uses temporary storage and sends no email. To turn off an integration test for now, mark it `pytest.mark.skip(reason="Disabled for now: ...")` and say so in the README, on a line starting `**Disabled for now:**`. Integration tests report a cost with pytest's `record_property("cost_usd", ...)`. If a client,
component and workflow share a name, give the folder: `name=components/web_research`. Without a name,
either command lists what it can run.

Each client, component and workflow is measured by its own unit tests only. `make coverage` saves to `data/db/metrics/metrics.db` on your machine. Each merge to `main`, and the
app's Run tests button, run it in GitHub Actions, which saves to Supabase. The app starts the other three in GitHub Actions too, but nothing runs them automatically. Metrics tables are defined in `utils/metrics/store.py` and in
`infrastructure/supabase/migrations/`; change both together. Run the Supabase CLI from the root with
`supabase --workdir infrastructure <command>`.

- Copy the root `.env.example` to `.env` (workspace root) and fill in what you need.
- Every LLM call goes through OpenRouter with one key, `OPENROUTER_API_KEY`. The key's daily limit
  caps LLM spending for the whole project. When it's reached, calls raise `BudgetExceededError`: stop,
  don't retry. It resets at midnight UTC. Tests that call an LLM use the `require_openrouter_key`
  fixture, which **fails** without the key.
- Run the integration tests and evals a change needs, without asking:
  [when to run them](standards/docs/testing.md#when-to-run-integration-tests-and-evals). The budget is
  $1 a day in total, and ideally the actual spend comes in much lower.
- Spending limits for every paid service, and what to do when one is reached:
  [`docs/cost-controls.md`](docs/cost-controls.md).
- Other integration tests call `require_env("VAR")` (from `conftest.py`), which **fails** the test
  when a variable is missing, so an unrun test is visible.
- Use dedicated test resources, unique names or prefixes per run, and clean up afterwards.

#### Local Postgres for `database` integration tests

```bash
docker run -d --rm --name workflow-factory-test-db -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=workflow_factory_test -p 5432:5432 postgres:17
```

Then put this in `.env` and run
`uv run pytest -m integration clients/database`:

```
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/workflow_factory_test
```

Stop it with `docker stop workflow-factory-test-db` (`--rm` deletes the container). The tests
create `it_*` tables with a random suffix and drop them afterwards.

### GitHub Actions

| Workflow | Runs | Does |
| --- | --- | --- |
| [`pr-checks.yml`](.github/workflows/pr-checks.yml) | Every pull request | Calls `unit-tests.yml`, without saving anything |
| [`pr-manual-approval-gate.yml`](.github/workflows/pr-manual-approval-gate.yml) | Every pull request to `main` | Waits for manual approval when `standards/`, `.github/`, `.agents/`, `.claude/` or the root `README.md` changes |
| [`unit-tests.yml`](.github/workflows/unit-tests.yml) | Pull requests, every merge to `main`, and the app's Run tests button | Lint, formatting, conformance tests and unit tests. After a merge, also saves test results and coverage to Supabase. From the app, runs and saves one folder's unit tests only |
| [`integration-tests.yml`](.github/workflows/integration-tests.yml) | Only by hand | Integration tests of one client, component or workflow |
| [`evals.yml`](.github/workflows/evals.yml) | Only by hand | Evals of one component or workflow |
| [`run-workflow.yml`](.github/workflows/run-workflow.yml) | Only by hand | One whole workflow, with its default settings |

The last three are started from the app or the Actions tab, and save their results, time and cost to Supabase. They can cost money, so they share a queue: one runs at a time and the rest wait. Each file lists the secrets it needs.

### Skills

Work on this repo goes through these skills (`.agents/skills/`).

| Skill | Does |
| --- | --- |
| `create-prd-and-tdd` | Turns an idea into a PRD, then a technical design doc (TDD) and GitHub issues |
| `create-client`, `create-component`, `create-workflow` | Build a new one from its template, tests first |
| `revise-client` | Change what a client does, without breaking what uses it |
| `revise-component`, `revise-workflow` | Change what one does, or improve its eval results |
| `build-next-issue` | Runs daily: makes the changes you requested on its open pull requests or, if there are none, builds the oldest `[AI]` issue and opens a pull request for it |
| `build-next-project` | Started by hand: builds the `[AI]` tasks of the oldest PRD one at a time, each with `build-next-issue` in its own subagent, and keeps a status comment on the PRD |

The `impeccable` design skill (`.claude/skills/impeccable/`) is only for front-end work in `apps/web/`.
Don't use it for anything else.

There are three kinds of issue, each with a [template](.github/ISSUE_TEMPLATE/):

| Title | What it is |
| --- | --- |
| `PRD: …` | What to build and why, plus the technical design. Its tasks are sub-issues |
| `[AI] …` | One pull request of work, scoped and OK to build now. |
| `[Human] …` | Everything else, as one narrow task: granting access, adding a key, or changing protected files such as `.github/` or `standards/` |

The daily pull requests stack, each on the one before, so merge them from the bottom
up with merge commits. To request a change, comment on the pull request. If an issue gets a
`blocked` label, answer the question in its comments. The next run removes the label.
