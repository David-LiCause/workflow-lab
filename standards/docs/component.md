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
- **One entry point.** Each component does one operation, through one public function. See
  [Interface](#interface).
- **Resources are clients, not components.** Anything that holds state across calls (an LLM, a
  database connection, a browser) is a client in `workflow_lab/clients/`: built once by the
  workflow and passed in. See
  [`client.md`](client.md).

## Interface

The interface is defined once, in code: the entry point's signature and its two models. Nothing
else defines it. The README's Interface section is generated from it.

```python
# text_to_structured_data/component_signature.py
class TextToStructuredDataInput(BaseModel):
    text: str = Field(description="Markdown or plain text to extract rows from.")
    min_confidence: float = Field(0.5, ge=0, le=1, description="Rows below this are rejected.")


class TextToStructuredDataOutput(BaseModel):
    rows: list[Row] = Field(description="Accepted rows, in text order.")


# text_to_structured_data/text_to_structured_data.py
def text_to_structured_data(
    input: TextToStructuredDataInput, *, llm: LLM
) -> Result[TextToStructuredDataOutput]:
    """Turn text into validated rows using an LLM."""
```

- **One function in `__all__`.** The other exports are Pydantic models and exceptions only. A
  component that needs several operations is several components.
- **Named the same as the component.** The `web_scraper` component's function is
  `web_scraper()`, and its models are `WebScraperInput` and `WebScraperOutput`. Workflows and
  LangGraph nodes call it by that one name.
- **Sync, with a docstring.** The docstring goes into the README.
- **First parameter: the input**, a Pydantic model of plain data. It must have a JSON schema, so it
  can be a cache key, a tool schema and an eval case.
- **Other parameters are keyword-only and typed**: clients (`llm: LLM`) and other objects that
  aren't data, such as a model class. Workflows pass real clients; tests pass fakes.
- **Returns `Result[Output]`** from `workflow_lab.metrics`: the output (a Pydantic model of plain
  data) plus `Metrics`.
- **Every field of the input and output models has a description.**
- **Errors:** expected failures (a rejected row, a blocked page) are part of the output. Unexpected
  ones raise.

Generate the README's Interface section (signature, docstring, and a table of each model's fields
with type, default and description) between its markers:

```bash
uv run python standards/conformance-tests/component_interface.py
```

The conformance tests fail when it is out of date.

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
  __init__.py             # public API
  component_signature.py  # input and output types (Pydantic)
  <name>.py               # the entry point
  README.md               # header + sections below
  tests/
    unit/                 # always
    integration/          # only when requires_integration_tests: true
  evals/                  # only when requires_evals: true
```

### Splitting a large component

When a component's logic is too large for `<name>.py`, split it by responsibility:

```
web_scraper/
  __init__.py
  component_signature.py
  web_scraper.py          # entry point: thin, calls the modules below
  validation.py           # one module per job
  config.py
  backends/               # a subfolder once several modules belong together
    crawl4ai.py
    brightdata.py
```

- **Flat first.** Add modules next to `<name>.py`, each named for its job (`validation.py`,
  `chunking.py`). Not `utils.py` or `helpers.py`.
- **Subfolder when a group forms.** When several modules are parts or variants of one thing, move
  them into a subfolder named for it (`backends/`).
- **The entry point stays thin.** `<name>.py` calls into the other modules, so the main flow reads
  in one place.
- **`__all__` is the boundary.** Every other module is internal. Code outside the component imports
  only from the package (`workflow_lab.components.<name>`).

## README

The README header says which test types apply:

```yaml
---
requires_integration_tests: true   # talks to an API, website or database
requires_evals: false              # an AI model produces the output
---
```

Sections, in order: **Description** (2–3 sentences), **Use cases**, **Interface** (generated,
between markers), **Dependencies**, **Example**, **Using it in LangGraph**.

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

Neither component (`text_to_structured_data`, `web_scraper`) meets the interface rules yet, so the
interface conformance tests fail for them:

- `text_to_structured_data`: its function is `extract()`, not `text_to_structured_data()`; it
  carries `llm` and `row_model` inside its input; and it has no generated Interface section.
- `web_scraper`: a class with several methods. It needs a single-function component, with any
  shared connection (the browser) moved into a client.
