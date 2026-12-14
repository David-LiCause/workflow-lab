"""The Discovery graph and the tables it writes. See ``README.md``."""

from __future__ import annotations

from collections.abc import Sequence

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel

from ..context import Context
from ..models import (
    COMPANIES_TABLE,
    REVIEW_QUEUE_TABLE,
    VC_TABLE,
    Company,
    ExtractedVC,
    ReviewItem,
)
from .nodes import export, make_extract_node, make_scrape_vc_node, merge
from .sources import SOURCES
from .state import DiscoveryState, VCTask
from .vc_firms import VCFirm, load_vc_firms

VC_NODE = "scrape_vc"


def build_graph(firms: Sequence[VCFirm] | None = None):
    """Discovery: an extract node per report, and one ``scrape_vc`` node that runs once per firm
    in ``vc_firms.yaml`` (or ``firms``), all in parallel; then merge and export.

    ```
    START ─┬─ extract_incumbents ─┐
           ├─ extract_big_tech ───┤
           ├─ extract_landscape ──┼─► merge ─► export ─► END
           └─ scrape_vc (×firm) ──┘
    ```
    """
    firms = load_vc_firms() if firms is None else firms
    builder = StateGraph(DiscoveryState, context_schema=Context)
    sources: list[str] = []
    for source in SOURCES:
        builder.add_node(source.node, make_extract_node(source))
        builder.add_edge(START, source.node)
        sources.append(source.node)
    if firms:

        def send_firms(state: DiscoveryState) -> list[Send]:
            return [Send(VC_NODE, VCTask(firm=firm.slug)) for firm in firms]

        builder.add_node(VC_NODE, make_scrape_vc_node(firms))
        builder.add_conditional_edges(START, send_firms, [VC_NODE])
        sources.append(VC_NODE)
    builder.add_node("merge", merge)
    builder.add_node("export", export)
    builder.add_edge(sources, "merge")  # waits for every report and every firm
    builder.add_edge("merge", "export")
    builder.add_edge("export", END)
    return builder.compile()


graph = build_graph()

# Every table Discovery writes: table name -> row model.
TABLES: dict[str, type[BaseModel]] = {
    COMPANIES_TABLE: Company,
    **{source.table: source.extracted_model for source in SOURCES},
    VC_TABLE: ExtractedVC,
    REVIEW_QUEUE_TABLE: ReviewItem,
}
