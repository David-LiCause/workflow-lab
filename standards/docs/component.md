# Components

A component is a reusable piece of plain Python in `packages/workflow-lab` that workflow nodes
call. New components start from the template in
[`../templates/component/`](../templates/component/).

## Rules

- **Plain Python.** Components never import `langgraph`. A workflow node is a thin wrapper that
  reads state, calls the component and returns a state update.
- **Public API in `__init__.py`.** Everything callers use is exported there and listed in
  `__all__`.
- **One folder per component.** Code, README, tests and evals live together.
- **Standard interface.** Each public function takes one input, a Pydantic model, and returns
  `Result[Output]` from `workflow_lab.metrics`: the output (a Pydantic model) plus `Metrics`.

## Metrics

Every component call returns the same `Metrics`, so cost and efficiency can be compared and
totalled across components and workflow runs:

| Field | Meaning |
| --- | --- |
| `cost_usd` | Total cost of all services called, in USD |
| `duration_s` | Wall-clock time of the call, in seconds |
| `llm_calls` | Number of LLM requests |
| `input_tokens`, `output_tokens` | LLM tokens, all calls |
| `service_calls` | Requests per outside service, e.g. `{"brightdata": 3}` |

Every field is always reported. A field that doesn't apply is zero: a component that calls no
paid service reports `cost_usd=0.0`.

## Layout

```
packages/workflow-lab/src/workflow_lab/components/<name>/
  __init__.py          # public API
  models.py            # input and output types
  <name>.py            # implementation (more modules if needed)
  README.md            # header + sections below
  tests/
    unit/              # always
    integration/       # only when requires_integration_tests: true
  evals/               # only when requires_evals: true
```

## README

The README header says which test types apply:

```yaml
---
requires_integration_tests: true   # talks to an API, website or database
requires_evals: false              # an AI model produces the output
---
```

Sections, in order: **Description** (2–3 sentences), **Use cases**, **Interface**,
**Dependencies**, **Example**, **Using it in LangGraph**.

## Dependencies

- Third-party packages go in an optional extra in `packages/workflow-lab/pyproject.toml`.
  Workflows install the extras they need, e.g. `workflow-lab[db,llm]`.
- Import optional packages inside the component, and raise `ImportError` naming the extra to
  install if missing.
- The README's Dependencies section lists the extra, its packages, other components used, and env
  vars or services needed.

## Tests and evals

See [`testing.md`](testing.md) for when each type applies and the rules for each.

## Status

All four components (`db`, `storage`, `text_to_structured_data`, `web_scraper`) follow this layout
and pass `make conformance-test`. Still to do: `db`, `storage` and `web_scraper` are classes, so
they don't use the one-input `Result` interface yet, and each keeps its rules in a separate
`SPEC.md`.
