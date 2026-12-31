"""Integration test for email_sender: sends one real email.

Calls AgentMail and checks the contract (it accepts the message and returns its ID).
Run, from the workspace root: `uv run pytest -m integration components/email_sender`
Needs: AGENTMAIL_API_KEY, AGENTMAIL_INBOX and AGENTMAIL_TEST_EMAIL_RECIPIENT in .env. Missing vars
fail the test, not skip it.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from components.email_sender import EmailSenderInput, email_sender

pytestmark = pytest.mark.integration


def test_sends_a_real_email(
    require_env: Callable[..., dict[str, str]],
    record_property: Callable[[str, object], None],
) -> None:
    env = require_env("AGENTMAIL_API_KEY", "AGENTMAIL_INBOX", "AGENTMAIL_TEST_EMAIL_RECIPIENT")

    result = email_sender(
        EmailSenderInput(
            to=env["AGENTMAIL_TEST_EMAIL_RECIPIENT"],
            subject="workflow-factory email_sender integration test",
            text="Sent by the email_sender integration test.",
            html="<p>Sent by the <code>email_sender</code> integration test.</p>",
        )
    )
    record_property("cost_usd", result.metrics.cost_usd)

    assert result.output.ok, result.output.failure
    assert result.output.message_id
    assert result.metrics.service_calls == {"agentmail": 1}
