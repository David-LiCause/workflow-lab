"""The investors whose portfolio pages Discovery scrapes, hand-curated in ``vc_firms.yaml``."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

from workflow_lab.components.web_scraper import Action

VC_FIRMS_YAML = Path(__file__).with_name("vc_firms.yaml")


class FirmAction(BaseModel):
    """A browser step run on each of a firm's pages (a web_scraper ``Action``)."""

    kind: Literal["scroll_until_stable", "scroll_to_bottom", "click_until_gone", "wait_for"]
    selector: str | None = None
    text: str | None = None
    js: str | None = None
    max_iterations: int = Field(20, ge=1)

    @model_validator(mode="after")
    def _has_target(self) -> FirmAction:
        if self.kind == "click_until_gone" and not (self.selector or self.text):
            raise ValueError("click_until_gone needs a selector or text")
        if self.kind == "wait_for" and not (self.selector or self.js):
            raise ValueError("wait_for needs a selector or js")
        return self

    def to_action(self) -> Action:
        return Action(**self.model_dump())


class VCFirm(BaseModel):
    firm_name: str = Field(min_length=1)
    urls: list[str] = Field(min_length=1, description="Pages listing its companies.")
    focus: Literal["health_only", "multi_sector"]
    actions: list[FirmAction] = Field(default_factory=list)
    # Characters of page text per LLM call. Every company on a chunk is a row in one reply, so
    # pages that pack many names into little text (a plain list of names) need smaller chunks.
    chunk_chars: int = Field(2000, ge=200)
    notes: str = ""  # page quirks

    @model_validator(mode="after")
    def _https_urls(self) -> VCFirm:
        bad = [u for u in self.urls if not re.fullmatch(r"https://\S+", u)]
        if bad:
            raise ValueError(f"urls must be https: {bad}")
        return self

    @property
    def slug(self) -> str:
        """``"F-Prime Capital"`` -> ``"f_prime_capital"``; names the source and snapshots."""
        return re.sub(r"[^a-z0-9]+", "_", self.firm_name.lower()).strip("_")

    @property
    def source_id(self) -> str:
        return f"vc_{self.slug}"

    @property
    def scraper_actions(self) -> tuple[Action, ...]:
        return tuple(a.to_action() for a in self.actions)


def load_vc_firms(path: Path = VC_FIRMS_YAML) -> list[VCFirm]:
    """Read and validate the firms. Raises ``ValueError`` on a duplicate firm, slug or URL."""
    firms = [VCFirm.model_validate(item) for item in yaml.safe_load(path.read_text()) or []]
    for label, values in (
        ("firm_name", [f.firm_name.lower() for f in firms]),
        ("slug", [f.slug for f in firms]),
        ("url", [u.lower() for f in firms for u in f.urls]),
    ):
        duplicates = sorted({v for v in values if values.count(v) > 1})
        if duplicates:
            raise ValueError(f"duplicate {label} in {path.name}: {duplicates}")
    return firms
