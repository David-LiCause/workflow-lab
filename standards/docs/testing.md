# Testing standards

Components and workflows are checked in three ways: unit tests, integration tests and evals. Not
every category applies to everything. Use the one that matches what the code does.

| | Unit tests | Integration tests | Evals |
| --- | --- | --- | --- |
| **Applies to** | Nearly every component and workflow | Code that talks to outside systems | Code whose output is produced by an AI model |
| **Question** | Is the logic correct? | Does it work with the real service? | Is the output good? |
| **External calls** | Mocked | Real | Real |
| **Result** | Pass/fail | Pass/fail | Scores, tracked across runs |
| **Location** (in the component folder) | `tests/unit/` | `tests/integration/` | `evals/` |
| **Run** | `uv run pytest` | `uv run pytest -m integration` | On demand (runner to be defined) |

**Rule of thumb:** almost everything gets unit tests. Add integration tests if the code leaves the
process (calls a service, website or database). Add evals if an AI model produces the output.

## Unit tests

Apply to nearly every component and workflow.

- No network, API keys or real LLM calls. Mock the external parts at the boundary.
- Use temp folders for storage and the database. Workflows get them through `runtime.context`.
- Each test checks one exact behavior and runs fast.
- Workflows: test each node on its own, then the graph wiring with fake components.

## Integration tests

Apply only to code that talks to outside systems: for example the web scraper, the database, the
LLM client and live data sources like arXiv. Pure logic, such as storage on local disk, needs none.

- Use the real services.
- Check the contract only: it runs, the schema is valid, the expected fields are present. Judging
  output quality is the job of evals.
- Fail, rather than skip, when a required env var is missing (the `require_env` fixture).
- Mark them `integration` so they stay out of the default run.
- Keep them few and cheap: one or two cases per service.

## Evals

Apply only to code whose output is produced by an AI model: for example `text_to_structured_data`,
LLM-backed workflow nodes and workflows whose results depend on an LLM. Deterministic code, such
as storage or the database, gets no evals.

- An eval is a set of cases (an input and, where possible, an expected output) run through the
  code and scored by evaluators. Results are stored for each run.
- Prefer code evaluators (schema valid, field matches, counts, no duplicates). Use an LLM judge
  only for subjective quality, with one narrow pass/fail question per judge, and check its verdicts
  against your own labels before trusting it.
- A run passes on score thresholds, not exact asserts.
- Build cases from failures you actually see in outputs. Add a case whenever a new failure turns
  up.
- Components: evals call the component directly. Workflows: evals run the whole graph and score
  the final output, with per-node evals added only where failures are hard to trace.
- Stored results feed the Evals view in the web app (`/api/components/{name}/evals`).
