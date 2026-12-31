"""The calendars Digest reads. Each becomes a ``scrape_<name>`` and an ``extract_<name>`` node.

``unlocker=False`` marks a site that refuses automated requests: Bright Data is never used to get
around that, whatever ``use_unlocker`` says.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from components.web_scraper import PageAction

VENTURE_LANE_VENUE = "Venture Lane, 55 Court Street, Boston, MA 02108"


@dataclass(frozen=True)
class Source:
    name: str  # nodes scrape_<name> and extract_<name>; pages/<name>_<date>.md
    title: str  # the events table's `source`
    url: str
    kind: Literal["page", "tribe_api"] = "page"  # tribe_api: WordPress events JSON, no LLM
    fallback_url: str = ""  # read (as a page) when `url` fails
    extra_instructions: str = ""  # added to the LLM's instructions
    actions: tuple[PageAction, ...] = ()  # browser steps before the page is captured
    unlocker: bool = True
    weekday_evenings_only: bool = False  # drop weekday events that start before 4 PM

    @property
    def scrape_node(self) -> str:
        return f"scrape_{self.name}"

    @property
    def extract_node(self) -> str:
        return f"extract_{self.name}"


SOURCES: tuple[Source, ...] = (
    Source(
        "harvard_book_store",
        "Harvard Book Store",
        "https://www.harvard.com/events",
        extra_instructions='Return only events in the "Harvard Science Book Talks" series.',
        unlocker=False,
    ),
    Source(
        "bso",
        "Boston Symphony Orchestra",
        "https://www.bso.org/special-ticket-opportunities",
    ),
    Source(
        "mit_museum",
        "MIT Museum",
        "https://mitmuseum.mit.edu/programs/mit-museum-after-dark",
        unlocker=False,
    ),
    Source("harvard_fas", "Harvard FAS Science", "https://science.fas.harvard.edu/calendar"),
    Source(
        "venture_lane",
        "Venture Lane",
        "https://theventurelane.com/wp-json/tribe/events/v1/events?per_page=50",
        kind="tribe_api",
        fallback_url="https://theventurelane.com/programs-events/",
    ),
    Source("mit_open_learning", "MIT Open Learning", "https://openlearning.mit.edu/events"),
    Source(
        "amc_boston",
        "AMC Boston",
        "https://activities.outdoors.org/s/?chapters=0015000001Sg061AAB",
        # The listing is filled in by JavaScript well after the page loads.
        actions=(PageAction(kind="wait_for", js="document.body.innerText.length > 2000"),),
    ),
    Source("berkman_klein", "Berkman Klein Center", "https://cyber.harvard.edu/events"),
    Source(
        "harvard_gazette",
        "Harvard Gazette",
        "https://news.harvard.edu/gazette/harvard-events/",
    ),
    Source(
        "harvard_seas",
        "Harvard SEAS",
        "https://events.seas.harvard.edu/calendar?event_types%5B%5D=30342713163845",
        fallback_url="https://events.seas.harvard.edu/",
        weekday_evenings_only=True,
    ),
    Source(
        "venture_cafe",
        "Venture Café Cambridge",
        "https://community.venturecafecambridge.org/?lang=en",
    ),
    Source("ai_tinkerers", "Boston AI Tinkerers", "https://boston.aitinkerers.org/"),
)
