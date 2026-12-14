---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# healthtech-market-landscape-boston

## Description

A market map of Boston-area healthcare and health tech companies. **Discovery** has Claude extract
companies from three research reports (`research/reports/<source>_<date>.md` in storage) and from
investors' portfolio pages (`discovery/vc_firms.yaml`), then merges them into one deduplicated
`companies` table. Enrichment, a second workflow, is planned.

## Interface

<!-- interface:start (generated: standards/conformance-tests/workflow_interface.py) -->

### Inputs

`Context` (`context.py`): settings for a run. Fields left out use their defaults.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_root` | `str` | computed | Local path or bucket URL for reports, page snapshots and the extraction cache. Default: $HEALTHTECH_MARKET_LANDSCAPE_BOSTON_STORAGE_ROOT, else data/storage/healthtech-market-landscape-boston. |
| `database_url` | `str` | computed | SQLAlchemy URL for the companies, extracted_* and review_queue tables. Default: $HEALTHTECH_MARKET_LANDSCAPE_BOSTON_DATABASE_URL, else sqlite:///data/db/healthtech-market-landscape-boston/companies.db. |
| `model` | `str` | `'claude-sonnet-5-5'` | Claude model used for extraction |
| `run_date` | `date` | computed | Date recorded on rows and snapshots. Default: today. |
| `use_unlocker` | `bool` | `False` | Fall back to Bright Data when a page is blocked (paid; off by default) |

### `discovery` graph

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	extract_incumbents(extract_incumbents)
	extract_big_tech(extract_big_tech)
	extract_landscape(extract_landscape)
	scrape_vc(scrape_vc)
	merge(merge)
	export(export)
	__end__([<p>__end__</p>]):::last
	__start__ --> extract_big_tech;
	__start__ --> extract_incumbents;
	__start__ --> extract_landscape;
	__start__ -.-> scrape_vc;
	extract_big_tech --> merge;
	extract_incumbents --> merge;
	extract_landscape --> merge;
	merge --> export;
	scrape_vc --> merge;
	export --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

### `discovery` outputs

**`companies`** (`Company`): A row of the ``companies`` table: Discovery's output. Key: ``key``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str` | required | Website domain; `<parent>/<unit>` for a big tech unit; `name:<name>` if no website. |
| `name` | `str` | required | Company name, from the first source that listed it. |
| `parent_company` | `str` | `''` | Parent company, for big tech units only. |
| `website` | `str` | `''` | Website URL; empty if no source gave one. |
| `domain` | `str` | `''` | Normalized website domain. |
| `archetype` | `str` | required | healthcare_incumbent, big_tech_ai_lab or health_tech, from the report that listed it; unclassified if only investors list it. |
| `sources` | `list[str]` | `list()` | Sources that list it, e.g. research_incumbents, vc_gv. |
| `source_files` | `list[str]` | `list()` | Reports and page snapshots it came from. |
| `extraction_confidence` | `float` | required | LLM confidence, 0-1: lowest across sources. |
| `first_seen` | `date \| None` | `None` | Run date of the first run that found it. |
| `last_seen` | `date \| None` | `None` | Run date of the last run that found it. |
| `status` | `Literal['new', 'active', 'missing']` | `'new'` | new on the day first seen, then active; missing once every source that listed it ran without finding it. Never deleted. |

**`extracted_incumbents`** (`ExtractedIncumbent`): A row of ``extracted_incumbents``: one row of the incumbents report. Key: ``key``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str` | required | The company's key; see `companies`. |
| `domain` | `str` | required | Normalized website domain; empty if none. |
| `source_file` | `str` | required | Report or page snapshot the row came from. |
| `extraction_confidence` | `float` | required | LLM confidence in the row, 0-1. |
| `extraction_notes` | `str` | `''` | The LLM's notes on the row. |
| `name` | `str` | required | Current official name of the organization. |
| `website` | `str` | required | Main website URL, e.g. https://www.example.org. |
| `sector` | `Literal['health_system', 'payer', 'pharma', 'biotech', 'medtech_diagnostics']` | required | The report's sector value. |
| `also_academic` | `Literal['yes', 'no']` | required | Whether it is also an academic medical center. |
| `ownership` | `str` | `''` | public, private, nonprofit, or subsidiary (of whom), as in the report. |
| `ticker` | `str` | `''` | Stock ticker if public; empty otherwise. |
| `boston_presence` | `str` | `''` | hq or major_site, plus the town(s), as in the report. |
| `employees_boston` | `str` | `''` | Approximate Boston-area headcount as written, or 'unknown'. |
| `employees_total` | `str` | `''` | Approximate total headcount as written, or 'unknown'. |
| `data_ml_presence` | `Literal['yes', 'no', 'unknown']` | `'unknown'` | Evidence of data science, ML, AI or data engineering teams. |
| `data_ml_evidence` | `str` | `''` | The report's one-line evidence of data/ML teams, with any URL. |
| `careers_url` | `str` | `''` | Careers or jobs page URL. |
| `recent_layoffs` | `str` | `''` | Layoffs, restructuring or site closures as written, or 'none found'. |
| `stability_notes` | `str` | `''` | The report's stability and bandwidth notes. |
| `research_confidence` | `Literal['high', 'medium', 'low']` | required | The report's own 'confidence' column for the row. |
| `research_sources` | `str` | `''` | The report's 'sources' column: semicolon-separated URLs. |
| `last_verified` | `date \| None` | `None` | The report's 'last_verified' date (YYYY-MM-DD). |

**`extracted_big_tech`** (`ExtractedBigTech`): A row of ``extracted_big_tech``: one row of the big tech report. Key: ``key``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str` | required | The company's key; see `companies`. |
| `domain` | `str` | required | Normalized website domain; empty if none. |
| `source_file` | `str` | required | Report or page snapshot the row came from. |
| `extraction_confidence` | `float` | required | LLM confidence in the row, 0-1. |
| `extraction_notes` | `str` | `''` | The LLM's notes on the row. |
| `name` | `str` | required | The unit's name, e.g. 'Google Health'. |
| `parent_company` | `str` | required | The parent company's name, e.g. 'Alphabet'. |
| `website` | `str` | `''` | The unit's page, or the parent's main site. |
| `sector` | `Literal['big_tech', 'ai_lab', 'other_tech']` | required | The report's sector value. |
| `unit_type` | `Literal['research', 'product', 'cloud_platform', 'care_delivery', 'subsidiary']` | required | The report's unit_type value. |
| `focus` | `str` | `''` | One line on what the unit works on. |
| `ownership` | `str` | `''` | public, private, or subsidiary (of whom), as in the report. |
| `ticker` | `str` | `''` | Parent company's stock ticker if public; else empty. |
| `boston_presence` | `str` | `''` | office_with_team, office_only or none, plus the location, as written. |
| `remote_friendly` | `Literal['yes', 'no', 'unknown']` | `'unknown'` | The report's remote_friendly. |
| `data_ml_presence` | `Literal['yes', 'no', 'unknown']` | `'unknown'` | Evidence of data science, ML or AI work in the unit. |
| `data_ml_evidence` | `str` | `''` | The report's one-line evidence of data/ML work, with any URL. |
| `careers_url` | `str` | `''` | Careers page URL, filtered to the unit if given. |
| `recent_layoffs` | `str` | `''` | Layoffs or reorganizations affecting the unit, or 'none found'. |
| `bandwidth_notes` | `str` | `''` | The report's bandwidth_notes column. |
| `stability_notes` | `str` | `''` | The report's notes on the unit's trajectory. |
| `research_confidence` | `Literal['high', 'medium', 'low']` | required | The report's own 'confidence' column for the row. |
| `research_sources` | `str` | `''` | The report's 'sources' column: semicolon-separated URLs. |
| `last_verified` | `date \| None` | `None` | The report's 'last_verified' date (YYYY-MM-DD). |

**`extracted_landscape`** (`ExtractedLandscape`): A row of ``extracted_landscape``: one row of the landscape report. Key: ``key``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str` | required | The company's key; see `companies`. |
| `domain` | `str` | required | Normalized website domain; empty if none. |
| `source_file` | `str` | required | Report or page snapshot the row came from. |
| `extraction_confidence` | `float` | required | LLM confidence in the row, 0-1. |
| `extraction_notes` | `str` | `''` | The LLM's notes on the row. |
| `name` | `str` | required | Current official name of the company. |
| `website` | `str` | required | Main website URL. |
| `category` | `str` | `''` | The report's short category, e.g. clinical_ai. |
| `focus` | `str` | `''` | One line on what the company does. |
| `stage` | `str` | `''` | The report's stage value, e.g. series_c or public. |
| `ticker` | `str` | `''` | Stock ticker if public; empty otherwise. |
| `total_funding_usd` | `str` | `''` | Approximate total funding as written. |
| `last_funding` | `str` | `''` | Most recent round, amount and date as written. |
| `key_investors` | `str` | `''` | Lead or notable investors, semicolon-separated. |
| `hq_location` | `str` | `''` | City and state of headquarters. |
| `boston_presence` | `str` | `''` | hq, office_with_team, office_only or none, plus the town, as written. |
| `remote_friendly` | `Literal['yes', 'no', 'unknown']` | `'unknown'` | The report's remote_friendly. |
| `employees_total` | `str` | `''` | Approximate headcount as written. |
| `found_on` | `str` | `''` | Lists the company appeared on, semicolon-separated. |
| `found_on_count` | `int \| None` | `None` | Number of distinct lists in found_on. |
| `data_ml_presence` | `Literal['yes', 'no', 'unknown']` | `'unknown'` | Evidence of data science, ML, AI or data engineering teams. |
| `data_ml_evidence` | `str` | `''` | The report's one-line evidence of data/ML teams, with any URL. |
| `careers_url` | `str` | `''` | Careers or jobs page URL. |
| `recent_layoffs` | `str` | `''` | Layoffs or restructuring, or 'none found'. |
| `stability_notes` | `str` | `''` | The report's trajectory and stability notes. |
| `research_confidence` | `Literal['high', 'medium', 'low']` | required | The report's own 'confidence' column for the row. |
| `research_sources` | `str` | `''` | The report's 'sources' column: semicolon-separated URLs. |
| `last_verified` | `date \| None` | `None` | The report's 'last_verified' date (YYYY-MM-DD). |

**`extracted_vc`** (`ExtractedVC`): A row of ``extracted_vc``: one company on one investor's pages. Key: ``(firm, key)``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str` | required | The company's key; see `companies`. |
| `domain` | `str` | required | Normalized website domain; empty if none. |
| `source_file` | `str` | required | Report or page snapshot the row came from. |
| `extraction_confidence` | `float` | required | LLM confidence in the row, 0-1. |
| `extraction_notes` | `str` | `''` | The LLM's notes on the row. |
| `name` | `str` | required | Company name as shown on the page. |
| `website` | `str` | `''` | The company's own website URL, if the page links to it. Empty if the only link goes to the investor's own site or to social media. |
| `description` | `str` | `''` | The page's one-line description, as written. |
| `sector` | `str` | `''` | Sector, category or tags shown for it, as written. |
| `status` | `str` | `''` | Status if shown, e.g. 'Exited', 'Acquired by X', 'IPO'; else empty. |
| `is_health` | `bool` | required | True if the company works in healthcare: care delivery, health tech or digital health, health insurance, medtech, diagnostics, biotech or pharma. |
| `firm` | `str` | required | The investor, as named in vc_firms.yaml. |

**`review_queue`** (`ReviewItem`): A row that was not loaded, with the reason. Key: ``(source_file, item)``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `source_file` | `str` | required | Report or page snapshot the row came from. |
| `item` | `int` | required | 1-based position among this file's review items. |
| `kind` | `str` | required | validation_error, low_confidence or duplicate. |
| `reason` | `str` | required | Why the row was not loaded. |
| `raw` | `dict[str, Any] \| str` | required | The row as the LLM returned it. |
| `extraction_confidence` | `float \| None` | `None` | LLM confidence, 0-1. |

<!-- interface:end -->

## Run

```bash
uv run python -m healthtech_market_landscape_boston.discovery   # from the workspace root
```

Needs Claude credentials (`ANTHROPIC_API_KEY` or an `ant auth login` sign-in) and the local
browser (`uv run crawl4ai-setup`, once). A rerun on the same day reuses the day's page snapshots
and cached extractions, so it makes no fetches or API calls.

## Known limits

- Companies are merged by website domain, then by normalized name, so one company listed under two
  domains stays two rows.
- A report or firm that fails is logged in `errors` and adds nothing that run; its companies keep
  their status rather than turning `missing`.
- Weak investor pages (see notes in `vc_firms.yaml`): Techstars loads only its first 24 companies,
  500 Global and a16z show logos only, and Cigna is blocked unless `use_unlocker` is on.
- Companies found only on investor pages are `unclassified`.
