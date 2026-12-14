"""The Markdown digest: health AI papers grouped by clinical area."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from ..models import PaperRow


def render_digest(rows: list[PaperRow], run_date: date, lookback_days: int) -> str:
    """Health AI papers grouped by clinical area, one line each."""
    start = run_date - timedelta(days=lookback_days - 1)
    health = [r for r in rows if r.is_health_ai]
    lines = [
        f"# Health AI research digest: {start} to {run_date}",
        "",
        f"{len(rows)} arXiv papers summarized; {len(health)} apply AI to health.",
    ]
    by_area: dict[str, list[PaperRow]] = defaultdict(list)
    for row in health:
        by_area[row.clinical_area.strip().lower() or "general"].append(row)
    for area in sorted(by_area):
        lines += ["", f"## {area.capitalize()}", ""]
        for r in sorted(by_area[area], key=lambda r: r.title.lower()):
            lines.append(f"- [{r.title}]({r.url}): {r.one_line_summary}")
    return "\n".join(lines) + "\n"
