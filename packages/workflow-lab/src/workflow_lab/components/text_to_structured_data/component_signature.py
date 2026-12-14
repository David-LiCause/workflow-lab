"""text_to_structured_data input and output types. See ``README.md``.

These two models, with the entry point's signature, are the component's interface. The README's
Interface section is generated from them, so every field needs a description. Both hold plain data
only (they must have a JSON schema): the LLM client and the row model are keyword-only parameters
of the entry point instead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T", bound=BaseModel)

RejectionKind = Literal["validation_error", "low_confidence"]


class TextToStructuredDataInput(BaseModel):
    """The text to extract rows from, and how to extract them."""

    text: str = Field(description="Markdown or plain text to extract rows from.")
    instructions: str | None = Field(
        None, description="Extra guidance for the LLM: what counts as a row, how to fill fields."
    )
    min_confidence: float = Field(
        0.5, ge=0, le=1, description="Rows the LLM is less confident in than this are rejected."
    )
    max_chunk_chars: int = Field(
        8000,
        ge=1,
        description="Long text is split on heading and paragraph boundaries into chunks of at "
        "most this many characters, one LLM call each.",
    )
    cache_dir: Path | None = Field(
        None,
        description="Cache the LLM's output here as JSON; a repeat call on the same text, row "
        "model, instructions and model makes no LLM call.",
    )


class ExtractedRow(BaseModel, Generic[T]):
    """A validated row plus the LLM's confidence in it."""

    row: T = Field(description="The row, an instance of the row model.")
    extraction_confidence: float = Field(
        description="How sure the LLM is that the row is correct and complete, 0-1."
    )
    extraction_notes: str = Field("", description="The LLM's note on anything uncertain.")


class RejectedRow(BaseModel):
    """A row the LLM returned that was not accepted, with the reason."""

    raw: dict[str, Any] | str = Field(
        description="The LLM's row data: the parsed JSON object, or the raw string."
    )
    reason: str = Field(description="The validation error, or why the confidence was too low.")
    kind: RejectionKind = Field(description="Why it was rejected.")
    extraction_confidence: float | None = Field(
        None, description="The LLM's confidence in the row, 0-1."
    )
    extraction_notes: str = Field("", description="The LLM's note on anything uncertain.")


class TextToStructuredDataOutput(BaseModel, Generic[T]):
    """Accepted rows and rejected rows, each in text order."""

    rows: list[ExtractedRow[T]] = Field(
        description="Rows that passed validation with enough confidence, in text order."
    )
    rejected: list[RejectedRow] = Field(
        description="Rows that failed validation or had too little confidence, with the reason."
    )
