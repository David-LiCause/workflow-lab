from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from workflow_lab.metrics import Metrics

from ..models import Company, Extracted, ExtractedVC, ReviewItem


def merge_dicts(left: dict | None, right: dict | None) -> dict:
    return {**(left or {}), **(right or {})}


class VCTask(TypedDict):
    """Input of one ``scrape_vc`` task, sent from START once per firm."""

    firm: str  # VCFirm.slug


class DiscoveryState(TypedDict, total=False):
    # Source nodes run in parallel, so everything they write has a reducer that combines.
    report_paths: Annotated[dict[str, str], merge_dicts]  # source name -> report used
    extracted: Annotated[dict[str, list[Extracted]], merge_dicts]  # source name -> rows
    vc_snapshots: Annotated[dict[str, list[str]], merge_dicts]  # vc source id -> page snapshots
    # vc source id (vc_<slug>) -> rows; only firms whose pages all loaded and listed companies
    vc_extracted: Annotated[dict[str, list[ExtractedVC]], merge_dicts]
    review_queue: Annotated[list[ReviewItem], operator.add]
    errors: Annotated[list[str], operator.add]
    metrics: Annotated[list[Metrics], operator.add]  # one per component call
    companies: list[Company]  # from merge
    inserted: int  # companies counts, from export
    updated: int
    missing: int
