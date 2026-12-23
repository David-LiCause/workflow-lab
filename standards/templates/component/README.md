# Component template

Starter files for a new component in `packages/workflow-lab`. Everything for one component lives
in one folder: code, README, tests and evals. The folder goes in
`packages/workflow-lab/src/workflow_lab/components/`. The `create-component` skill copies from here.

```
{{name}}/
  __init__.py.jinja             # public API: the entry point and its models in __all__
  component_signature.py.jinja  # the entry point's input and output models (Pydantic)
  {{name}}.py.jinja             # the entry point: one function, returns Result[Output]
  README.md.jinja               # header + the sections below
  tests/
    unit/
      test_{{name}}.py.jinja        # unit tests: always
    integration/
      test_{{name}}_live.py.jinja   # only when requires_integration_tests: true
  evals/
    eval_{{name}}.py.jinja   # pydantic-evals: only when requires_evals: true
```

Which of the three apply is set by the README header; see [`../../docs/testing.md`](../../docs/testing.md).

The component `README.md` has a header and these sections:

| Section | Holds |
| --- | --- |
| Header | `requires_integration_tests` and `requires_evals`: which test types apply |
| Description | 2–3 sentences: what it does and why |
| Use cases | When to reach for it |
| Interface | Generated from the code between markers: signature, docstring, input and output fields |
| Dependencies | Extra to install, its packages, other components used, env vars and services |
| Example | Minimal usage |
| Using it in LangGraph | A thin node wrapper and the `add_node` line |

## Using it

1. Copy `{{name}}/` into `packages/workflow-lab/src/workflow_lab/components/`.
2. Replace the placeholders in file names and contents, and drop the `.jinja` suffix.
3. Fill in every `TODO`. Give every model field a description.
4. Keep `tests/integration/` only when `requires_integration_tests: true`, and `evals/` only
   when `requires_evals: true`.
5. Generate the README's Interface section:
   `uv run python standards/conformance-tests/component_interface.py`.
6. Run `make conformance-test`.

| Placeholder | Meaning | Example |
| --- | --- | --- |
| `{{name}}` | Component name, snake_case; also the name of its function | `web_scraper` |
| `{{Name}}` | The name in PascalCase, the prefix of its models | `WebScraper` (`WebScraperInput`, `WebScraperOutput`) |
| `{{description}}` | 2–3 sentence description | `Fetch pages as Markdown or HTML. Escalates to a fallback backend when blocked.` |
| `{{requires_integration_tests}}` | Talks to an API, website or database (`true` / `false`) | `true` |
| `{{requires_evals}}` | An AI model produces the output (`true` / `false`) | `false` |

Placeholders use Jinja syntax and files carry the `.jinja` suffix, the conventions Copier uses, so
the template can move to Copier later. The suffix also keeps pytest and ruff from picking up the
unfilled Python files.
