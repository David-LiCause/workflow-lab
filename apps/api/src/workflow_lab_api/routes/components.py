"""Components routes. STUB: returns sample data until Stream B reads the real components."""

from fastapi import APIRouter, HTTPException

from workflow_lab_api.contracts.components import (
    ComponentDetail,
    ComponentEvals,
    ComponentSummary,
    Signature,
)

router = APIRouter(prefix="/components", tags=["components"])

_SAMPLE = ComponentDetail(
    name="storage",
    summary="Sample data: read, write and list files under one root.",
    extra="storage",
    readme="# storage\n\nSample README.",
    spec="# storage SPEC\n\n1. Sample rule.",
    signatures=[
        Signature(
            name="Storage.write",
            signature="(self, path: str, data: bytes) -> None",
            doc="Sample docstring.",
        ),
    ],
)


@router.get("", response_model=list[ComponentSummary])
def list_components() -> list[ComponentSummary]:
    return [ComponentSummary(**_SAMPLE.model_dump(include=set(ComponentSummary.model_fields)))]


@router.get("/{name}", response_model=ComponentDetail)
def get_component(name: str) -> ComponentDetail:
    if name != _SAMPLE.name:
        raise HTTPException(404, f"Unknown component: {name}")
    return _SAMPLE


@router.get("/{name}/evals", response_model=ComponentEvals)
def get_component_evals(name: str) -> ComponentEvals:
    if name != _SAMPLE.name:
        raise HTTPException(404, f"Unknown component: {name}")
    return ComponentEvals(
        component=name,
        status="not_built",
        message="No evals package or eval results exist yet.",
        results=[],
    )
