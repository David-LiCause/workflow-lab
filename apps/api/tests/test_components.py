"""Components routes match their contracts. STUB cases: replace as the real routes land."""

import pytest
from fastapi.testclient import TestClient

from workflow_lab_api.contracts.components import (
    ComponentDetail,
    ComponentEvals,
    ComponentSummary,
)
from workflow_lab_api.main import app

client = TestClient(app)


def test_routes_match_contracts():
    components = [ComponentSummary.model_validate(c) for c in client.get("/api/components").json()]
    assert components
    name = components[0].name
    ComponentDetail.model_validate(client.get(f"/api/components/{name}").json())
    evals = ComponentEvals.model_validate(client.get(f"/api/components/{name}/evals").json())
    assert evals.status == "not_built"


@pytest.mark.parametrize("path", ["/api/components/nope", "/api/components/nope/evals"])
def test_unknown_ids_404(path):
    assert client.get(path).status_code == 404
