# email_sender: working notes

Details for using and changing this component. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra email`
- **Packages:** `httpx`, `pydantic`
- **Components:** none
- **Env vars and services:** AgentMail, with an API key in `AGENTMAIL_API_KEY` and the sending
  inbox's address in `AGENTMAIL_INBOX`. The component does not read `.env`, so load them into the
  environment first. Create both in the [AgentMail console](https://console.agentmail.to), and limit
  the key to sending from that one inbox.

## Using it in LangGraph

A thin node: read from state, call the component, return a state update. Take the recipient from a
setting, never from scraped or generated content.

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from components.email_sender import EmailSenderInput, email_sender


class State(TypedDict, total=False):
    recipient: str
    subject: str
    text: str
    send_error: str | None


def send_email(state: State) -> dict:
    sent = email_sender(
        EmailSenderInput(to=state["recipient"], subject=state["subject"], text=state["text"])
    ).output
    return {"send_error": sent.failure}


graph = StateGraph(State)
graph.add_node("send_email", send_email)
```

## Notes

An input that isn't one valid address, or has a line break in the subject, raises a pydantic
`ValidationError`.

### Keeping addresses and the key out of logs

`failure` may be printed in public logs, so it is built from the HTTP status and AgentMail's error
code only, never from the reply's text or an exception's message. The inbox is part of the request's
URL, which `httpx` logs at INFO, so the component drops that one log line.

### Tests

The integration test sends one real email to `AGENTMAIL_TEST_EMAIL_RECIPIENT`, and fails if that,
the key or the inbox is missing: `make integration-test name=email_sender`. It counts towards the
free plan's daily limit.
