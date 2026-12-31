"""The digest evals' 10 calendars and their known answers.

One calendar for each source that can be read and needs the LLM. Each page was fetched on
2026-12-29 with the workflow's own scraper and page cleanup, then cut down by hand to the listing:
event names, dates, times, places and links. The events were read directly from the page, not
produced by running the workflow. The exceptions are Harvard Book Store and MIT Museum: their pages
are written by hand from what the live pages showed in a normal browser on 2026-12-30.

``run_date`` is the "today" the workflow is given. Where the page had too few events in the week
it was fetched, it is a date whose week has some. ``events`` are the ones to save, from
``run_date`` through 7 days later; every page also lists events outside that week.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

PAGES_DIR = Path(__file__).with_name("cases")


@dataclass(frozen=True)
class Calendar:
    source: str  # Source.name; the page is cases/<source>.md
    url: str  # where the page was fetched
    run_date: date
    # (title, start). Start is "YYYY-MM-DD HH:MM" Eastern, or "YYYY-MM-DD" with no listed time.
    events: tuple[tuple[str, str], ...]

    @property
    def page(self) -> str:
        return (PAGES_DIR / f"{self.source}.md").read_text(encoding="utf-8")


CALENDARS = (
    Calendar(  # only the "Harvard Science Book Talks" series is kept
        "harvard_book_store",
        "https://www.harvard.com/events/2026/12",
        date(2026, 12, 1),
        (("Kevin Hartnett at the Harvard Science Center", "2026-12-01 18:00"),),
    ),
    Calendar(  # dates with a weekday and no year, on their own lines above the title
        "mit_museum",
        "https://mitmuseum.mit.edu/programs/mit-museum-after-dark",
        date(2027, 1, 11),
        (("After Dark: Coral", "2027-01-14 18:00"),),
    ),
    Calendar(  # the same concert on several days, at different times
        "bso",
        "https://www.bso.org/special-ticket-opportunities",
        date(2027, 1, 12),
        (
            ("Tchaikovsky Symphonies Nos. 1 and 6", "2027-01-12 19:30"),
            ("Tchaikovsky Symphonies Nos. 3 and 4", "2027-01-14 19:30"),
            ("Tchaikovsky Symphonies Nos. 3 and 4", "2027-01-15 13:30"),
            ("Tchaikovsky Symphonies Nos. 3 and 4", "2027-01-16 20:00"),
            ("Tchaikovsky Symphonies Nos. 3 and 4", "2027-01-19 19:30"),
        ),
    ),
    Calendar(  # dates with no time
        "mit_open_learning",
        "https://openlearning.mit.edu/events",
        date(2027, 1, 5),
        (
            ("Inside the Deploying AI Online Course", "2027-01-06"),
            ("Inside the MIT xPRO Systems Engineering Online Certificate Program", "2027-01-07"),
        ),
    ),
    Calendar(  # many events, one line each, some all day or with no time
        "amc_boston",
        "https://activities.outdoors.org/s/?chapters=0015000001Sg061AAB",
        date(2026, 12, 29),
        (
            ("W3TT - Winter Trail Trace the Blue Hills 3 hour hike", "2026-12-30 09:45"),
            ("Young Family New Years in Carrabassett Valley / Sugarloaf", "2026-12-30 15:00"),
            ("Winter Trail Trace the Blue Hills - W4TT", "2026-12-30"),
            ("Hike the Franconia Ridge on New Year's Day", "2027-01-01"),
            ("Winter Trail Trace the Blue Hills - W4TT", "2027-01-02"),
            ("Winter Hike to South Moat (52WAV)", "2027-01-02 09:00"),
            ("W3TT - Winter Trail Trace the Blue Hills 3 hour hike", "2027-01-02 09:45"),
            ("New Year on Mt. Garfield", "2027-01-02 08:30"),
            ("SKATUTAKEE AND THUMB UP MOUNTAINS", "2027-01-03 10:00"),
            ("WHP: Mt. Waumbek and Starr King", "2027-01-03 08:00"),
            ("Winter Hike to Kearsarge North (52WAV)", "2027-01-03 08:30"),
            ("Mt. Watatic, Pratt Mountain, & Stony Top on a Tuesday", "2027-01-05"),
        ),
    ),
    Calendar(  # the date is on the line above the title
        "berkman_klein",
        "https://cyber.harvard.edu/events",
        date(2026, 11, 18),
        (
            ("Is Your Relationship With AI Healthy?", "2026-11-18 17:30"),
            ("AI & Political Freedom", "2026-11-19 12:20"),
            ("Crutch or Catalyst? How AI is Changing the Ways We Relate", "2026-11-19 17:00"),
            ("What is a Botluck?", "2026-11-23 12:20"),
        ),
    ),
    Calendar(  # left out: Mexodus, listed as "Today – Dec. 30, 2026, 12 a.m.", which is ambiguous
        "harvard_gazette",
        "https://news.harvard.edu/gazette/harvard-events/",
        date(2026, 12, 31),
        (
            ("Ordovician Oceans: Fossil Ancestors from the Deep", "2027-01-04 09:00"),
            ("Lunchtime Recital", "2027-01-06 12:15"),
        ),
    ),
    Calendar(  # weekday events before 4 PM are dropped, so the Feb 12 talk at 12:30 isn't saved
        "harvard_seas",
        # The workflow's fallback page: AGENTS.md says robots.txt disallows the filtered one.
        "https://events.seas.harvard.edu/",
        date(2027, 2, 8),
        (
            ("Digital Accessibility Trainings at Harvard", "2027-02-08"),
            ("Shriya Srinivasan", "2027-02-11 16:30"),
        ),
    ),
    Calendar(  # one long line; the next event is also shown above the list, with no time
        "venture_cafe",
        "https://community.venturecafecambridge.org/?lang=en",
        date(2027, 1, 21),
        (
            ("Thursday Gathering - January 21, 2027", "2027-01-21 16:30"),
            ("Thursday Gathering - January 28, 2027", "2027-01-28 16:30"),
        ),
    ),
    Calendar(  # dates with no year, and talks from the same evenings listed below the events.
        # Labels such as "22 days ago" are cut, since they only fit the day it was fetched.
        "ai_tinkerers",
        "https://boston.aitinkerers.org/",
        date(2026, 9, 28),
        (
            ("AI Tinkerers Boston: Agentic AI Systems", "2026-09-28 18:00"),
            ("AI Tinkerers Boston — Agentic GTM Builders Night (Oct 5)", "2026-10-05 18:00"),
        ),
    ),
)
