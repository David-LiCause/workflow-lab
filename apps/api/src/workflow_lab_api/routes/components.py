"""Components routes: the catalog of `workflow_lab.components` and each component's evals."""

from fastapi import APIRouter, HTTPException

from workflow_lab_api.components import catalog
from workflow_lab_api.contracts.components import (
    ComponentDetail,
    ComponentEvals,
    ComponentSummary,
)

router = APIRouter(prefix="/components", tags=["components"])

EVALS_NOT_BUILT = (
    "No evals exist yet. Needs the planned evals/ package in workflow-lab (golden cases and "
    "scored runs per component) and a place to store eval results."
)


@router.get("", response_model=list[ComponentSummary])
def list_components() -> list[ComponentSummary]:
    return catalog.list_components()


@router.get("/{name}", response_model=ComponentDetail)
def get_component(name: str) -> ComponentDetail:
    detail = catalog.get_component(name)
    if detail is None:
        raise HTTPException(404, f"Unknown component: {name}")
    return detail


@router.get("/{name}/evals", response_model=ComponentEvals)
def get_component_evals(name: str) -> ComponentEvals:
    if name not in catalog.component_names():
        raise HTTPException(404, f"Unknown component: {name}")
    return ComponentEvals(component=name, status="not_built", message=EVALS_NOT_BUILT, results=[])
