"""The digest graph and the tables it writes. See ``README.md``."""

from __future__ import annotations

from collections.abc import Sequence

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from ..context import Context
from ..models import EVENTS_TABLE, REVIEW_QUEUE_TABLE, Event, ReviewItem
from .nodes import export, make_extract_node, make_scrape_node, merge, render, send_email
from .sources import SOURCES, Source
from .state import DigestState


def build_graph(sources: Sequence[Source] = SOURCES):
    """A scrape node then an extract node per calendar, the calendars in parallel (fetches are
    capped at 4 at once); then merge, render, export and send. Evals pass a few sources with saved
    pages."""
    builder = StateGraph(DigestState, context_schema=Context)
    for source in sources:
        builder.add_node(source.scrape_node, make_scrape_node(source))
        builder.add_node(source.extract_node, make_extract_node(source))
        builder.add_edge(START, source.scrape_node)
        builder.add_edge(source.scrape_node, source.extract_node)
    builder.add_node("merge", merge)
    builder.add_node("render", render)
    builder.add_node("export", export)
    builder.add_node("send_email", send_email)
    builder.add_edge([s.extract_node for s in sources], "merge")  # waits for every source
    builder.add_edge("merge", "render")
    builder.add_edge("render", "export")
    builder.add_edge("export", "send_email")
    builder.add_edge("send_email", END)
    return builder.compile()


graph = build_graph()

# Every table the workflow writes: table name -> row model.
TABLES: dict[str, type[BaseModel]] = {EVENTS_TABLE: Event, REVIEW_QUEUE_TABLE: ReviewItem}
