"""State passed between the digest nodes. Plain data only: clients live on ``Context``."""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from components.metrics import Metrics

from ..models import Event, ReviewItem


class SourceStatus(TypedDict):
    read: bool
    reason: str  # why it is unread; empty when read
    url: str


class SavedFile(TypedDict):
    path: str  # under the storage root
    url: str  # where it was fetched from


def merge_dicts(left: dict | None, right: dict | None) -> dict:
    return {**(left or {}), **(right or {})}


class DigestState(TypedDict, total=False):
    # Source nodes run in parallel, so everything they write has a reducer that combines.
    pages: Annotated[dict[str, list[SavedFile]], merge_dicts]  # from scrape; [] if it failed
    source_events: Annotated[dict[str, list[Event]], merge_dicts]  # source name -> in window
    sources: Annotated[dict[str, SourceStatus], merge_dicts]  # source name -> read or unread
    review_queue: Annotated[list[ReviewItem], operator.add]
    errors: Annotated[list[str], operator.add]
    metrics: Annotated[list[Metrics], operator.add]  # one per component call
    events: list[Event]  # from merge
    inserted: int  # events counts, from export
    updated: int
    subject: str  # the digest, from render
    text: str
    html: str
    email_status: str  # "sent", or "not sent: <why>"
