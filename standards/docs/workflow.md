# Workflows

A workflow is a LangGraph graph that calls components to do its work. Workflows live in
`workflows/`, one project folder per topic; a project holds one or more workflows. New projects
start from the template in [`../templates/workflow/`](../templates/workflow/).

## Rules

- **Nodes are thin.** A node reads state, gets clients from `runtime.context`, calls components
  and returns a partial state update. Logic beyond that goes in a plain module next to
  `nodes.py`, or becomes a component.
- **Clients live on `Context`, never in state.** State holds plain data only.
- **Every run reports `errors` and `metrics`.** Expected failures (a page that won't load) go in
  `errors` and the run carries on. Each component call's `Result.metrics` goes in `metrics`.
- **Writes are idempotent.** Tables are upserted by key, so rerunning a day is harmless.
- **Registered.** Every graph is listed in `langgraph.json`, which Studio and the web app read.

## Interface

The interface is defined once, in code. The README's Interface section is generated from it.

| Part | Where | What it is |
| --- | --- | --- |
| Inputs | `Context` in `context.py` | Run settings: plain, JSON-serializable fields, each with a description |
| Graph | `graph` in `<workflow>/graph.py` | The compiled graph, built with `context_schema=Context` |
| Outputs | `TABLES` in `<workflow>/graph.py` | Table name → row model, for every table the workflow writes |

```python
# context.py
class Context(BaseModel):
    storage_root: str = Field(
        default_factory=..., description="Files. Default: $X_STORAGE_ROOT, ..."
    )
    database_url: str = Field(
        default_factory=..., description="Tables. Default: $X_DATABASE_URL, ..."
    )

    @cached_property
    def database(self) -> Database:  # clients: built once per run from the settings
        return Database(self.database_url)


# <workflow>/graph.py
graph = builder.compile()
TABLES: dict[str, type[BaseModel]] = {"events": Event, "review_queue": ReviewItem}
```

- **`Context`** has `storage_root` and `database_url`, each falling back to
  `<PROJECT>_STORAGE_ROOT` / `<PROJECT>_DATABASE_URL`, then to a path under `data/`.
- **Table models** have a docstring that names the key (`Key: ``key``.`), and every field has a
  description.
- **State** is a `TypedDict` of plain data. It always has these two fields:

  ```python
  errors: Annotated[list[str], operator.add]
  metrics: Annotated[list[Metrics], operator.add]  # one per component call
  ```

  Any other field written by nodes that run in parallel needs a reducer too.

Generate the README's Interface section (inputs, then each workflow's graph and output tables)
between its markers:

```bash
uv run python standards/conformance-tests/workflow_interface.py
```

The conformance tests fail when it is out of date.

### Checking another repo's workflows

A repo that includes this one as a Git submodule (for example, a private repo of workflows) can
run the same checks on its own `workflows/` and `langgraph.json`. Set `WORKFLOW_ROOT` to its root
and run the tests from there, so its workflow packages can be imported:

```bash
WORKFLOW_ROOT=. uv run pytest workflow-lab/standards/conformance-tests/test_workflows.py -q
WORKFLOW_ROOT=. uv run python workflow-lab/standards/conformance-tests/workflow_interface.py
```

`workflow-lab/` is the submodule's path. The standards and README template still come from the
submodule. `langgraph.json` paths are relative to that repo, so each project is listed as
`./workflows/<project>`, beside any other entries it needs. Left unset, `WORKFLOW_ROOT` is this
repo.

## Layout

```
workflows/<project>/
  README.md
  pyproject.toml
  src/<package>/            # <project> in snake_case
    context.py              # Context: inputs, and the clients built from them
    models.py               # row models and table names
    <workflow>/             # one folder per graph
      graph.py              # graph and TABLES
      state.py              # the state TypedDict
      nodes.py              # one function per node
      __main__.py           # run: uv run python -m <package>.<workflow>
      sources.py            # optional: the inputs the graph fans out over (sites, reports)
  tests/
    unit/                   # always
    integration/            # only when requires_integration_tests: true
  evals/                    # only when requires_evals: true; eval_<workflow>.py per workflow
```

Most workflows have the same shape: one node per source, run in parallel, then `merge`, then
`export`. Start from it unless the work needs something else.

## README

One screen. A reviewer should learn what goes in, what comes out, and what can go wrong.

```yaml
---
requires_integration_tests: true   # talks to an API, website or database
requires_evals: true               # an AI model produces the output
---
```

Sections, in order:

| Section | Holds |
| --- | --- |
| **Description** | 2–3 sentences: what it produces and from what |
| **Interface** | Generated: inputs, graph diagram, output tables |
| **Run** | The run command, and any setup (credentials, browser) |
| **Known limits** | Short bullets: gaps and failure modes a reader of the output should know |

## Tests and evals

See [`testing.md`](testing.md) for the rules for each type.

- **Unit tests** run the real graph with fakes: `MockLLM`, a `tmp_path` storage root and a
  SQLite file. Test each node's logic, then one full `graph.invoke`.
- **Integration tests** run one source against the real service.
- **Evals** run the whole graph on saved inputs (page snapshots, report files) and score the
  rows it writes with code checks: expected rows found, no duplicates, fields right. LLM steps
  inside components are scored by the components' own evals.

## Status

None of the three projects meets this standard yet; the workflow conformance tests list what each
needs.
