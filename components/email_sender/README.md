---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: false  # an AI model produces the output
---

# email_sender

## Description

Send one email, as plain text with an optional HTML version, to one recipient through
[AgentMail](https://docs.agentmail.to/api-reference/inboxes/messages/send). It makes one API request
per call and sends from one AgentMail inbox.

## Use cases

- Send a digest or report that a workflow built
- Email yourself when a run finishes or fails

<!-- interface:start (generated: standards/conformance-tests/component_interface.py) -->

## Inputs

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `to` | text | required | The recipient's email address. |
| `subject` | text | required | Subject line. |
| `text` | text | required | Plain-text body. |
| `html` | text | optional | HTML version of the body. |

## Outputs

| Field | Type | Description |
| --- | --- | --- |
| `ok` | true/false | Whether AgentMail accepted the email. |
| `message_id` | text or none | The sent email's ID. |
| `failure` | text or none | Why it wasn't sent. |

### Metrics

| Field | Type | Description |
| --- | --- | --- |
| `cost_usd` | number | Total cost of the call, in US dollars. |
| `duration_s` | number | How long the call took, in seconds. |
| `llm_calls` | number | How many LLM requests it made. |
| `input_tokens` | number | LLM tokens sent. |
| `output_tokens` | number | LLM tokens received. |
| `service_calls` | count per service | Requests to each outside service, such as `{"brightdata": 3}`. |

<!-- interface:end -->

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

## Integration tests

- **Sends an email:** sends one real email, with text and HTML, through AgentMail. Passes when
  AgentMail accepts it and returns a message ID.

## Evals

**Not applicable:** no AI model produces the output.

## Cost metrics

**Not applicable:** AgentMail's free plan, which this is set up for, is free. A paid plan's fee
isn't counted.

## Limitations

- One recipient per call, with no cc, bcc or attachments.
- A failed send isn't retried. When there is no reply, such as on a timeout, the email may still have
  been sent.
- `ok` means AgentMail accepted the email, not that it was delivered or read.
- AgentMail's free plan allows 100 emails a day and 3,000 a month, and adds a "Sent via AgentMail"
  footer to each one.
- `failure` gives AgentMail's status and error code, not its message, which can repeat an address.
