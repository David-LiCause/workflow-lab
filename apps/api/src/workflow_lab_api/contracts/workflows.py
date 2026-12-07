"""Workflows tab contracts. Mirrored in `apps/web/src/api/workflows.ts`."""

from typing import Any

from pydantic import BaseModel


class WorkflowSummary(BaseModel):
    id: str  # graph id in langgraph.json, e.g. "healthtech_news_collect"
    project: str  # folder under workflows/, e.g. "healthtech-news-events"
    name: str  # display name
    description: str


class ColumnInfo(BaseModel):
    name: str
    type: str  # SQL type as the database reports it


class TableInfo(BaseModel):
    name: str
    row_count: int
    columns: list[ColumnInfo]


class WorkflowDetail(WorkflowSummary):
    readme: str  # Markdown
    graph_mermaid: str  # graph.get_graph().draw_mermaid()
    tables: list[TableInfo]


class TableRows(BaseModel):
    """One page of a table. `total` counts rows matching `search`."""

    table: str
    columns: list[ColumnInfo]
    rows: list[dict[str, Any]]
    total: int
    page: int  # 1-based
    page_size: int
