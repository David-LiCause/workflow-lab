"""email_sender: see ``README.md``."""

from components.email_sender.component_signature import EmailSenderInput, EmailSenderOutput
from components.email_sender.email_sender import email_sender

# Exactly one function (the entry point), plus Pydantic models and exceptions.
__all__ = ["EmailSenderInput", "EmailSenderOutput", "email_sender"]
