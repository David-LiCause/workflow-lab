---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# health-ai-research-digest

## Description

A weekly digest of new health AI research. The **digest** workflow fetches the week's arXiv
papers in AI/ML categories whose abstracts mention health terms, has Claude turn each abstract into
structured findings in `papers`, and writes `digests/digest_<run_date>.md`, grouped by clinical
area.

## Interface

<!-- interface:start (generated: standards/conformance-tests/workflow_interface.py) -->

### Inputs

`Context` (`context.py`): settings for a run. Fields left out use their defaults.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_root` | `str` | computed | Local path or bucket URL for feed snapshots, digests and the extraction cache. Default: $HEALTH_AI_RESEARCH_DIGEST_STORAGE_ROOT, else data/storage/health-ai-research-digest. |
| `database_url` | `str` | computed | SQLAlchemy URL for the papers and review_queue tables. Default: $HEALTH_AI_RESEARCH_DIGEST_DATABASE_URL, else sqlite:///data/db/health-ai-research-digest/papers.db. |
| `model` | `str` | `'claude-sonnet-5-5'` | Claude model used for extraction |
| `run_date` | `date` | computed | Last day of the window. Default: today. |
| `lookback_days` | `int` | `7` | Days of submissions to include |
| `max_papers` | `int` | `50` | Most papers to fetch per run |

### `digest` graph

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	fetch_papers(fetch_papers)
	extract(extract)
	export(export)
	__end__([<p>__end__</p>]):::last
	__start__ --> fetch_papers;
	extract --> export;
	fetch_papers -.-> __end__;
	fetch_papers -.-> extract;
	export --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

### `digest` outputs

**`papers`** (`PaperRow`): A row of the ``papers`` table. Key: ``arxiv_id``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `is_health_ai` | `bool` | required | True only if the paper applies AI or ML to health, medicine or healthcare. |
| `one_line_summary` | `str` | required | One plain-English sentence on what the paper does and finds. |
| `task` | `str` | required | The task the method performs, e.g. diagnosis, segmentation, triage, clinical documentation, risk prediction. 'not stated' if unclear. |
| `clinical_area` | `str` | required | Clinical specialty or area, lowercase, e.g. radiology, oncology, cardiology, mental health, public health; 'general' if broad; 'none' if not health. |
| `data_modality` | `Literal['imaging', 'clinical_text', 'ehr_structured', 'genomics', 'signals', 'multimodal', 'other']` | required | Main kind of data the method uses. |
| `datasets` | `str` | required | Named datasets used, comma-separated, or 'not stated'. |
| `model_approach` | `str` | required | The kind of model, e.g. LLM, vision transformer, CNN, gradient boosting. |
| `headline_result` | `str` | required | The main quantitative result as stated, or 'not stated'. |
| `arxiv_id` | `str` | required | arXiv ID without version, e.g. "2611.01234". |
| `title` | `str` | required | Paper title. |
| `authors` | `list[str]` | `list()` | Author names, in order. |
| `published` | `date` | required | Date of the first version. |
| `categories` | `list[str]` | `list()` | arXiv categories. |
| `abstract` | `str` | required | The abstract, as submitted. |
| `url` | `str` | required | The paper's arXiv page. |
| `extraction_confidence` | `float` | required | LLM confidence in the findings, 0-1. |
| `extraction_notes` | `str` | `''` | The LLM's notes on the extraction. |
| `first_seen` | `date \| None` | `None` | Run date of the first run that found it. |

**`review_queue`** (`ReviewItem`): A paper whose findings were not accepted, with the reason. Key: ``arxiv_id``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `arxiv_id` | `str` | required | The paper's arXiv ID. |
| `kind` | `str` | required | validation_error, low_confidence or no_findings. |
| `reason` | `str` | required | Why the findings were not accepted. |
| `raw` | `dict[str, Any] \| str` | required | The row as the LLM returned it, or the title. |
| `extraction_confidence` | `float \| None` | `None` | LLM confidence, 0-1. |

<!-- interface:end -->

## Run

```bash
uv run python -m health_ai_research_digest.digest   # from the workspace root
```

Needs Claude credentials (`ANTHROPIC_API_KEY` or an `ant auth login` sign-in). The day's feed is
saved under `feeds/` and extractions are cached per paper, so a rerun only pays for new papers.

## Known limits

- One arXiv request per run, capped at `max_papers`: a busy week can be cut off.
- The query matches health terms in abstracts, so it misses papers that use none of them and
  catches some that only mention one; `is_health_ai` sorts these out.
- Findings come from the abstract only; `not stated` means the abstract doesn't say.
