# Client template

Starter files for a new client in `packages/workflow-lab`. Everything for one client lives in one
folder: code, README and tests. The folder goes in
`packages/workflow-lab/src/workflow_lab/clients/`. See [`../../docs/client.md`](../../docs/client.md).

```
{{name}}/
  __init__.py.jinja   # public API: the client class, plus any models and errors, in __all__
  {{name}}.py.jinja   # the client class: constructor (configuration) + public methods
  README.md.jinja     # header + the sections below
  tests/
    unit/
      test_{{name}}.py.jinja        # unit tests: always
    integration/
      test_{{name}}_live.py.jinja   # only when requires_integration_tests: true
```

Clients have no evals: evals belong to the components that use them.

The client `README.md` has a header and these sections:

| Section | Holds |
| --- | --- |
| Header | `requires_integration_tests`: whether integration tests apply |
| Description | 2–3 sentences: what it connects to and why |
| Use cases | When to reach for it |
| Interface | Generated from the code between markers: constructor, methods, models and errors |
| Dependencies | Extra to install, its packages, env vars and services |
| Example | Minimal usage |
| Using it in LangGraph | Built once on `Context`, used by a node through `runtime.context` |

## Using it

1. Copy `{{name}}/` into `packages/workflow-lab/src/workflow_lab/clients/`.
2. Replace the placeholders in file names and contents, and drop the `.jinja` suffix.
3. Fill in every `TODO`. Give the class and every public method a docstring.
4. Keep `tests/integration/` only when `requires_integration_tests: true`.
5. Generate the README's Interface section:
   `uv run python standards/conformance-tests/client_interface.py`.
6. Run `make conformance-test`.

| Placeholder | Meaning | Example |
| --- | --- | --- |
| `{{name}}` | Client name, snake_case; also the folder and module name | `database` |
| `{{Name}}` | The client class: the name in PascalCase (acronyms in capitals) | `Database`, `LLM` |
| `{{description}}` | 2–3 sentence description | `Store and read Pydantic rows in a SQL database. SQLite locally, Postgres in production.` |
| `{{requires_integration_tests}}` | Talks to an API, website or database (`true` / `false`) | `true` |

Placeholders use Jinja syntax and files carry the `.jinja` suffix, as in the component template.
