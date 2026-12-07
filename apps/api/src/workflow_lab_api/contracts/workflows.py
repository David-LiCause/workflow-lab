"""Workflows tab contracts. Mirrored in `apps/web/src/api/workflows.ts`."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field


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
    graph_mermaid: str  # graph.get_graph().draw_mermaid(); "" if the graph can't be loaded
    tables: list[TableInfo]


class TableRows(BaseModel):
    """One page of a table. `total` counts rows matching `search`."""

    table: str
    columns: list[ColumnInfo]
    rows: list[dict[str, Any]]
    total: int
    page: int  # 1-based
    page_size: int


# Dashboard: one per workflow, built from a small config in the API. Each widget carries its
# data; `error` is set (and the data left empty) when its table or file doesn't exist yet.


class KpiWidget(BaseModel):
    kind: Literal["kpi"] = "kpi"
    title: str
    value: float | None = None
    detail: str = ""
    error: str | None = None


class BarWidget(BaseModel):
    """Data for a Tremor BarChart: rows keyed by `index`, one bar series per category."""

    kind: Literal["bar"] = "bar"
    title: str
    index: str
    categories: list[str]
    data: list[dict[str, Any]] = []
    layout: Literal["horizontal", "vertical"] = "horizontal"
    stacked: bool = False
    error: str | None = None


class TableWidget(BaseModel):
    kind: Literal["table"] = "table"
    title: str
    columns: list[str]
    rows: list[dict[str, Any]] = []
    error: str | None = None


class MarkdownWidget(BaseModel):
    kind: Literal["markdown"] = "markdown"
    title: str
    content: str = ""
    source: str | None = None  # storage path of the file shown
    error: str | None = None


Widget = Annotated[
    KpiWidget | BarWidget | TableWidget | MarkdownWidget, Field(discriminator="kind")
]


class Dashboard(BaseModel):
    workflow_id: str
    widgets: list[Widget]
