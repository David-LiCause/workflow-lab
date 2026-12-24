"""Unit tests for email_sender.

No network or real credentials: ``smtplib.SMTP_SSL`` is replaced with a fake connection.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from email import message_from_bytes, policy
from email.message import EmailMessage

import pytest
from pydantic import ValidationError

from components.email_sender import EmailSenderInput, email_sender

SENDER = "sender@example.com"
PASSWORD = "s3cret-app-password"


class FakeSMTP:
    """Stands in for ``smtplib.SMTP_SSL``. ``errors`` maps a step to the exception it raises."""

    def __init__(self) -> None:
        self.errors: dict[str, BaseException] = {}
        self.connections: list[tuple[str, int, dict]] = []
        self.logins: list[tuple[str, str]] = []
        self.sent: list[EmailMessage] = []
        self.closed = False

    def __call__(self, host: str, port: int, **kwargs: object) -> FakeSMTP:
        self.connections.append((host, port, kwargs))
        self._maybe_raise("connect")
        return self

    def _maybe_raise(self, step: str) -> None:
        if step in self.errors:
            raise self.errors[step]

    def login(self, user: str, password: str) -> None:
        self._maybe_raise("login")
        self.logins.append((user, password))

    def send_message(self, message) -> dict:
        self._maybe_raise("send")
        # Round-trip through bytes, as a real send would, to check the encoding.
        self.sent.append(message_from_bytes(bytes(message), policy=policy.default))
        return {}

    def quit(self) -> None:
        self._maybe_raise("quit")
        self.closed = True

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch) -> FakeSMTP:
    fake = FakeSMTP()
    monkeypatch.setattr(smtplib, "SMTP_SSL", fake)
    monkeypatch.setenv("SMTP_USERNAME", SENDER)
    monkeypatch.setenv("SMTP_PASSWORD", PASSWORD)
    return fake


def make_input(**changes: object) -> EmailSenderInput:
    values = {"to": "reader@example.com", "subject": "Hello", "text": "Body"} | changes
    return EmailSenderInput(**values)


def test_sends_text_only(smtp: FakeSMTP) -> None:
    result = email_sender(make_input())

    [message] = smtp.sent
    assert message["From"] == SENDER
    assert message["To"] == "reader@example.com"
    assert message["Subject"] == "Hello"
    assert message["Date"]
    assert message.get_content_type() == "text/plain"
    assert message.get_content().strip() == "Body"
    assert result.output.ok
    assert result.output.failure is None
    assert result.output.message_id == message["Message-ID"]
    assert result.output.message_id.endswith("@example.com>")


def test_connects_to_gmail_over_verified_tls_and_closes(smtp: FakeSMTP) -> None:
    email_sender(make_input())

    [(host, port, kwargs)] = smtp.connections
    assert (host, port) == ("smtp.gmail.com", 465)
    assert kwargs["context"].verify_mode == ssl.CERT_REQUIRED
    assert kwargs["context"].check_hostname
    assert kwargs["timeout"] > 0
    assert smtp.logins == [(SENDER, PASSWORD)]
    assert smtp.closed


def test_uses_the_given_host_and_port(smtp: FakeSMTP) -> None:
    email_sender(make_input(host="mail.example.org", port=2465))

    [(host, port, _)] = smtp.connections
    assert (host, port) == ("mail.example.org", 2465)


def test_sends_text_and_html(smtp: FakeSMTP) -> None:
    email_sender(make_input(html="<p>Body</p>"))

    [message] = smtp.sent
    assert message.get_content_type() == "multipart/alternative"
    text, html = message.iter_parts()
    assert (text.get_content_type(), text.get_content().strip()) == ("text/plain", "Body")
    assert (html.get_content_type(), html.get_content().strip()) == ("text/html", "<p>Body</p>")


def test_keeps_non_ascii_text(smtp: FakeSMTP) -> None:
    result = email_sender(
        make_input(subject="Café ☕ 今日", text="Zoë — π", html="<p>naïve 🎻</p>")
    )

    assert result.output.ok
    [message] = smtp.sent
    assert message["Subject"] == "Café ☕ 今日"
    text, html = message.iter_parts()
    assert text.get_content().strip() == "Zoë — π"
    assert html.get_content().strip() == "<p>naïve 🎻</p>"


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


@pytest.mark.parametrize("field", ["cc", "bcc"])
def test_has_no_cc_or_bcc(field: str) -> None:
    with pytest.raises(ValidationError):
        make_input(**{field: "b@example.com"})


@pytest.mark.parametrize("name", ["SMTP_USERNAME", "SMTP_PASSWORD"])
def test_missing_credentials(smtp: FakeSMTP, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setenv(name, "")

    result = email_sender(make_input())

    assert not result.output.ok
    assert name in result.output.failure
    assert result.output.message_id is None
    assert smtp.connections == []
    assert result.metrics.service_calls == {}


def test_username_that_is_not_an_address(smtp: FakeSMTP, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SMTP_USERNAME", "just-a-name")

    result = email_sender(make_input())

    assert not result.output.ok
    assert "SMTP_USERNAME" in result.output.failure
    assert smtp.connections == []


@pytest.mark.parametrize(
    ("step", "error", "reason"),
    [
        ("login", smtplib.SMTPAuthenticationError(535, b"Bad credentials"), "login rejected"),
        (
            "send",
            smtplib.SMTPRecipientsRefused({"reader@example.com": (550, b"No such user")}),
            "550 No such user",
        ),
        ("connect", ConnectionRefusedError("Connection refused"), "Connection refused"),
        ("connect", TimeoutError("timed out"), "timed out"),
        ("connect", ssl.SSLError("wrong version number"), "wrong version number"),
        ("send", smtplib.SMTPServerDisconnected("Connection unexpectedly closed"), "closed"),
        ("send", smtplib.SMTPDataError(554, b"Message rejected"), "554"),
    ],
)
def test_failures_are_returned_not_raised(
    smtp: FakeSMTP, step: str, error: BaseException, reason: str
) -> None:
    smtp.errors[step] = error

    result = email_sender(make_input())

    assert not result.output.ok
    assert reason in result.output.failure
    assert result.output.message_id is None
    assert smtp.sent == []
    assert result.metrics.service_calls == {"smtp": 1}
    assert smtp.closed or step == "connect"


@pytest.mark.parametrize(
    "error", [smtplib.SMTPServerDisconnected("gone"), smtplib.SMTPResponseException(421, b"bye")]
)
def test_an_error_while_closing_does_not_undo_a_send(smtp: FakeSMTP, error: Exception) -> None:
    smtp.errors["quit"] = error

    result = email_sender(make_input())

    assert result.output.ok
    assert smtp.closed


@pytest.mark.parametrize(
    ("step", "error"),
    [
        ("login", smtplib.SMTPAuthenticationError(535, f"bad {PASSWORD}".encode())),
        ("login", smtplib.SMTPException(f"server echoed {PASSWORD}")),
        ("send", smtplib.SMTPDataError(554, f"echo {PASSWORD}".encode())),
        ("connect", OSError(f"oops {PASSWORD}")),
    ],
)
def test_password_never_appears(
    smtp: FakeSMTP,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    step: str,
    error: Exception,
) -> None:
    caplog.set_level(logging.DEBUG)
    smtp.errors[step] = error

    result = email_sender(make_input())

    assert not result.output.ok
    assert PASSWORD not in result.model_dump_json()
    assert PASSWORD not in caplog.text
    assert PASSWORD not in "".join(capsys.readouterr())


def test_non_ascii_password_is_not_quoted(smtp: FakeSMTP, monkeypatch: pytest.MonkeyPatch) -> None:
    # smtplib can only send ASCII credentials; its error would quote the offending character.
    smtp.errors["login"] = UnicodeEncodeError("ascii", "ab\xa0cd", 2, 3, "ordinal not in range")

    result = email_sender(make_input())

    assert not result.output.ok
    assert "ASCII" in result.output.failure
    assert "\\xa0" not in result.output.failure


def test_reports_metrics(smtp: FakeSMTP) -> None:
    result = email_sender(make_input())

    assert result.metrics.duration_s > 0
    assert result.metrics.cost_usd == 0.0
    assert result.metrics.llm_calls == 0
    assert result.metrics.service_calls == {"smtp": 1}
