"""web_scraper: see ``README.md``."""

from workflow_lab.components.web_scraper.component_signature import (
    PageAction,
    WebScraperInput,
    WebScraperOutput,
)
from workflow_lab.components.web_scraper.web_scraper import web_scraper

# Exactly one function (the entry point), plus Pydantic models and exceptions.
__all__ = ["PageAction", "WebScraperInput", "WebScraperOutput", "web_scraper"]
