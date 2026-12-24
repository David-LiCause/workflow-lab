"""email_sender implementation. See ``README.md``."""

from __future__ import annotations

import os
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from components.email_sender.component_signature import (
    EmailSenderInput,
    EmailSenderOutput,
    is_address,
)
from components.metrics import Metrics, Result

USERNAME_ENV = "SMTP_USERNAME"
PASSWORD_ENV = "SMTP_PASSWORD"
TIMEOUT_S = 30


def email_sender(input: EmailSenderInput) -> Result[EmailSenderOutput]:
    """Send one email to one recipient through an SMTP server, over TLS.

    The login is read from the SMTP_USERNAME and SMTP_PASSWORD env vars, and SMTP_USERNAME is the
    sender. Missing credentials, a rejected login, a refused recipient or a connection error
    return `ok=False` with the reason rather than raising.
    """
    start = time.perf_counter()
    username = os.environ.get(USERNAME_ENV, "")
    password = os.environ.get(PASSWORD_ENV, "")
    service_calls: dict[str, int] = {}
    message_id = None

    missing = [n for n, v in ((USERNAME_ENV, username), (PASSWORD_ENV, password)) if not v]
    if missing:
        failure = f"missing env var(s): {', '.join(missing)}"
    elif not is_address(username):
        failure = f"{USERNAME_ENV} must be an email address, since it is the sender"
    else:
        message = _message(input, sender=username)
        service_calls = {"smtp": 1}
        failure = _send(message, input.host, input.port, username, password)
        if failure is None:
            message_id = str(message["Message-ID"])

    output = EmailSenderOutput(ok=failure is None, message_id=message_id, failure=failure)
    metrics = Metrics(
        cost_usd=0.0, duration_s=time.perf_counter() - start, service_calls=service_calls
    )
    return Result(output=output, metrics=metrics)


def _message(input: EmailSenderInput, *, sender: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = input.to
    message["Subject"] = input.subject
    message["Date"] = formatdate()
    # The sender's domain, not this machine's hostname.
    message["Message-ID"] = make_msgid(domain=sender.rpartition("@")[2])
    # Quoted-printable is ASCII on the wire, so it needs no 8-bit support from the server.
    message.set_content(input.text, cte="quoted-printable")
    if input.html is not None:
        message.add_alternative(input.html, subtype="html", cte="quoted-printable")
    return message


def _send(message: EmailMessage, host: str, port: int, username: str, password: str) -> str | None:
    """Send over one connection; return why it failed, or None."""
    try:
        smtp = smtplib.SMTP_SSL(host, port, timeout=TIMEOUT_S, context=ssl.create_default_context())
        try:
            smtp.login(username, password)
            smtp.send_message(message)
        finally:
            _close(smtp)
    except smtplib.SMTPAuthenticationError as e:
        # The server's text is left out, in case it repeats what was sent.
        return f"login rejected by {host} (SMTP {e.smtp_code})"
    except smtplib.SMTPRecipientsRefused as e:
        replies = "; ".join(f"{code} {_decode(text)}" for code, text in e.recipients.values())
        return f"recipient refused: {replies}".replace(password, "***")
    except UnicodeEncodeError:
        # Its message quotes the character, which may be part of the password.
        return f"{USERNAME_ENV} and {PASSWORD_ENV} must be plain ASCII"
    except OSError as e:  # includes every smtplib.SMTPException, TLS errors and timeouts
        return f"{type(e).__name__}: {e}".replace(password, "***")
    return None


def _close(smtp: smtplib.SMTP_SSL) -> None:
    """Say goodbye. An error here must not turn a sent message into a failure (and a resend)."""
    try:
        smtp.quit()
    except OSError:
        smtp.close()


def _decode(text: bytes | str) -> str:
    return text.decode("utf-8", errors="replace") if isinstance(text, bytes) else text
