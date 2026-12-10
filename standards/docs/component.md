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

## Layout

```
packages/workflow-lab/src/workflow_lab/components/<name>/
  __init__.py          # public API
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

The four existing components (`db`, `storage`, `text_to_structured_data`, `web_scraper`) predate
this standard: they keep tests in `packages/workflow-lab/tests/` and have a separate `SPEC.md`.
They move to this layout as a follow-up.
