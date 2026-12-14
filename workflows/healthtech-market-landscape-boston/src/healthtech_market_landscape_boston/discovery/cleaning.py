"""Cleaning fetched portfolio pages before the LLM reads them."""

from __future__ import annotations

import re
import textwrap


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
