"""text_to_structured_data: see ``README.md``."""

from components.text_to_structured_data.component_signature import (
    ExtractedRow,
    RejectedRow,
    TextToStructuredDataInput,
    TextToStructuredDataOutput,
)
from components.text_to_structured_data.text_to_structured_data import (
    text_to_structured_data,
)

# Exactly one function (the entry point), plus Pydantic models and exceptions.
__all__ = [
    "ExtractedRow",
    "RejectedRow",
    "TextToStructuredDataInput",
    "TextToStructuredDataOutput",
    "text_to_structured_data",
]
