---
requires_integration_tests: true  # talks to an API, website or database
---

# llm

## Description

Claude through the Anthropic Messages API: plain text replies, and structured replies validated
against a Pydantic model. Components that need a model take it as a keyword-only `llm: LLM`
parameter.

## Use cases

- Extract structured rows from text (`text_to_structured_data`).
- Classify, summarize or answer questions inside a workflow node.
- Switch models per workflow run through the `Context` model setting.

## Interface

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

```python
class LLM:
    def __init__(
        self,
        model: str = "claude-sonnet-5-5",
        *,
        api_key: str | None = None,
        max_tokens: int = 16000,
        client: Any = None,
    ) -> None: ...
    def complete(self, messages: list[Message]) -> Message: ...
    def complete_structured(self, messages: list[Message], schema: type[S]) -> S: ...
```

Claude, through the Anthropic Messages API.

``.env`` is loaded first if present. Credentials are then resolved by the Anthropic SDK, in
order: ``api_key`` (if you pass one), ``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN``, the
active ``ant auth login`` profile. So a key is optional on a machine signed in with ``ant``;
set ``ANTHROPIC_API_KEY`` for unattended runs (CI, cloud jobs). Retries and timeouts are the
Anthropic SDK's defaults.

| Method | Description |
| --- | --- |
| `complete()` | Answer ``messages`` with a text reply from the assistant. |
| `complete_structured()` | Answer ``messages`` with an instance of the Pydantic model ``schema``. |

**`Message`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `role` | `Literal['system', 'user', 'assistant']` | required | Who the message is from. |
| `content` | `str` | `''` | The message text. |

| Error | Raised when |
| --- | --- |
| `ClaudeError` | Claude declined or could not finish the request. |

<!-- interface:end -->

- `model` is kept on the client (`llm.model`) for logging and cache keys.
- `client=` takes a ready-made Anthropic client, for tests; normally leave it out.
- Unit tests of code that uses an `LLM` pass `MockLLM` from
  `workflow_lab.clients.llm.tests.mock_llm`: scripted replies, no API key.

## Dependencies

- **Install:** `uv sync --extra llm`
- **Packages:** `anthropic`, `pydantic`, `python-dotenv`
- **Env vars and services:** the Claude API. Credentials, in order: `api_key=...`,
  `ANTHROPIC_API_KEY` (in the environment or `.env`), `ANTHROPIC_AUTH_TOKEN`, or the active
  `ant auth login` profile.

## Example

```python
from pydantic import BaseModel

from workflow_lab.clients.llm import LLM, Message


class Capital(BaseModel):
    country: str
    capital: str


llm = LLM("claude-haiku-5-5")
llm.complete([Message(role="user", content="Capital of France? One word.")]).content
# 'Paris'
llm.complete_structured([Message(role="user", content="Capital of Japan?")], Capital)
# Capital(country='Japan', capital='Tokyo')
```

## Using it in LangGraph

Built once on the workflow's `Context` from its settings, then used by any node through
`runtime.context`. Never put the client in graph state.

```python
from functools import cached_property

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from workflow_lab.clients.llm import LLM, Message
from workflow_lab.clients.llm.llm import DEFAULT_MODEL


class Context(BaseModel):
    model: str = Field(DEFAULT_MODEL, description="Claude model used by every node")

    @cached_property
    def llm(self) -> LLM:
        return LLM(self.model)


def summarize(state: State, runtime: Runtime[Context]) -> dict:
    prompt = Message(role="user", content=f"Summarize in one line:\n{state['text']}")
    return {"summary": runtime.context.llm.complete([prompt]).content}
```
