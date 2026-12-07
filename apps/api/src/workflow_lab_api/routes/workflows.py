"""Workflows routes: discovered from `langgraph.json`, data read from each workflow's database."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from workflow_lab.components.storage import Storage
from workflow_lab_api.contracts.workflows import (
    Dashboard,
    TableRows,
    WorkflowDetail,
    WorkflowSummary,
)
from workflow_lab_api.workflows import database, registry
from workflow_lab_api.workflows.dashboards import build_dashboard

router = APIRouter(prefix="/workflows", tags=["workflows"])

Root = Annotated[Path, Depends(registry.workspace_root)]


def _entry(root: Path, workflow_id: str) -> registry.WorkflowEntry:
    try:
        return registry.get_entry(root, workflow_id)
    except registry.UnknownWorkflowError:
        raise HTTPException(404, f"Unknown workflow: {workflow_id}") from None


def _database_url(root: Path, entry: registry.WorkflowEntry) -> str:
    url = registry.load_context(entry).database_url
    return registry.resolve_database_url(url, root)


def _summary(entry: registry.WorkflowEntry) -> WorkflowSummary:
    return WorkflowSummary(
        id=entry.id, project=entry.project, name=entry.name, description=entry.description
    )


@router.get("", response_model=list[WorkflowSummary])
def list_workflows(root: Root) -> list[WorkflowSummary]:
    return [_summary(e) for e in registry.load_registry(root).values()]


@router.get("/{workflow_id}", response_model=WorkflowDetail)
def get_workflow(workflow_id: str, root: Root) -> WorkflowDetail:
    entry = _entry(root, workflow_id)
    with database.connect(_database_url(root, entry)) as conn:
        tables = database.list_tables(conn)
    return WorkflowDetail(
        **_summary(entry).model_dump(),
        readme=entry.readme,
        graph_mermaid=registry.graph_mermaid(entry),
        tables=tables,
    )


@router.get("/{workflow_id}/tables/{table}", response_model=TableRows)
def get_table_rows(
    workflow_id: str,
    table: str,
    root: Root,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    search: str | None = None,
) -> TableRows:
    entry = _entry(root, workflow_id)
    with database.connect(_database_url(root, entry)) as conn:
        if conn is None:
            raise HTTPException(404, f"Unknown table: {workflow_id}/{table}")
        try:
            reflected, rows, total = database.page_rows(conn, table, page, page_size, search)
        except database.UnknownTableError:
            raise HTTPException(404, f"Unknown table: {workflow_id}/{table}") from None
    return TableRows(
        table=table,
        columns=database.columns_of(reflected),
        rows=rows,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{workflow_id}/dashboard", response_model=Dashboard)
def get_dashboard(workflow_id: str, root: Root) -> Dashboard:
    entry = _entry(root, workflow_id)
    context = registry.load_context(entry)
    storage = Storage(registry.resolve_storage_root(context.storage_root, root))
    url = registry.resolve_database_url(context.database_url, root)
    with database.connect(url) as conn:
        return build_dashboard(workflow_id, conn, storage)
