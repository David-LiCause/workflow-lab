"""email_sender input and output types. See ``README.md``.

These two models, with the entry point's signature, are the component's interface. The README's
Inputs and Outputs are generated from them, so every field needs a description. Both hold plain data
only (they must have a JSON schema): clients and other objects are keyword-only parameters of the
entry point instead.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

_ATOM = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
_ADDRESS = re.compile(rf"{_ATOM}(?:\.{_ATOM})*@{_LABEL}(?:\.{_LABEL})+")


def is_address(value: str) -> bool:
    """True for one bare ASCII address: no display name, list or surrounding space."""
    return _ADDRESS.fullmatch(value) is not None


class EmailSenderInput(BaseModel):
    """One email to one recipient."""

    # Unknown fields are errors, so a `cc` or `bcc` is refused rather than silently dropped.
    model_config = ConfigDict(extra="forbid")

    to: str = Field(description="The recipient's email address.")
    subject: str = Field(description="Subject line.")
    text: str = Field(description="Plain-text body.")
    html: str | None = Field(None, description="HTML version of the body.")

    @field_validator("to")
    @classmethod
    def _one_address(cls, value: str) -> str:
        if not is_address(value):
            raise ValueError("must be exactly one email address, like name@example.com")
        return value

    @field_validator("subject")
    @classmethod
    def _one_line(cls, value: str) -> str:
        if "".join(value.splitlines()) != value:
            raise ValueError("must not contain line breaks")
        return value


class EmailSenderOutput(BaseModel):
    """Whether the email was sent. Metrics come separately, in Result.metrics."""

    ok: bool = Field(description="Whether AgentMail accepted the email.")
    message_id: str | None = Field(None, description="The sent email's ID.")
    failure: str | None = Field(None, description="Why it wasn't sent.")
