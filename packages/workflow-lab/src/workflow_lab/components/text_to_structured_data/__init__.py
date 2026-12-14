"""text_to_structured_data: see ``README.md``."""

from workflow_lab.components.text_to_structured_data.component_signature import (
    ExtractedRow,
    RejectedRow,
    TextToStructuredDataInput,
    TextToStructuredDataOutput,
)
from workflow_lab.components.text_to_structured_data.text_to_structured_data import (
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
