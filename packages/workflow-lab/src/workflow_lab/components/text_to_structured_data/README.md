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

```python
def extract(request: ExtractionRequest) -> Result[ExtractionResult]: ...


class ExtractionRequest(BaseModel):
    text: str
    row_model: type[BaseModel]  # every field needs a description
    llm: LLM  # or MockLLM in tests
    instructions: str | None = None
    min_confidence: float = 0.5  # rows below this are rejected
    max_chunk_chars: int = 8000  # long text is split on heading/paragraph boundaries
    cache_dir: Path | None = None  # JSON cache; a hit makes no LLM call


class ExtractionResult(BaseModel):
    rows: list[ExtractedRow]  # .row (row_model), .extraction_confidence, .extraction_notes
    rejected: list[RejectedRow]  # .raw, .reason, .kind, .extraction_confidence, .extraction_notes
```

Returns `Result` (`workflow_lab.metrics`): `.output` plus the standard `.metrics`. `llm_calls` is
the number of chunks sent (0 on a cache hit). Tokens and cost are 0 until the LLM interface
reports usage.

- Empty text or no rows found gives an empty result.
- Invalid `min_confidence` or `max_chunk_chars`, or a row model field without a description,
  raises `ValueError`. LLM errors propagate.
- The cache key is the text, the row model's schema, the instructions and the model name. The
  cache holds the LLM's raw output, so changing `min_confidence` reuses it. Changing
  `max_chunk_chars` does not invalidate it.

## Dependencies

- **Install:** `uv sync --extra llm`
- **Packages:** `anthropic`, `pydantic`, `python-dotenv`
- **Components:** none (uses the `llm` client, `workflow_lab.clients.llm`)
- **Env vars and services:** the Claude API. `LLM` reads `ANTHROPIC_API_KEY` from the
  environment or a git-ignored `.env` (copy `.env.example`), or uses an `ant auth login` profile.

## Example

`row_model` is the template for one row. **Every field needs a `description`**: it's sent to the
LLM as the instruction for what goes in that field.

```python
from pydantic import BaseModel, Field

from workflow_lab.components.text_to_structured_data import ExtractionRequest, extract
from workflow_lab.clients.llm import LLM


class Company(BaseModel):
    name: str = Field(description="Company name as written in the text.")
    hq: str | None = Field(None, description="City where the company is headquartered.")
    raised_usd: int | None = Field(
        None, description="Total funding raised, in whole US dollars (e.g. $12M -> 12000000)."
    )


report = "| Company | HQ | Raised |\n| --- | --- | --- |\n| Acme Health | Boston | $12M |"
result = extract(
    ExtractionRequest(text=report, row_model=Company, llm=LLM(), cache_dir=".cache/extract")
)

for item in result.output.rows:
    print(item.row.name, item.extraction_confidence)
for bad in result.output.rejected:
    print("rejected:", bad.raw, bad.reason)
result.metrics.llm_calls  # 1
```

## Using it in LangGraph

A thin node: read from state, call the component, return a state update.

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from workflow_lab.components.text_to_structured_data import ExtractionRequest, extract
from workflow_lab.clients.llm import LLM
from workflow_lab.metrics import Metrics


class State(TypedDict, total=False):
    report: str
    companies: list[Company]
    rejected: list[dict]
    extract_metrics: Metrics


def extract_companies(state: State) -> dict:
    request = ExtractionRequest(
        text=state["report"], row_model=Company, llm=LLM(), cache_dir=".cache/extract"
    )
    result = extract(request)
    return {
        "companies": [r.row for r in result.output.rows],
        "rejected": [{"raw": r.raw, "reason": r.reason} for r in result.output.rejected],
        "extract_metrics": result.metrics,
    }


graph = StateGraph(State)
graph.add_node("extract_companies", extract_companies)
```
