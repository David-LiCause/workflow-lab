# apps

The workflow-lab app: a read-only web UI with two tabs, **Workflows** (each workflow's results)
and **Components** (the component catalog and its evals).

```
api/   # FastAPI, uv workspace member (workflow-lab-api)
web/   # React + Vite + TypeScript + Tailwind, Tremor components; Node project, not a uv member
```

```bash
npm --prefix apps/web install   # once
make app                        # API on :8000, web on http://127.0.0.1:5173 (proxies /api)
uv run pytest apps/api          # API tests
npm --prefix apps/web run build # typecheck + build
```

## Contracts

Every route has a response model in `api/src/workflow_lab_api/contracts/`, mirrored as
TypeScript types (with TanStack Query hooks) in `web/src/api/`. Change both sides together.

| Route | Response |
| --- | --- |
| `GET /api/health` | `{"status": "ok"}` |
| `GET /api/workflows` | `WorkflowSummary[]` |
| `GET /api/workflows/{id}` | `WorkflowDetail` |
| `GET /api/workflows/{id}/tables/{table}?page&page_size&search` | `TableRows` |
| `GET /api/components` | `ComponentSummary[]` |
| `GET /api/components/{name}` | `ComponentDetail` |
| `GET /api/components/{name}/evals` | `ComponentEvals` (`status: "not_built"` until evals exist) |

The workflows and components routes are stubs that return sample data until each stream builds
them.

## File ownership

Each tab is built by one stream; it edits only its own files. Shared files change only by
agreement.

| Owner | Files |
| --- | --- |
| Workflows | `api/src/workflow_lab_api/{contracts,routes}/workflows.py`, `api/src/workflow_lab_api/workflows/` (new modules), `api/tests/test_workflows*.py`, `web/src/api/workflows.ts`, `web/src/pages/workflows/` |
| Components | `api/src/workflow_lab_api/{contracts,routes}/components.py`, `api/src/workflow_lab_api/components/` (new modules), `api/tests/test_components*.py`, `web/src/api/components.ts`, `web/src/pages/components/` |
| Shared | `api/src/workflow_lab_api/main.py` (router registration), `api/tests/test_health.py`, `api/pyproject.toml`, `web/src/App.tsx` (routes), `web/src/main.tsx`, `web/src/components/layout/`, `web/src/components/NotBuilt.tsx`, `web/src/components/tremor/`, `web/src/lib/`, `web/package.json`, `Makefile`, root `pyproject.toml` |

- Tremor components are copied from [tremor.so](https://tremor.so) into `web/src/components/tremor/`
  (they import `cx` from `@/lib/utils`). A stream may add new ones there; don't edit existing ones.
- `api/pyproject.toml` and `web/package.json` are shared: add dependencies with `uv add --package
  workflow-lab-api` / `npm --prefix apps/web install`, and expect to resolve lockfile conflicts at
  merge.
- Use `NotBuilt` for any view whose backend doesn't exist yet.
