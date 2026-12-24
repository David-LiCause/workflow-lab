"""Integration test for email_sender: sends one real email.

Talks to Gmail's SMTP server and checks the contract (the server accepts the message).
Run, from the workspace root: `uv run pytest -m integration components/email_sender`
Needs: SMTP_USERNAME, SMTP_PASSWORD and TEST_EMAIL_RECIPIENT in .env. Missing vars fail the test,
not skip it.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from components.email_sender import EmailSenderInput, email_sender

pytestmark = pytest.mark.integration


def test_sends_a_real_email(require_env: Callable[..., dict[str, str]]) -> None:
    env = require_env("SMTP_USERNAME", "SMTP_PASSWORD", "TEST_EMAIL_RECIPIENT")

    result = email_sender(
        EmailSenderInput(
            to=env["TEST_EMAIL_RECIPIENT"],
            subject="workflow-lab email_sender integration test",
            text="Sent by the email_sender integration test.",
            html="<p>Sent by the <code>email_sender</code> integration test.</p>",
        )
    )

    assert result.output.ok, result.output.failure
    assert result.output.message_id
    assert result.metrics.service_calls == {"smtp": 1}
