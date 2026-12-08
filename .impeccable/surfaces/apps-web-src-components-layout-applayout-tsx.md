---
version: 1
slug: "apps-web-src-components-layout-applayout-tsx"
primary_target: "apps/web/src/components/layout/AppLayout.tsx"
related_targets: ["apps/web/src/pages/workflows/WorkflowsPage.tsx","apps/web/src/pages/components/ComponentsPage.tsx"]
---

# workflow-lab app shell and tabs

## Scope and mode

The whole web app (`apps/web`): the shell, the Workflows tab and the Components tab. Mode **Operate**: the builder inspects a workflow's results and internals, or a component's API, README, SPEC and evals.

## Audience, job and content

- The builder, at a desk, switching between workflows and components to understand what exists, what it produced and how it's wired.
- Workflow: name, description, project folder, graph id, tables and row counts; dashboard (KPI figures, bar charts, tables, Markdown digests); table browser (table choice, search, paging); Mermaid graph; README.
- Component: name, summary, extra, signatures, README, SPEC; Evals (not built yet).
- States: loading, API error, widget error, no database yet, empty search, not built.

## Direction contract

THESIS: the workbench reads like a listings site for your own repo: a rail of records at the left, one large heading for the chosen record with its count, a strip of cells to choose from, and ruled rows underneath. It refuses the SaaS dashboard shell: boxed KPI tiles, cards in cards, sidebar chrome, tinted panels.

OWN-WORLD: white ground, black ink, one yellow accent (#ffef3b) that only marks what is chosen or flagged (the current tab, the chosen rail row and strip cell, tags); link blue (#1f35ff) underlined; #e6e6e6 row rules and a 2px black rule under each section heading; #f4f4f4 surface for the search box and call-outs; Hanken Grotesk extrabold headings with tight tracking; Geist Mono small caps labels; system sans body; 8px radius on boxes only.

STORY: the builder jumps to a record from the search box or the rail, reads its heading, count and description, scans the figure strip, then picks a table from the strip and reads rows, or follows the graph and README.

FIRST VIEWPORT: header (workflow-lab, search box, Workflows/Components icon links); left 248px rail with the record list, the chosen row on yellow; at the right breadcrumbs, a mono small-caps line, the record's name at 56px with its count at the right, the description, then the Dashboard heading and its figure strip above the fold at 1440x900.

FORM: user-pinned world, adapted for an Operate workbench. seed: none (pinned) "this is the UI that I want" (screenshots of natea/newenglandmusic PR #165) / "I probably want to change the font" (font delegated: Hanken Grotesk headings, Geist Mono labels).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
