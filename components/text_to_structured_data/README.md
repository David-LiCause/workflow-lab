---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# text_to_structured_data

## Description

Turn Markdown or plain text into validated Pydantic rows using an LLM. Works for any text and any
row model. Rows that fail validation or have low confidence come back in `rejected` with the
reason, not silently dropped. Rules are in [SPEC.md](SPEC.md).

## Use cases

- Turn scraped pages, abstracts or notes into typed rows (companies, events, paper findings) defined
  by a Pydantic model.
- Keep rows that fail validation or have low confidence, with the reason, so they can go to a review
  queue instead of being lost.

## Interface

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

```python
def text_to_structured_data(
    input: TextToStructuredDataInput,
    *,
    row_model: type[T],
    llm: LLM,
) -> Result[TextToStructuredDataOutput]
```

Extract ``row_model`` rows from text with an LLM.

``row_model`` is the Pydantic model for one row; every field needs a description, which tells
the LLM what to put in it. Long text is split into chunks, one LLM call each. Each returned
row is validated against ``row_model`` and sorted into ``rows`` or ``rejected`` (failed
validation, or confidence below ``min_confidence``). With ``cache_dir``, a repeat call on the
same text, row model, instructions and model makes no LLM call.

Raises ``ValueError`` if a row model field has no description; LLM errors propagate.

**Input:** `TextToStructuredDataInput`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | `str` | required | Markdown or plain text to extract rows from. |
| `instructions` | `str \| None` | `None` | Extra guidance for the LLM: what counts as a row, how to fill fields. |
| `min_confidence` | `float` (>= 0, <= 1) | `0.5` | Rows the LLM is less confident in than this are rejected. |
| `max_chunk_chars` | `int` (>= 1) | `8000` | Long text is split on heading and paragraph boundaries into chunks of at most this many characters, one LLM call each. |
| `cache_dir` | `Path \| None` | `None` | Cache the LLM's output here as JSON; a repeat call on the same text, row model, instructions and model makes no LLM call. |

**Output:** `TextToStructuredDataOutput`, in `Result.output`, next to the standard `Result.metrics`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `rows` | `list[ExtractedRow]` | required | Rows that passed validation with enough confidence, in text order. |
| `rejected` | `list[RejectedRow]` | required | Rows that failed validation or had too little confidence, with the reason. |

<!-- interface:end -->

`Result.metrics.llm_calls` is the number of chunks sent. `input_tokens`, `output_tokens` and
`cost_usd` are totals over those chunks; the cost is an estimate (see the `llm` client). All four
are 0 on a cache hit.

- Empty text or no rows found gives an empty result.
- A row model field without a description raises `ValueError`. LLM errors propagate.
- The cache key is the text, the row model's schema, the instructions and the model name. The
  cache holds the LLM's raw output, so changing `min_confidence` reuses it. Changing
  `max_chunk_chars` does not invalidate it.

## Dependencies

- **Install:** `uv sync --extra llm`
- **Packages:** `anthropic`, `genai-prices`, `pydantic`, `python-dotenv`
- **Components:** none (uses the `llm` client, `clients.llm`)
- **Env vars and services:** the Claude API. `LLM` reads `ANTHROPIC_API_KEY` from the
  environment or a git-ignored `.env` (copy `.env.example`), or uses an `ant auth login` profile.

## Example

`row_model` is the template for one row. **Every field needs a `description`**: it's sent to the
LLM as the instruction for what goes in that field.

```python
from pydantic import BaseModel, Field

from clients.llm import LLM
from components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)


class Company(BaseModel):
    name: str = Field(description="Company name as written in the text.")
    hq: str | None = Field(None, description="City where the company is headquartered.")
    raised_usd: int | None = Field(
        None, description="Total funding raised, in whole US dollars (e.g. $12M -> 12000000)."
    )


report = "| Company | HQ | Raised |\n| --- | --- | --- |\n| Acme Health | Boston | $12M |"
result = text_to_structured_data(
    TextToStructuredDataInput(text=report, cache_dir=".cache/extract"),
    row_model=Company,
    llm=LLM(),
)

for item in result.output.rows:
    print(item.row.name, item.extraction_confidence)
for bad in result.output.rejected:
    print("rejected:", bad.raw, bad.reason)
result.metrics.llm_calls  # 1
```

## Using it in LangGraph

A thin node: read from state, call the component with the `llm` client from the workflow's
`Context`, and return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph
from langgraph.runtime import Runtime

from components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)
from components.metrics import Metrics


class State(TypedDict, total=False):
    report: str
    companies: list[Company]
    rejected: list[dict]
    extract_metrics: Metrics


def extract_companies(state: State, runtime: Runtime[Context]) -> dict:
    result = text_to_structured_data(
        TextToStructuredDataInput(text=state["report"], cache_dir=".cache/extract"),
        row_model=Company,
        llm=runtime.context.llm,  # built once per run; see the llm client's README
    )
    return {
        "companies": [r.row for r in result.output.rows],
        "rejected": [{"raw": r.raw, "reason": r.reason} for r in result.output.rejected],
        "extract_metrics": result.metrics,
    }


graph = StateGraph(State, context_schema=Context)
graph.add_node("extract_companies", extract_companies)
```
