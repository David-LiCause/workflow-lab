---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# healthtech-news-events

## Description

Tracks funding rounds, layoffs, acquisitions and IPOs in health tech. **Collect** scrapes news
listing pages (Healthcare Dive, Fierce Healthcare, MedCity News; see `collect/sources.py`), has
Claude extract the events, and merges the same story from several pages or sites into one row of
`events`.

## Interface

<!-- interface:start (generated: standards/conformance-tests/workflow_interface.py) -->

### Inputs

`Context` (`context.py`): settings for a run. Fields left out use their defaults.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_root` | `str` | computed | Local path or bucket URL for page snapshots and the extraction cache. Default: $HEALTHTECH_NEWS_EVENTS_STORAGE_ROOT, else data/storage/healthtech-news-events. |
| `database_url` | `str` | computed | SQLAlchemy URL for the events and review_queue tables. Default: $HEALTHTECH_NEWS_EVENTS_DATABASE_URL, else sqlite:///data/db/healthtech-news-events/events.db. |
| `model` | `str` | `'claude-sonnet-5-5'` | Claude model used for extraction |
| `run_date` | `date` | computed | Date recorded on rows and snapshots. Default: today. |
| `use_unlocker` | `bool` | `False` | Fall back to Bright Data when a page is blocked (paid; off by default) |

### `collect` graph

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	scrape_healthcaredive(scrape_healthcaredive)
	scrape_fierce(scrape_fierce)
	scrape_medcity(scrape_medcity)
	merge(merge)
	export(export)
	__end__([<p>__end__</p>]):::last
	__start__ --> scrape_fierce;
	__start__ --> scrape_healthcaredive;
	__start__ --> scrape_medcity;
	merge --> export;
	scrape_fierce --> merge;
	scrape_healthcaredive --> merge;
	scrape_medcity --> merge;
	export --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

### `collect` outputs

**`events`** (`Event`): A row of the ``events`` table: Collect's output. Key: ``key``. One row per company, event type and day; the same event on several sites merges into one.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str` | required | `<normalized company>\|<event_type>\|<event_date>`. |
| `company` | `str` | required | The company the event is about, as first written. |
| `event_type` | `Literal['funding', 'layoff', 'acquisition', 'ipo']` | required | funding, layoff, acquisition or ipo. |
| `event_date` | `date` | required | The article's publication date. |
| `headline` | `str` | required | Headline of the first article found. |
| `summary` | `str` | `''` | One line on the event, from the page. |
| `amount_usd` | `int \| None` | `None` | Round size, deal value or IPO amount, in USD; null if not given. |
| `employees_affected` | `int \| None` | `None` | Jobs cut, for a layoff; null if not given. |
| `counterparty` | `str` | `''` | Acquirer, or named investors; empty otherwise. |
| `sources` | `list[str]` | `list()` | News sources that reported it, e.g. fierce. |
| `article_urls` | `list[str]` | `list()` | Every article's URL. |
| `source_files` | `list[str]` | `list()` | Page snapshots it came from, under the storage root. |
| `extraction_confidence` | `float` | required | LLM confidence, 0-1: lowest across copies. |
| `first_seen` | `date \| None` | `None` | Run date of the first run that found it. |

**`review_queue`** (`ReviewItem`): A row that was not loaded, with the reason. Key: ``(source_file, item)``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `source_file` | `str` | required | Page snapshot the row came from. |
| `item` | `int` | required | 1-based position among this file's review items. |
| `kind` | `str` | required | validation_error or low_confidence. |
| `reason` | `str` | required | Why the row was not loaded. |
| `raw` | `dict[str, Any] \| str` | required | The row as the LLM returned it. |
| `extraction_confidence` | `float \| None` | `None` | LLM confidence, 0-1. |

<!-- interface:end -->

## Run

```bash
uv run python -m healthtech_news_events.collect   # from the workspace root
```

Needs the local browser (`uv run crawl4ai-setup`, once) and Claude credentials
(`ANTHROPIC_API_KEY` or an `ant auth login` sign-in). A rerun on the same day reuses the day's
page snapshots and cached extractions, so it makes no fetches or API calls.

## Known limits

- Reads headlines and summaries on listing pages, not full articles.
- A merger can produce one event per party (for example Rush and Endeavor).
- The same story dated differently on two sites becomes two events.
- Events are never removed; review rows that failed validation or had low confidence in
  `review_queue`.
- Sites left out: STAT, MobiHealthNews and Healthcare IT News block AI crawlers, and Becker's has a
  captcha. Check `robots.txt` and the terms of use before adding a site.
