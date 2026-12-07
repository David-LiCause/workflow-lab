"""Workflows routes match their contracts. STUB cases: replace as the real routes land."""

import pytest
from fastapi.testclient import TestClient

from workflow_lab_api.contracts.workflows import TableRows, WorkflowDetail, WorkflowSummary
from workflow_lab_api.main import app

client = TestClient(app)


def test_routes_match_contracts():
    workflows = [WorkflowSummary.model_validate(w) for w in client.get("/api/workflows").json()]
    assert workflows
    detail = WorkflowDetail.model_validate(client.get(f"/api/workflows/{workflows[0].id}").json())
    table = detail.tables[0].name
    response = client.get(f"/api/workflows/{detail.id}/tables/{table}", params={"page_size": 1})
    assert TableRows.model_validate(response.json()).page_size == 1


@pytest.mark.parametrize("path", ["/api/workflows/nope", "/api/workflows/nope/tables/x"])
def test_unknown_ids_404(path):
    assert client.get(path).status_code == 404
