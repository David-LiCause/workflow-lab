from fastapi.testclient import TestClient

from workflow_lab_api.main import app


def test_health():
    assert TestClient(app).get("/api/health").json() == {"status": "ok"}
