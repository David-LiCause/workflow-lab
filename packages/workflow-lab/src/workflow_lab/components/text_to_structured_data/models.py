"""text_to_structured_data input and output types. See ``README.md``."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, SkipValidation

from workflow_lab.clients.llm import LLM

T = TypeVar("T", bound=BaseModel)

RejectionKind = Literal["validation_error", "low_confidence"]


class ExtractionRequest(BaseModel, Generic[T]):
    """What to extract, from what text, with which LLM."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    text: str = Field(description="Markdown or plain text to extract rows from.")
    row_model: type[T] = Field(
        description="Pydantic model for one row. Every field needs a description: it tells the "
        "LLM what to extract."
    )
    llm: SkipValidation[LLM] = Field(description="Any LLM client: ClaudeLLM, or MockLLM in tests.")
    instructions: str | None = Field(None, description="Extra instructions for the LLM.")
    min_confidence: float = Field(
        0.5, ge=0, le=1, description="Rows below this confidence are rejected."
    )
    max_chunk_chars: int = Field(
        8000, ge=1, description="Long text is split into chunks of at most this many characters."
    )
    cache_dir: Path | None = Field(
        None, description="Cache LLM output here; a repeat call on the same input makes no call."
    )


class ExtractedRow(BaseModel, Generic[T]):
    """A validated row plus the LLM's confidence in it."""

    row: T
    extraction_confidence: float
    extraction_notes: str = ""


class RejectedRow(BaseModel):
    """A row the LLM returned that was not accepted, with the reason."""

    raw: dict[str, Any] | str
    reason: str
    kind: RejectionKind
    extraction_confidence: float | None = None
    extraction_notes: str = ""


class ExtractionResult(BaseModel, Generic[T]):
    """Accepted rows, in text order, and the rows that were rejected."""

    rows: list[ExtractedRow[T]]
    rejected: list[RejectedRow]
