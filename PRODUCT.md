# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **The builder (today, the only user):** the repo's author, opening the app to understand the whole workspace at once: what the out-of-the-box components do and how well they work, what each workflow produced, and how a workflow is built, so they can debug it and later build new ones.
- **Public visitors (later):** the project is public. People reading the repo may run the app to see what the components and workflows are and what they produce. Not yet a designed-for audience.

## Product Purpose

workflow-lab is a workspace for building agentic workflows: reusable components (`packages/workflow-lab`) and LangGraph workflows built from them (`workflows/`). The web app (`apps/web`, with the read-only API in `apps/api`) is its single workbench: one place to inspect components, check workflow output, understand and debug workflows, and eventually assemble new ones. Success is the builder answering "what does this do, did it work, and why" without leaving the app or reading code.

## Positioning

A workbench over the builder's own repo, not a hosted orchestration platform: it reads the workflows' real databases, graphs, READMEs and component specs straight from the workspace, so what it shows is what the code actually is and produced.

## Operating Context

- Run locally with `make app` (API on :8000, web on :5173). Workflows run from the CLI or LangGraph Studio (`make studio`); their data lands in `data/` (SQLite and files).
- Workflows today: `health-ai-research-digest` (arXiv papers → structured digest), `healthtech-news-events` (news scraped into a database), `healthtech-market-landscape-boston` (organizations extracted from reports into one deduplicated table).
- Development is agent-driven and split into streams that own tabs (see `apps/README.md`, "File ownership").

## Capabilities and Constraints

- **Workflows tab:** per workflow, a dashboard (KPI cards and charts from a per-workflow config), a read-only table browser (paged, searchable), its graph (Mermaid) and its README.
- **Components tab:** each component's Info (public signatures, README, SPEC) and Evals (not built yet: shows "Not built yet").
- **Read-only.** The app never writes to workflow data.
- **Planned, not built:** component evals (golden cases and scores per run), a record of workflow runs (from the local LangGraph server), a software-factory view of contributions, and a drag-and-drop builder (React Flow canvas generating a LangGraph graph). Views for unbuilt backends use `NotBuilt`.
- **Stack:** React 18 + Vite + TypeScript, Tailwind v4, Tremor components copied into `src/components/tremor/`, Recharts, Mermaid, react-markdown, Remix icons. API: FastAPI with typed response contracts mirrored in `web/src/api/`.

## Brand Commitments

- Name: **workflow-lab**.
- Visual direction (user-chosen and confirmed from screenshots, 2026-12-08): model the app on the StageHopper redesign in natea/newenglandmusic PR #165 (branch `change/redesign-screens-with-tailwind`, its `styles/tokens.css`): white ground, black ink, one yellow accent, blue underlined links, small mono caps labels, a header with search and icon links, a left rail beside each list, a large page heading with a count, a strip of choices, ruled rows. Not its older grey-paper look. Adapt, don't copy: workflow-lab's own name and copy, nothing of that site's branding.
- Fonts (user delegated the choice, 2026-12-08): Hanken Grotesk for headings and names instead of StageHopper's Inter Tight, which read as a band site (Geist was tried first; the design checker flags it as overused); Geist Mono for labels; the system sans for body text.

## Evidence on Hand

- Real data: the workflows' SQLite databases and storage under `data/` (local, git-ignored); READMEs and SPECs in each package.
- No eval results, run history or users exist yet; never fabricate scores, runs or usage.

## Product Principles

1. **Show the real thing.** Every number, row and graph comes from the workspace; nothing is mocked or decorative.
2. **Understanding before building.** Explain what a component or workflow does and how it's wired before offering to change it.
3. **One workbench.** Components, results, internals and (later) runs and building live in one app with one way of reading them.
4. **Honest gaps.** Unbuilt features say so plainly instead of pretending.
