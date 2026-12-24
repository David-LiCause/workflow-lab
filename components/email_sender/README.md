---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: false  # an AI model produces the output
---

# email_sender

## Description

Send one email, as plain text with an optional HTML version, to one recipient through an SMTP
server over TLS. Gmail is the default. It opens and closes one connection per call and uses only
Python's standard library.

## Use cases

- Send a digest or report that a workflow built
- Email yourself when a run finishes or fails

There is no cc, bcc, attachment or retry, and a call takes exactly one recipient.

## Interface

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

```python
def email_sender(input: EmailSenderInput) -> Result[EmailSenderOutput]
```

Send one email to one recipient through an SMTP server, over TLS.

The login is read from the SMTP_USERNAME and SMTP_PASSWORD env vars, and SMTP_USERNAME is the
sender. Missing credentials, a rejected login, a refused recipient or a connection error
return `ok=False` with the reason rather than raising.

**Input:** `EmailSenderInput`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `to` | `str` | required | The one recipient, as a bare ASCII address (`name@example.com`). |
| `subject` | `str` | required | Subject line, without line breaks. |
| `text` | `str` | required | Plain-text body. |
| `html` | `str \| None` | `None` | HTML body. When set, both versions are sent as a multipart message. |
| `host` | `str` | `'smtp.gmail.com'` | SMTP server, connected to over TLS. |
| `port` | `int` (>= 1, <= 65535) | `465` | The server's implicit-TLS port. |

**Output:** `EmailSenderOutput`, in `Result.output`, next to the standard `Result.metrics`

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `ok` | `bool` | required | True when the server accepted the message. |
| `message_id` | `str \| None` | `None` | The sent message's Message-ID header; None when not sent. |
| `failure` | `str \| None` | `None` | Why it wasn't sent; None when `ok`. |

<!-- interface:end -->

## Dependencies

- **Install:** no extra needed
- **Packages:** none (`smtplib`, `email` and `ssl` from the standard library; `pydantic` for the
  models)
- **Components:** none
- **Env vars and services:** an SMTP account, in `SMTP_USERNAME` (also the sender, so it must be an
  email address) and `SMTP_PASSWORD`. The component does not read `.env`, so load them into the
  environment first. `host` and `port` must accept TLS from the start of the connection (usually
  port 465); STARTTLS on port 587 is not supported.

### Gmail app password

Gmail refuses your normal password over SMTP. Create an app password instead:

1. Turn on [2-Step Verification](https://myaccount.google.com/security) for the Google account.
2. Open [App passwords](https://myaccount.google.com/apppasswords), enter a name such as
   `workflow-lab`, and select **Create**.
3. Copy the 16-character password into `.env` as `SMTP_PASSWORD`, without the spaces, and set
   `SMTP_USERNAME` to the Gmail address.

The page isn't offered for some accounts, such as work or school accounts whose administrator
turned it off. You can revoke an app password on the same page at any time.

The integration test sends one real email to `TEST_EMAIL_RECIPIENT`, and fails if that or either
credential is missing: `uv run pytest -m integration components/email_sender`.

## Example

```python
from components.email_sender import EmailSenderInput, email_sender

result = email_sender(
    EmailSenderInput(
        to="reader@example.com",
        subject="Weekly digest",
        text="Three new events this week.",
        html="<p>Three new events this week.</p>",
    )
)

if result.output.ok:
    print("sent", result.output.message_id)
else:
    print("not sent:", result.output.failure)
result.metrics  # cost_usd, duration_s, service_calls
```

An input that isn't one valid address, or has a line break in the subject, raises a pydantic
`ValidationError`.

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
