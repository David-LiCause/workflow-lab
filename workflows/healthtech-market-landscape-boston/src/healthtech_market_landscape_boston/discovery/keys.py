"""Company keys: a normalized website domain, or a normalized name when there is no website."""

from __future__ import annotations

import re
from urllib.parse import urlparse


def normalize_domain(url: str) -> str:
    """``"https://www.Example.com/about"`` -> ``"example.com"``; ``""`` if there is no host."""
    url = url.strip().lower()
    if not url:
        return ""
    if "://" not in url:
        url = "https://" + url
    return (urlparse(url).hostname or "").removeprefix("www.")


_SUFFIXES = re.compile(r"\b(inc|incorporated|llc|ltd|corp|corporation|co|plc|holdings)\b")


def normalize_name(name: str) -> str:
    """Lowercase, drop punctuation and suffixes: ``"Acme Health, Inc."`` -> ``"acme health"``."""
    words = re.sub(r"[^\w\s]", " ", name.lower())
    return " ".join(_SUFFIXES.sub(" ", words).split())


def slug(name: str) -> str:
    """``"Isomorphic Labs"`` -> ``"isomorphic-labs"``: for parent/unit keys."""
    return normalize_name(name).replace(" ", "-")
