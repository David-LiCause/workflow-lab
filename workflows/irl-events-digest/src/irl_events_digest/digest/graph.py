"""The digest graph and the tables it writes. See ``README.md``."""

from __future__ import annotations

from collections.abc import Sequence

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from ..context import Context
from ..models import EVENTS_TABLE, REVIEW_QUEUE_TABLE, Event, ReviewItem
from .nodes import export, make_scrape_node, merge
from .sources import SOURCES, Source
from .state import DigestState


def build_graph(sources: Sequence[Source] = SOURCES):
    """One scrape node per calendar, all in parallel (fetches are capped at 4 at once); then
    merge and export. Evals pass a few sources with saved pages."""
    builder = StateGraph(DigestState, context_schema=Context)
    for source in sources:
        builder.add_node(source.node, make_scrape_node(source))
        builder.add_edge(START, source.node)
    builder.add_node("merge", merge)
    builder.add_node("export", export)
    builder.add_edge([s.node for s in sources], "merge")  # waits for every source
    builder.add_edge("merge", "export")
    builder.add_edge("export", END)
    return builder.compile()


graph = build_graph()

# Every table the workflow writes: table name -> row model.
TABLES: dict[str, type[BaseModel]] = {EVENTS_TABLE: Event, REVIEW_QUEUE_TABLE: ReviewItem}
