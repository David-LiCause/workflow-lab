"""Components tab contracts. Mirrored in `apps/web/src/api/components.ts`."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ComponentSummary(BaseModel):
    name: str  # package folder, e.g. "web_scraper"
    summary: str  # one line
    extra: str | None  # optional extra it needs, e.g. "scraper"


class Signature(BaseModel):
    name: str  # e.g. "Storage.write"
    signature: str  # e.g. "(self, path: str, data: bytes) -> None"
    doc: str


class ComponentDetail(ComponentSummary):
    readme: str  # Markdown
    spec: str  # Markdown
    signatures: list[Signature]


class EvalResult(BaseModel):
    name: str
    score: float
    passed: bool
    run_at: datetime


class ComponentEvals(BaseModel):
    """`status` is "not_built" until an evals package exists; `message` says what's missing."""

    component: str
    status: Literal["not_built", "ok"]
    message: str
    results: list[EvalResult]
