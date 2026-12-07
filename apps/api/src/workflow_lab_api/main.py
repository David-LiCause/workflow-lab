"""FastAPI app. Run from the workspace root with `make app` (data paths are relative to it)."""

from fastapi import APIRouter, FastAPI

from workflow_lab_api.routes import components, workflows

app = FastAPI(title="workflow-lab API")

api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


api.include_router(workflows.router)
api.include_router(components.router)
app.include_router(api)
