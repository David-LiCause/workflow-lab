"""email_sender implementation. See ``README.md``."""

from __future__ import annotations

import logging
import os
import re
import time
from urllib.parse import quote

from components.email_sender.component_signature import (
    EmailSenderInput,
    EmailSenderOutput,
    is_address,
)
from components.metrics import Metrics, Result

try:
    import httpx
except ImportError as exc:
    raise ImportError(
        "email_sender needs httpx. Install the `email` extra: `uv sync --extra email`."
    ) from exc

KEY_VAR = "AGENTMAIL_API_KEY"
INBOX_VAR = "AGENTMAIL_INBOX"
API_URL = "https://api.agentmail.to/v0/inboxes"
TIMEOUT_S = 30.0

# AgentMail's machine-readable error codes, such as "message_rejected".
_ERROR_CODE = re.compile(r"[a-z]+(?:_[a-z]+)*")


def _is_not_a_send(record: logging.LogRecord) -> bool:
    return API_URL not in record.getMessage()


# httpx logs each request's URL, which here holds the inbox's address.
logging.getLogger("httpx").addFilter(_is_not_a_send)


def email_sender(input: EmailSenderInput) -> Result[EmailSenderOutput]:
    """Send one email to one recipient through AgentMail's API.

    The API key is read from the AGENTMAIL_API_KEY env var, and the sending inbox (its address)
    from AGENTMAIL_INBOX. Missing settings, a rejected key, a refused email or no reply return
    `ok=False` with the reason rather than raising. A failed send isn't retried.
    """
    start = time.perf_counter()
    key = os.environ.get(KEY_VAR, "").strip()
    inbox = os.environ.get(INBOX_VAR, "").strip()
    service_calls: dict[str, int] = {}
    message_id = None

    missing = [n for n, v in ((KEY_VAR, key), (INBOX_VAR, inbox)) if not v]
    if missing:
        failure = f"missing env var(s): {', '.join(missing)}"
    elif not (key.isascii() and key.isprintable()):
        failure = f"{KEY_VAR} must be plain ASCII on one line"
    elif not is_address(inbox):
        failure = f"{INBOX_VAR} must be an email address, since it is the sender"
    else:
        service_calls = {"agentmail": 1}
        message_id, failure = _send(input, key, inbox)

    output = EmailSenderOutput(ok=failure is None, message_id=message_id, failure=failure)
    metrics = Metrics(
        cost_usd=0.0, duration_s=time.perf_counter() - start, service_calls=service_calls
    )
    return Result(output=output, metrics=metrics)


def _send(input: EmailSenderInput, key: str, inbox: str) -> tuple[str | None, str | None]:
    """Make the one request; return the message's ID, and why it failed or None."""
    url = f"{API_URL}/{quote(inbox, safe='@')}/messages/send"
    body = input.model_dump(exclude_none=True)
    try:
        with httpx.Client(headers={"Authorization": f"Bearer {key}"}, timeout=TIMEOUT_S) as client:
            response = client.post(url, json=body)
    except httpx.HTTPError as exc:
        # Only the type: the message can quote the URL, which holds the inbox.
        return None, f"no reply from AgentMail ({type(exc).__name__})"
    if response.is_success:
        return _field(response, "message_id"), None
    return None, _reason(response, key)


def _reason(response: httpx.Response, key: str) -> str:
    """Why AgentMail refused. Its reply's text is left out, in case it repeats the key or an
    address; only the status and its error code are kept."""
    status = response.status_code
    if status == 401:
        what = "AgentMail rejected the key"
    elif status == 403:
        what = "AgentMail refused the request"
    elif status == 429:
        what = "AgentMail's rate or sending limit was reached"
    elif status >= 500:
        what = "AgentMail server error"
    else:
        what = "AgentMail didn't accept the email"
    code = _field(response, "code")
    if code and _ERROR_CODE.fullmatch(code) and code not in key:
        return f"{what} (HTTP {status}, {code})"
    return f"{what} (HTTP {status})"


def _field(response: httpx.Response, name: str) -> str | None:
    """A text field of the reply's JSON object, or None."""
    try:
        value = response.json().get(name)
    except (ValueError, AttributeError):  # not JSON, or not an object
        return None
    return value if isinstance(value, str) else None
