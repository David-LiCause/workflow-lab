"""Workflows routes. STUB: returns sample data until Stream A reads the real workflows."""

from fastapi import APIRouter, HTTPException, Query

from workflow_lab_api.contracts.workflows import (
    ColumnInfo,
    TableInfo,
    TableRows,
    WorkflowDetail,
    WorkflowSummary,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])

_COLUMNS = [
    ColumnInfo(name="key", type="VARCHAR"),
    ColumnInfo(name="company", type="VARCHAR"),
    ColumnInfo(name="event_type", type="VARCHAR"),
    ColumnInfo(name="event_date", type="DATE"),
]
_ROWS = [
    {
        "key": "acme|funding|2026-11-02",
        "company": "Acme Health",
        "event_type": "funding",
        "event_date": "2026-11-02",
    },
    {
        "key": "bolt|acquisition|2026-11-10",
        "company": "Bolt Care",
        "event_type": "acquisition",
        "event_date": "2026-11-10",
    },
]
_SAMPLE = WorkflowDetail(
    id="healthtech_news_collect",
    project="healthtech-news-events",
    name="Health tech news events",
    description="Sample data: funding, acquisition, IPO and layoff events from news sites.",
    readme="# healthtech-news-events\n\nSample README.",
    graph_mermaid="graph TD;\n  __start__-->scrape;\n  scrape-->merge;\n  merge-->export;\n"
    "  export-->__end__;",
    tables=[TableInfo(name="events", row_count=len(_ROWS), columns=_COLUMNS)],
)


@router.get("", response_model=list[WorkflowSummary])
def list_workflows() -> list[WorkflowSummary]:
    return [WorkflowSummary(**_SAMPLE.model_dump(include=set(WorkflowSummary.model_fields)))]


@router.get("/{workflow_id}", response_model=WorkflowDetail)
def get_workflow(workflow_id: str) -> WorkflowDetail:
    if workflow_id != _SAMPLE.id:
        raise HTTPException(404, f"Unknown workflow: {workflow_id}")
    return _SAMPLE


@router.get("/{workflow_id}/tables/{table}", response_model=TableRows)
def get_table_rows(
    workflow_id: str,
    table: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    search: str | None = None,
) -> TableRows:
    if workflow_id != _SAMPLE.id or table != "events":
        raise HTTPException(404, f"Unknown table: {workflow_id}/{table}")
    rows = [r for r in _ROWS if not search or search.lower() in str(r).lower()]
    start = (page - 1) * page_size
    return TableRows(
        table=table,
        columns=_COLUMNS,
        rows=rows[start : start + page_size],
        total=len(rows),
        page=page,
        page_size=page_size,
    )
