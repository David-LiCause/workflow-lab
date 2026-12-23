"""The contract every backend implements. Internal to the component."""

from __future__ import annotations

from typing import Protocol

from ..component_signature import WebScraperInput, WebScraperOutput


class Fetcher(Protocol):
    """One way of fetching a page (local browser, unblocker API, test fake, ...)."""

    name: str
    calls: int  # requests made, for Metrics.service_calls
    cost_usd: float  # cost of those requests, for Metrics.cost_usd

    async def fetch(self, input: WebScraperInput) -> WebScraperOutput:
        """Fetch the page, with only the requested formats filled in. Raise `BackendError` on
        failure."""
        ...
