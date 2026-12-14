"""Event keys: one event per company, event type and day, however a site writes the name."""

from __future__ import annotations

import re

_SUFFIXES = re.compile(r"\b(inc|incorporated|llc|ltd|corp|corporation|co|plc|holdings)\b")


def event_key(company: str, event_type: str, event_date: str) -> str:
    """``"<normalized company>|<event_type>|<event_date>"``."""
    return f"{normalize_name(company)}|{event_type}|{event_date}"


def normalize_name(name: str) -> str:
    """Lowercase, drop punctuation and suffixes: ``"Acme Health, Inc."`` -> ``"acme health"``."""
    words = re.sub(r"[^\w\s]", " ", name.lower())
    return " ".join(_SUFFIXES.sub(" ", words).split())
