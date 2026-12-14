"""Cleaning fetched listing pages before the LLM reads them."""

from __future__ import annotations

import re


def clean_markdown(markdown: str) -> str:
    """Drop images and the site navigation above the first article, to cut what the LLM reads."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", markdown)
    first_article = re.search(r"^#{2,4}\s+\[", text, re.MULTILINE)  # a linked headline
    if first_article:
        text = text[first_article.start() :]
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()
