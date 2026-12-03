from __future__ import annotations

from collections.abc import Sequence

from langgraph.graph import END, START, StateGraph

from ..context import Context
from .nodes import export, make_extract_node, make_scrape_vc_node, merge
from .sources import SOURCES
from .state import DiscoveryState
from .vc_firms import VCFirm, load_vc_firms


def build_graph(firms: Sequence[VCFirm] | None = None):
    """Discovery: every report and every firm in ``vc_firms.yaml`` (or ``firms``) in parallel,
    then merge and export."""
    firms = load_vc_firms() if firms is None else firms
    builder = StateGraph(DiscoveryState, context_schema=Context)
    sources: list[str] = []
    for source in SOURCES:  # one extract node per report
        builder.add_node(source.node, make_extract_node(source))
        sources.append(source.node)
    for firm in firms:  # one scrape node per investor
        builder.add_node(firm.node, make_scrape_vc_node(firm))
        sources.append(firm.node)
    for node in sources:
        builder.add_edge(START, node)
    builder.add_node("merge", merge)
    builder.add_node("export", export)
    builder.add_edge(sources, "merge")  # waits for every source
    builder.add_edge("merge", "export")
    builder.add_edge("export", END)
    return builder.compile()


graph = build_graph()
