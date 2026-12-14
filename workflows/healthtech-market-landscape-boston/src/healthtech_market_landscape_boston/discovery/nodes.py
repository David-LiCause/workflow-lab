"""Discovery nodes. Each reads state, does one job, and returns a partial update."""

from __future__ import annotations

import re
import textwrap
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from langgraph.runtime import Runtime

from workflow_lab.components.text_to_structured_data import (
    TextToStructuredDataInput,
    text_to_structured_data,
)
from workflow_lab.components.web_scraper import WebScraperInput, web_scraper

from ..context import USER_AGENT, Context, get_context
from ..models import (
    COMPANIES_TABLE,
    REVIEW_QUEUE_TABLE,
    VC_TABLE,
    Company,
    Extracted,
    ExtractedVC,
    PortfolioCompanyRow,
    ReviewItem,
)
from .sources import SOURCES, ReportSource
from .state import DiscoveryState, VCTask
from .vc_firms import VCFirm

CACHE_DIR = "cache/extract"  # under the storage root
VC_SNAPSHOT_DIR = "snapshots/vc"  # under the storage root
VC_ARCHETYPE = "unclassified"
VC_FETCH_TIMEOUT_S = 240  # long lists with clicking or scrolling take a minute or more
VC_MIN_CHARS = 500  # some portfolio pages are short lists
# scrape_vc tasks run in parallel and each fetch starts a browser: cap how many run at once.
_browsers = threading.BoundedSemaphore(4)

Node = Callable[[DiscoveryState, Runtime[Context]], dict[str, Any]]


def make_extract_node(source: ReportSource) -> Node:
    """Node: newest report for ``source`` -> rows via the LLM; rejects go to the review queue."""

    def extract(state: DiscoveryState, runtime: Runtime[Context]) -> dict[str, Any]:
        context = get_context(runtime)
        path = context.storage.latest(source.report_pattern)
        if path is None:
            return {"errors": [f"{source.name}: no report matches {source.report_pattern}"]}

        result = text_to_structured_data(
            TextToStructuredDataInput(
                text=context.storage.read_text(path),
                instructions=source.instructions,
                cache_dir=_local_cache_dir(context.storage_root),
            ),
            row_model=source.row_model,
            llm=context.llm,
        ).output
        rows: list[Extracted] = []
        review: list[ReviewItem] = []

        def to_review(kind: str, reason: str, raw: Any, confidence: float | None) -> None:
            review.append(
                ReviewItem(
                    source_file=path,
                    item=len(review) + 1,
                    kind=kind,
                    reason=reason,
                    raw=raw,
                    extraction_confidence=confidence,
                )
            )

        for rejected in result.rejected:
            to_review(rejected.kind, rejected.reason, rejected.raw, rejected.extraction_confidence)

        seen: set[str] = set()
        for extracted in result.rows:
            row, confidence = extracted.row, extracted.extraction_confidence
            domain = normalize_domain(row.website)
            if source.units_of_parent:
                key = f"{_slug(row.parent_company)}/{_slug(row.name)}"
            else:
                key = domain or f"name:{normalize_name(row.name)}"
            if key in seen:
                to_review(
                    "duplicate", f"duplicate key {key!r}", row.model_dump(mode="json"), confidence
                )
                continue
            seen.add(key)
            rows.append(
                source.extracted_model(
                    **row.model_dump(),
                    key=key,
                    domain=domain,
                    source_file=path,
                    extraction_confidence=confidence,
                    extraction_notes=extracted.extraction_notes,
                )
            )
        return {
            "report_paths": {source.name: path},
            "extracted": {source.name: rows},
            "review_queue": review,
        }

    extract.__name__ = source.node
    return extract


def make_scrape_vc_node(
    firms: Sequence[VCFirm],
) -> Callable[[VCTask, Runtime[Context]], dict[str, Any]]:
    """Node ``scrape_vc``. The graph sends it one task per firm, run in parallel; each task takes
    one firm's pages -> snapshots -> portfolio companies via the LLM.

    A snapshot from the same run date is reused instead of fetching the page again, and the
    extraction is cached, so a rerun on the same day makes no fetches and no API calls.
    Multi-sector firms keep only health companies. If a page fails to load, the pages list no
    companies, or anything else fails for a firm (such as an LLM error), the firm is logged in
    ``errors`` and contributes no rows, so its companies are not marked missing; the other firms'
    tasks carry on.
    """
    by_slug = {firm.slug: firm for firm in firms}

    def scrape_vc(task: VCTask, runtime: Runtime[Context]) -> dict[str, Any]:
        firm = by_slug[task["firm"]]
        try:
            return _scrape_firm(firm, get_context(runtime))
        except Exception as exc:  # one firm's failure must not cancel the other firms' tasks
            return {"errors": [f"{firm.source_id}: {type(exc).__name__}: {exc}"]}

    return scrape_vc


def _scrape_firm(firm: VCFirm, context: Context) -> dict[str, Any]:
    """One ``scrape_vc`` task: see ``make_scrape_vc_node``."""
    instructions = vc_instructions(firm)
    firm_domains = {normalize_domain(url) for url in firm.urls}
    snapshots: list[str] = []
    rows: list[ExtractedVC] = []
    review: list[ReviewItem] = []
    seen: set[str] = set()
    found = 0  # companies on the pages, before the health filter

    for n, url in enumerate(firm.urls, start=1):
        path = f"{VC_SNAPSHOT_DIR}/{firm.slug}-{n}_{context.run_date.isoformat()}.md"
        if context.storage.exists(path):
            text = context.storage.read_text(path)
        else:
            request = WebScraperInput(
                url=url,
                formats=["markdown"],
                actions=firm.actions,
                timeout_s=VC_FETCH_TIMEOUT_S,
                min_chars=VC_MIN_CHARS,
                user_agent=USER_AGENT,
                backends=context.scraper_backends,
            )
            with _browsers:
                fetched = web_scraper(request).output
            if not fetched.ok:
                return {
                    "vc_snapshots": {firm.source_id: snapshots},
                    "review_queue": review,
                    "errors": [f"{firm.source_id}: {url}: {'; '.join(fetched.failures)}"],
                }
            text = clean_portfolio_markdown(fetched.markdown or "")
            context.storage.write_text(path, text)
        snapshots.append(path)

        result = text_to_structured_data(
            TextToStructuredDataInput(
                text=split_long_lines(text, firm.chunk_chars),
                instructions=instructions,
                max_chunk_chars=firm.chunk_chars,
                cache_dir=_local_cache_dir(context.storage_root),
            ),
            row_model=PortfolioCompanyRow,
            llm=context.llm,
        ).output
        review.extend(
            ReviewItem(
                source_file=path,
                item=i,
                kind=rejected.kind,
                reason=rejected.reason,
                raw=rejected.raw,
                extraction_confidence=rejected.extraction_confidence,
            )
            for i, rejected in enumerate(result.rejected, start=1)
        )
        for extracted in result.rows:
            found += 1
            row = extracted.row
            if firm.focus == "multi_sector" and not row.is_health:
                continue
            domain = normalize_domain(row.website)
            if domain in firm_domains:  # a link to the firm's own profile page
                row = row.model_copy(update={"website": ""})
                domain = ""
            key = domain or f"name:{normalize_name(row.name)}"
            if key in seen:  # the same company twice, e.g. featured and in the list
                continue
            seen.add(key)
            rows.append(
                ExtractedVC(
                    **row.model_dump(),
                    firm=firm.firm_name,
                    key=key,
                    domain=domain,
                    source_file=path,
                    extraction_confidence=extracted.extraction_confidence,
                    extraction_notes=extracted.extraction_notes,
                )
            )

    update: dict[str, Any] = {"vc_snapshots": {firm.source_id: snapshots}, "review_queue": review}
    if not found:
        return {**update, "errors": [f"{firm.source_id}: no companies found"]}
    return {**update, "vc_extracted": {firm.source_id: rows}}


def vc_instructions(firm: VCFirm) -> str:
    hosts = ", ".join(sorted({urlparse(url).hostname or "" for url in firm.urls}))
    return f"""\
The text is all or part of a portfolio page of {firm.firm_name}, an investor (a venture firm, \
accelerator or corporate venture arm). Return one row per portfolio company listed, in order. If \
this part of the page lists no companies, return no rows.
- Skip everything that is not a portfolio company: navigation, team members, news and blog \
posts, funds, events, and {firm.firm_name} itself.
- Copy names, descriptions, tags and status as written; do not research or guess.
- website is the company's own site. Leave it empty when the only link goes to {hosts} (the \
investor's own profile page), to LinkedIn or to other social media.
- Some names appear only as logo image text, such as "Acme-Logo" or "Acme logo": use the company \
name ("Acme").
- Decide is_health from the name, description and tags."""


def merge(state: DiscoveryState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Map every source's rows to companies and dedupe.

    Rows with a domain merge by domain. A row without a website merges into a company with the
    same normalized name, if there is one. Big tech units are keyed parent/unit, so units that
    share their parent's website stay separate. Report rows come before VC rows, so a company
    found in a report takes that report's archetype.
    """
    companies: dict[str, Company] = {}
    by_name: dict[str, str] = {}  # normalized name -> company key
    extracted = state.get("extracted", {})

    # (source id, archetype, parent company, row)
    pairs: list[tuple[str, str, str, Extracted]] = [
        (
            s.source_id,
            s.archetype,
            getattr(row, "parent_company", "") if s.units_of_parent else "",
            row,
        )
        for s in SOURCES
        for row in extracted.get(s.name, [])
    ]
    pairs += [
        (source_id, VC_ARCHETYPE, "", row)
        for source_id, rows in sorted(state.get("vc_extracted", {}).items())
        for row in rows
    ]
    pairs.sort(key=lambda pair: pair[3].key.startswith("name:"))  # name-only rows last
    for source_id, archetype, parent_company, row in pairs:
        key = row.key
        if key.startswith("name:"):
            key = by_name.get(key.removeprefix("name:"), key)
        company = companies.get(key)
        if company is None:
            company = companies[key] = Company(
                key=key,
                name=row.name,
                parent_company=parent_company,
                website=row.website,
                domain=row.domain,
                archetype=archetype,
                extraction_confidence=row.extraction_confidence,
            )
            by_name.setdefault(normalize_name(row.name), key)
        company.sources = _union(company.sources, [source_id])
        company.source_files = _union(company.source_files, [row.source_file])
        company.extraction_confidence = min(
            company.extraction_confidence, row.extraction_confidence
        )
    return {"companies": list(companies.values())}


def export(state: DiscoveryState, runtime: Runtime[Context]) -> dict[str, Any]:
    """Write each source's rows, the companies table and the review queue.

    Companies keep their ``first_seen``. A company found this run is ``new`` on the day it was
    first seen and ``active`` after; one not found is ``missing`` (never deleted), but only when
    every one of its sources ran this run. If any of them failed, the company may simply not have
    matched (a name-only row only merges by name when another source has its website), so it
    keeps its status.
    """
    context = get_context(runtime)
    db, today = context.db, context.run_date
    extracted = state.get("extracted", {})
    vc_extracted = state.get("vc_extracted", {})
    for source in SOURCES:
        db.ensure_table(source.table, source.extracted_model, key="key")
        if source.name in extracted:
            db.upsert(source.table, extracted[source.name])
    db.ensure_table(VC_TABLE, ExtractedVC, key=["firm", "key"])
    db.upsert(VC_TABLE, [row for rows in vc_extracted.values() for row in rows])
    db.ensure_table(REVIEW_QUEUE_TABLE, ReviewItem, key=["source_file", "item"])
    db.upsert(REVIEW_QUEUE_TABLE, state.get("review_queue", []))

    db.ensure_table(COMPANIES_TABLE, Company, key="key")
    previous = {c.key: c for c in db.read(COMPANIES_TABLE, Company)}
    found = {c.key for c in state.get("companies", [])}
    ran = {s.source_id for s in SOURCES if s.name in extracted} | set(vc_extracted)

    rows: list[Company] = []
    for company in state.get("companies", []):
        first_seen = previous[company.key].first_seen if company.key in previous else today
        status = "new" if first_seen == today else "active"
        rows.append(
            company.model_copy(
                update={"first_seen": first_seen, "last_seen": today, "status": status}
            )
        )
    missing = [
        old.model_copy(update={"status": "missing"})
        for key, old in previous.items()
        if key not in found and set(old.sources) <= ran
    ]
    result = db.upsert(COMPANIES_TABLE, rows + missing)
    return {
        "inserted": result.inserted,
        "updated": result.updated,
        "missing": sum(c.status == "missing" for c in [*rows, *missing]),
    }


def clean_portfolio_markdown(markdown: str) -> str:
    """Replace images with their alt text (often the only place a logo-only page names a
    company), and squeeze blank lines, to cut what the LLM reads."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", markdown)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def split_long_lines(text: str, max_chars: int) -> str:
    """Break lines longer than ``max_chars``: between adjacent Markdown links first, then at
    spaces. Extraction splits text into chunks only between lines, so one huge line (a whole
    list rendered on one line) would otherwise go to the LLM as a single chunk."""
    lines: list[str] = []
    for line in text.split("\n"):
        if len(line) <= max_chars:
            lines.append(line)
            continue
        for piece in re.sub(r"\)\s*\[", ")\n[", line).split("\n"):
            lines.extend(
                textwrap.wrap(piece, max_chars, break_long_words=False, break_on_hyphens=False)
            )
    return "\n".join(lines)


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


def _slug(name: str) -> str:
    return normalize_name(name).replace(" ", "-")


def _union(left: list[str], right: list[str]) -> list[str]:
    return left + [x for x in right if x not in left]


def _local_cache_dir(storage_root: str) -> Path | None:
    """The extraction cache lives under a local storage root; no cache for bucket URLs yet."""
    if "://" in storage_root:
        return None
    return Path(storage_root).expanduser() / CACHE_DIR
