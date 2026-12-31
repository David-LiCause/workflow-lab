"""Unit tests for email_sender.

No network or real credentials: AgentMail is a fake server behind ``httpx.MockTransport``.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import sys

import httpx
import pytest
from pydantic import ValidationError

from components.email_sender import EmailSenderInput, email_sender

KEY = "am_test_s3cretKEY123"
INBOX = "digest@agentmail.example"
RECIPIENT = "reader@example.com"
SEND_URL = f"https://api.agentmail.to/v0/inboxes/{INBOX}/messages/send"
SENT = {"message_id": "<msg-1@agentmail.example>", "thread_id": "thread-1"}


class FakeAgentMail:
    """Answers every request with ``status`` and ``body``, or raises ``error``."""

    def __init__(self) -> None:
        self.status = 200
        self.body: object = SENT
        self.headers: dict[str, str] = {}
        self.error: Exception | None = None
        self.requests: list[httpx.Request] = []
        self.client_settings: list[dict] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.error:
            raise self.error
        if isinstance(self.body, str):
            return httpx.Response(self.status, text=self.body, headers=self.headers)
        return httpx.Response(self.status, json=self.body, headers=self.headers)


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> FakeAgentMail:
    fake = FakeAgentMail()
    real_client = httpx.Client

    def client(**kwargs):
        fake.client_settings.append(kwargs)
        return real_client(transport=httpx.MockTransport(fake.handle), **kwargs)

    monkeypatch.setattr(httpx, "Client", client)
    monkeypatch.setenv("AGENTMAIL_API_KEY", KEY)
    monkeypatch.setenv("AGENTMAIL_INBOX", INBOX)
    return fake


def make_input(**changes: object) -> EmailSenderInput:
    values = {"to": RECIPIENT, "subject": "Hello", "text": "Body"} | changes
    return EmailSenderInput(**values)


def test_sends_text_only(server: FakeAgentMail) -> None:
    result = email_sender(make_input())

    [request] = server.requests
    assert (request.method, str(request.url)) == ("POST", SEND_URL)
    assert request.headers["Authorization"] == f"Bearer {KEY}"
    assert json.loads(request.content) == {"to": RECIPIENT, "subject": "Hello", "text": "Body"}
    assert server.client_settings[0]["timeout"] > 0
    assert result.output.ok
    assert result.output.failure is None
    assert result.output.message_id == SENT["message_id"]


def test_sends_text_and_html(server: FakeAgentMail) -> None:
    email_sender(make_input(html="<p>Body</p>"))

    [request] = server.requests
    sent = json.loads(request.content)
    assert (sent["text"], sent["html"]) == ("Body", "<p>Body</p>")


def test_keeps_non_ascii_text(server: FakeAgentMail) -> None:
    result = email_sender(
        make_input(subject="Café ☕ 今日", text="Zoë — π", html="<p>naïve 🎻</p>")
    )

    assert result.output.ok
    sent = json.loads(server.requests[0].content)
    assert sent["subject"] == "Café ☕ 今日"
    assert (sent["text"], sent["html"]) == ("Zoë — π", "<p>naïve 🎻</p>")


def test_the_inbox_cannot_change_the_path(
    server: FakeAgentMail, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AGENTMAIL_INBOX", "a/b?c#d@agentmail.example")

    email_sender(make_input())

    [request] = server.requests
    assert request.url.raw_path == (b"/v0/inboxes/a%2Fb%3Fc%23d@agentmail.example/messages/send")


@pytest.mark.parametrize("body", [{}, {"message_id": 7}, ["x"], "not json", ""])
def test_accepted_without_a_message_id_is_still_sent(server: FakeAgentMail, body: object) -> None:
    # Calling it a failure would invite a second send.
    server.body = body

    result = email_sender(make_input())

    assert result.output.ok
    assert result.output.message_id is None


@pytest.mark.parametrize(
    "to",
    [
        ["a@example.com"],
        "a@example.com,b@example.com",
        "a@example.com, b@example.com",
        "a@example.com;b@example.com",
        "a@example.com b@example.com",
        "Name <a@example.com>",
        "a@example.com\n",
        "a@example.com\r\nBcc: b@example.com",
        " a@example.com",
        "not-an-address",
        "a@@example.com",
        "a@example",
        "",
    ],
)
def test_rejects_anything_but_one_address(to: object) -> None:
    with pytest.raises(ValidationError):
        make_input(to=to)


@pytest.mark.parametrize("break_", ["\n", "\r", "\r\n", "\u2028"])
def test_rejects_a_line_break_in_the_subject(break_: str) -> None:
    with pytest.raises(ValidationError):
        make_input(subject=f"Hello{break_}Bcc: b@example.com")
    with pytest.raises(ValidationError):
        make_input(subject=f"Hello{break_}")


@pytest.mark.parametrize("field", ["cc", "bcc", "host", "port"])
def test_has_no_cc_bcc_or_mail_server(field: str) -> None:
    with pytest.raises(ValidationError):
        make_input(**{field: "b@example.com"})


@pytest.mark.parametrize("name", ["AGENTMAIL_API_KEY", "AGENTMAIL_INBOX"])
@pytest.mark.parametrize("value", [None, "", "  "])
def test_missing_settings(
    server: FakeAgentMail, monkeypatch: pytest.MonkeyPatch, name: str, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    result = email_sender(make_input())

    assert not result.output.ok
    assert result.output.failure == f"missing env var(s): {name}"
    assert result.output.message_id is None
    assert server.requests == []
    assert result.metrics.service_calls == {}


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("AGENTMAIL_INBOX", "just-a-name"),
        ("AGENTMAIL_API_KEY", "am_ké"),
        ("AGENTMAIL_API_KEY", "am_a\nb"),
    ],
)
def test_unusable_settings_are_named_and_not_quoted(
    server: FakeAgentMail, monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)

    result = email_sender(make_input())

    assert not result.output.ok
    assert name in result.output.failure
    assert value not in result.output.failure
    assert server.requests == []
    assert result.metrics.service_calls == {}


@pytest.mark.parametrize(
    ("status", "body", "failure"),
    [
        (401, {}, "AgentMail rejected the key (HTTP 401)"),
        (
            403,
            {"code": "message_rejected"},
            "AgentMail refused the request (HTTP 403, message_rejected)",
        ),
        (
            429,
            {"code": "rate_limit_exceeded"},
            "AgentMail's rate or sending limit was reached (HTTP 429, rate_limit_exceeded)",
        ),
        (500, "<html>Oops</html>", "AgentMail server error (HTTP 500)"),
        (503, ["busy"], "AgentMail server error (HTTP 503)"),
        (400, {"code": 4}, "AgentMail didn't accept the email (HTTP 400)"),
        (404, {"code": "not_found"}, "AgentMail didn't accept the email (HTTP 404, not_found)"),
        (302, "", "AgentMail didn't accept the email (HTTP 302)"),
    ],
)
def test_a_refused_send_is_returned_and_not_retried(
    server: FakeAgentMail, status: int, body: object, failure: str
) -> None:
    server.status, server.body = status, body
    server.headers = {"Retry-After": "1", "Location": "https://elsewhere.example/"}

    result = email_sender(make_input())

    assert not result.output.ok
    assert result.output.failure == failure
    assert result.output.message_id is None
    assert len(server.requests) == 1
    assert result.metrics.service_calls == {"agentmail": 1}


@pytest.mark.parametrize(
    "error",
    [
        httpx.ConnectTimeout(f"timed out {SEND_URL}"),
        httpx.ReadTimeout(f"timed out {SEND_URL}"),
        httpx.ConnectError(f"refused {KEY} {INBOX} {RECIPIENT}"),
        httpx.RemoteProtocolError(f"closed {KEY}"),
    ],
)
def test_no_reply_is_returned_and_not_retried(server: FakeAgentMail, error: Exception) -> None:
    server.error = error

    result = email_sender(make_input())

    assert not result.output.ok
    assert result.output.failure == f"no reply from AgentMail ({type(error).__name__})"
    assert result.output.message_id is None
    assert len(server.requests) == 1
    assert result.metrics.service_calls == {"agentmail": 1}


@pytest.mark.parametrize("status", [400, 401, 403, 429, 500])
@pytest.mark.parametrize("secret", [KEY, INBOX, RECIPIENT, "plainletterkey"])
def test_a_reply_that_repeats_a_secret_is_not_quoted(
    server: FakeAgentMail,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    status: int,
    secret: str,
) -> None:
    caplog.set_level(logging.DEBUG)
    if secret == "plainletterkey":  # a key that looks like one of AgentMail's error codes
        monkeypatch.setenv("AGENTMAIL_API_KEY", secret)
    server.status = status
    server.body = {
        "name": secret,
        "code": secret,
        "message": f"Recipient(s) blocked: {secret}",
        "errors": [{"path": secret, "message": secret}],
        "fix": secret,
    }
    server.headers = {"X-Echo": secret}

    result = email_sender(make_input())

    assert not result.output.ok
    assert secret not in result.model_dump_json()
    assert secret not in "".join(capsys.readouterr())
    assert secret not in caplog.text


def test_the_inbox_is_not_logged(server: FakeAgentMail, caplog: pytest.LogCaptureFixture) -> None:
    # httpx logs every request's URL at INFO, and this one holds the inbox.
    caplog.set_level(logging.DEBUG)

    email_sender(make_input())

    assert INBOX not in caplog.text


def test_other_requests_are_still_logged(
    server: FakeAgentMail, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    httpx.Client().get("https://other.example/page")

    assert "https://other.example/page" in caplog.text


def test_a_missing_extra_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    found = importlib.util.find_spec("components.email_sender.email_sender")
    monkeypatch.setitem(sys.modules, "httpx", None)  # makes `import httpx` fail

    with pytest.raises(ImportError, match="uv sync --extra email"):
        found.loader.exec_module(importlib.util.module_from_spec(found))


def test_reports_metrics(server: FakeAgentMail) -> None:
    result = email_sender(make_input())

    assert result.metrics.duration_s > 0
    assert result.metrics.cost_usd == 0.0
    assert result.metrics.llm_calls == 0
    assert result.metrics.service_calls == {"agentmail": 1}
