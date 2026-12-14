"""The investors whose portfolio pages Discovery scrapes, hand-curated in ``vc_firms.yaml``."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel, Field, model_validator

from workflow_lab.components.web_scraper import PageAction

VC_FIRMS_YAML = Path(__file__).with_name("vc_firms.yaml")


class VCFirm(BaseModel):
    firm_name: str = Field(min_length=1)
    urls: list[str] = Field(min_length=1, description="Pages listing its companies.")
    focus: Literal["health_only", "multi_sector"]
    actions: list[PageAction] = Field(
        default_factory=list, description="Browser steps run on each of its pages."
    )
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
    def instructions(self) -> str:
        """LLM instructions for extracting companies from this firm's pages."""
        hosts = ", ".join(sorted({urlparse(url).hostname or "" for url in self.urls}))
        return f"""\
The text is all or part of a portfolio page of {self.firm_name}, an investor (a venture firm, \
accelerator or corporate venture arm). Return one row per portfolio company listed, in order. If \
this part of the page lists no companies, return no rows.
- Skip everything that is not a portfolio company: navigation, team members, news and blog \
posts, funds, events, and {self.firm_name} itself.
- Copy names, descriptions, tags and status as written; do not research or guess.
- website is the company's own site. Leave it empty when the only link goes to {hosts} (the \
investor's own profile page), to LinkedIn or to other social media.
- Some names appear only as logo image text, such as "Acme-Logo" or "Acme logo": use the company \
name ("Acme").
- Decide is_health from the name, description and tags."""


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
