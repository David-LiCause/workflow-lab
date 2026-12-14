"""The digest graph and the tables it writes. See ``README.md``."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from ..context import Context
from ..models import PAPERS_TABLE, REVIEW_QUEUE_TABLE, PaperRow, ReviewItem
from .nodes import export, extract, fetch_papers
from .state import DigestState


def _after_fetch(state: DigestState) -> str:
    return "extract" if state.get("papers") else END


builder = StateGraph(DigestState, context_schema=Context)
builder.add_node("fetch_papers", fetch_papers)
builder.add_node("extract", extract)
builder.add_node("export", export)
builder.add_edge(START, "fetch_papers")
builder.add_conditional_edges("fetch_papers", _after_fetch, ["extract", END])
builder.add_edge("extract", "export")
builder.add_edge("export", END)

graph = builder.compile()

# Every table the digest writes: table name -> row model. It also writes digests/digest_<date>.md.
TABLES: dict[str, type[BaseModel]] = {PAPERS_TABLE: PaperRow, REVIEW_QUEUE_TABLE: ReviewItem}
