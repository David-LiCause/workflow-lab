# Workflow template

Starter files for a new workflow project in `workflows/`. See
[`../../docs/workflow.md`](../../docs/workflow.md).

```
{{project}}/
  README.md.jinja                  # header + the sections below
  src/{{package}}/
    __init__.py.jinja
    context.py.jinja               # Context: inputs, and the clients built from them
    models.py.jinja                # row models and table names
    {{workflow}}/
      __init__.py.jinja
      graph.py.jinja               # graph and TABLES
      state.py.jinja               # state, with the required errors and metrics fields
      nodes.py.jinja               # thin nodes: call components, return updates
      __main__.py.jinja            # run entry point; prints rows, cost and errors
  tests/
    unit/test_{{workflow}}.py.jinja              # always
    integration/test_{{workflow}}_live.py.jinja  # only when requires_integration_tests: true
  evals/eval_{{workflow}}.py.jinja               # only when requires_evals: true
```

The project `README.md` has a header and these sections:

| Section | Holds |
| --- | --- |
| Header | `requires_integration_tests` and `requires_evals`: which test types apply |
| Description | 2–3 sentences: what it produces and from what |
| Interface | Generated between markers: inputs, graph diagram, output tables |
| Run | The run command and any setup |
| Known limits | Short bullets: gaps and failure modes |

## Using it

1. From the workspace root: `uv init --package workflows/{{project}}`, then
   `uv add --package {{project}} langgraph pydantic python-dotenv "workflow-lab[db,llm,storage]"`
   (the extras the workflow needs).
2. Copy the template's files into `workflows/{{project}}/`, replacing the generated `src/`.
   Replace the placeholders in file names and contents, and drop the `.jinja` suffix. Then
   `uv run ruff check --fix workflows/{{project}} && uv run ruff format workflows/{{project}}`
   (import order depends on the names).
3. Fill in every `TODO`. Give every `Context` field and row model field a description.
4. Keep `tests/integration/` only when `requires_integration_tests: true`, and `evals/` only
   when `requires_evals: true`.
5. Register the graph in `langgraph.json`: add `./workflows/{{project}}` to `dependencies` and
   `"{{package}}.{{workflow}}.graph:graph"` to `graphs`.
6. Generate the README's Interface section:
   `uv run python standards/conformance-tests/workflow_interface.py`.
7. Run `make conformance-test`.

| Placeholder | Meaning | Example |
| --- | --- | --- |
| `{{project}}` | Project folder, kebab-case | `healthtech-news-events` |
| `{{package}}` | Python package: the project in snake_case | `healthtech_news_events` |
| `{{PROJECT}}` | Env var prefix: the project in UPPER_SNAKE_CASE | `HEALTHTECH_NEWS_EVENTS` |
| `{{workflow}}` | Workflow folder, snake_case | `collect` |
| `{{Workflow}}` | The workflow in PascalCase, prefix of its state | `Collect` (`CollectState`) |
| `{{description}}` | 2–3 sentence description | `Tracks funding rounds and layoffs in health tech, from news sites.` |
| `{{requires_integration_tests}}` | Talks to an API, website or database (`true` / `false`) | `true` |
| `{{requires_evals}}` | An AI model produces the output (`true` / `false`) | `true` |

Placeholders use Jinja syntax and files carry the `.jinja` suffix, as in the component template.
