---
name: workflow-lab
description: "A workbench over your own repo, laid out like a listings site: a rail of records, one big heading, a strip of cells, ruled rows."
colors:
  ground: "#ffffff"
  surface: "#f4f4f4"
  ink: "#000000"
  quiet: "#555555"
  rule: "#e6e6e6"
  link: "#1f35ff"
  accent: "#ffef3b"
  on-accent: "#000000"
  danger: "#b00020"
  warn: "#8a5a00"
  chart-grey: "#737373"
typography:
  display:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "56px"
    fontWeight: 800
    lineHeight: "56px"
    letterSpacing: "-0.04em"
  section:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "28px"
    fontWeight: 800
    lineHeight: "32px"
    letterSpacing: "-0.02em"
  figure:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "26px"
    fontWeight: 800
    lineHeight: "32px"
    fontFeature: "tnum"
  logo:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "24px"
    fontWeight: 800
    lineHeight: "30px"
    letterSpacing: "-0.03em"
  name:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 800
    lineHeight: "26px"
    letterSpacing: "-0.015em"
  lede:
    fontFamily: "system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: "28px"
  body:
    fontFamily: "system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: "22px"
  fact:
    fontFamily: "Geist Mono, ui-monospace, monospace"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: "20px"
  label:
    fontFamily: "Geist Mono, ui-monospace, monospace"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: "16px"
    letterSpacing: "0.08em"
rounded:
  tag: "2px"
  code: "3px"
  row: "6px"
  box: "8px"
  pill: "9999px"
spacing:
  cell-y: "12px"
  cell-x: "14px"
  rail-stack: "36px"
  section-top: "56px"
  gutter: "56px"
  rail-gap: "64px"
  rail: "248px"
components:
  rail-item:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.row}"
    padding: "8px"
  rail-item-hover:
    backgroundColor: "{colors.surface}"
  rail-item-current:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
  strip-cell:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    typography: "{typography.figure}"
    padding: "12px 14px"
    width: "128px"
  strip-cell-hover:
    backgroundColor: "{colors.surface}"
  strip-cell-chosen:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
  tag:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    typography: "{typography.label}"
    rounded: "{rounded.tag}"
    padding: "1px 6px"
  nav-tab-current:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.tag}"
    padding: "0 4px"
  search-input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.box}"
    height: "44px"
    padding: "0 16px 0 42px"
  callout:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.quiet}"
    rounded: "{rounded.box}"
    padding: "16px"
  text-button:
    textColor: "{colors.link}"
  text-button-disabled:
    textColor: "{colors.quiet}"
---

# Design System: workflow-lab

## Overview

**Creative North Star: "The Listings Board"**

The workbench reads like a classified-listings site whose listings happen to be your own workflows and components. A rail of records runs down the left; the chosen record gets one very large heading with its count at the right, a mono line of facts beneath it, a sentence of description, and then sections, each opened by an extrabold heading over a 2px black rule. Below the rule, things are either a strip of cells (figures, or choices) or ruled rows. Nothing is boxed for the sake of being boxed.

The page is white and the type is black. One saturated yellow does a single job: it marks what is chosen or flagged (the current tab, the chosen rail row, the chosen strip cell, a tag, the active search match, the graph's start and end, selected text). Link blue is reserved for links and focus. Grey is a soft surface for the few things that are genuinely a box (the search field, call-outs, the graph's backdrop, code) and a quiet colour for secondary text. The app is light only.

The world was pinned by the user from a music-listings redesign and adapted for an operating workbench: headings moved to Hanken Grotesk (the pinned source's grotesk read too much like a band site; Geist was tried and rejected as overused), the mono small-caps labels were kept, the strip of cells now carries KPI figures, the table chooser and the Info/Evals switch, the rail lists records rather than filters, and the kicker the source put above headings was dropped in favour of a fact line below. It refuses the SaaS dashboard shell: boxed KPI tiles, cards inside cards, sidebar chrome, tinted panels.

**Key Characteristics:**
- White ground, black ink, one yellow for "chosen", one blue for "link".
- Hanken Grotesk extrabold with tight negative tracking for every heading and figure; system sans for reading; Geist Mono for labels, facts, code and component names.
- Structure from rules, not boxes: 2px black under section headings, 1px #e6e6e6 between rows.
- One reusable strip-of-cells pattern for figures and for choices.
- Flat; the only shadow belongs to the search menu, which floats.

## Colors

A black-and-white page with one loud yellow and one electric blue, each with a single meaning.

### Primary
- **Marker Yellow** (accent): the only fill that says "this one". The chosen rail row, the chosen strip cell, the current header tab label, tags, the active search match, the graph's start and end nodes, and `::selection`. Type on it is always On-Accent black.

### Secondary
- **Signal Blue** (link): links (always underlined, 3px offset), text buttons, and the 2px focus outline. Never a fill, never decoration.

### Neutral
- **Paper White** (ground): the page and the floating search menu.
- **Bench Grey** (surface): the search fields, call-outs and notices, the graph's backdrop, inline and block code, and row/cell hover.
- **Ink Black** (ink): headings, names, body text, icons, the 2px section rule and table-header rule.
- **Pencil Grey** (quiet): secondary lines, labels, placeholders, asides, breadcrumb separators.
- **Hairline** (rule): row rules, strip cell dividers, the header's and footer's edges, the search menu border.
- **Tremor's gray ramp** is reset to pure neutral (zero chroma) in `index.css`, so copied Tremor tables and charts match these roles.
- **Chart Grey** (chart-grey, Tremor's gray-500): the third chart series only; it clears 3:1 against white where gray-400 did not.

### Status
- **Alarm Red** (danger): error text and a failing eval.
- **Ochre** (warn): a dashboard widget whose table or file couldn't load.

### Named Rules
**The One Meaning Rule.** Yellow means chosen or flagged and nothing else; blue means link or focus and nothing else. Never use yellow as a highlight colour for emphasis, a background for a section, or a chart series.

**The Roles Not Shades Rule.** Pages use the named roles (`ground`, `surface`, `ink`, `quiet`, `rule`, `link`, `accent`), never raw hex or Tailwind palette steps. A restyle is an edit to the `@theme` block. The one sanctioned exception is the Mermaid theme, which needs literal values and mirrors the roles.

**The Ink-First Chart Rule.** Chart series go ink, then link blue, then Chart Grey (gray-500). No rainbow categorical palette, and no series lighter than gray-500.

## Typography

**Display Font:** Hanken Grotesk (with system-ui)
**Body Font:** the system sans (system-ui, -apple-system, Segoe UI)
**Label/Mono Font:** Geist Mono (with ui-monospace)

Both families are self-hosted woff2 files in `public/fonts`; no page calls a font host.

**Character:** A heavy, tightly tracked grotesk does all the shouting, the native system face does the reading, and a small mono in spaced capitals labels and annotates. The contrast between 800-weight headings and plain 15px body is the hierarchy; there is no mid-weight display tier.

### Hierarchy
- **Display** (800, 56px/56px, -0.04em; 36px/40px below `sm`): the record's name, once per page. A component's name sets in the mono face here.
- **Section** (800, 28px/32px, -0.02em): section headings (Dashboard, Tables, Graph, README, Signatures, SPEC), always over the 2px rule.
- **Figure** (800, 26px/32px, tabular): the value inside a strip cell.
- **Logo** (800, 24px/30px, -0.03em): the `workflow-lab` wordmark in the header.
- **Name** (800, 20px/26px, -0.015em): widget titles on the dashboard, notice titles, Markdown h2.
- **Lede** (400, 18px/28px, max 52ch): the record's one-sentence description under the fact line.
- **Body** (400, 15px/22px, max 60ch for prose): table cells, Markdown, signatures' docs, quiet and error lines.
- **Fact** (Geist Mono 400, 13px/20px, quiet): the line of facts under the heading, signatures, code blocks, Markdown widget sources.
- **Label** (Geist Mono 400, 12px/16px, 0.08em, uppercase, quiet): rail list labels, strip cell labels, table column headers, search menu kinds.

### Named Rules
**The Facts Below Rule.** Nothing sits above a heading. Context about a record (its folder, its graph id, its extra) goes in the mono fact line directly below it.

**The Mono Means Code Rule.** Component names, package paths, signatures and code set in Geist Mono; workflow names and prose do not.

## Layout

A full-width page with 56px side gutters on large screens (32px from `sm`, 16px on mobile). Below the header, a 248px rail sits left of the content with a 64px gap; below `lg` the rail's list stacks above the content and its call-out moves below the content, so the record's heading stays near the top. The header's wordmark column matches the rail's width so the search field starts over the content column.

Inside the content: breadcrumbs, then the display heading with its count right-aligned on the baseline, then the fact line (12px below), the lede (16px below), and sections at 56px intervals. The first viewport at 1440x900 shows the heading, the description and the first section's strip.

Strips are a two-column grid of cells below `sm` (hairlines between and under cells) and a single row from `sm` up, where cells grow equally from a 128px minimum and the row scrolls sideways if they don't fit. Data tables scroll sideways (pinning a lead column when the table has one, and fading the right edge while columns are hidden), truncate long cells with the full text on hover, and use tabular figures. The record's description holds a 52ch measure; other prose holds 60ch.

## Elevation & Depth

The system is flat. Depth comes from rules and the grey surface, not from shadows. The one exception is the search results menu, which floats over the page and carries a soft ambient shadow and a hairline border.

### Shadow Vocabulary
- **Menu float** (`box-shadow: 0 12px 32px rgb(0 0 0 / 0.12)`): only on the search results menu.

### Named Rules
**The Rules Not Boxes Rule.** Group with a rule, not a container. A section is a heading over a 2px ink rule; a list is rows divided by 1px hairlines; a strip is cells divided by hairlines between a top rule and a bottom hairline. Grey boxes are only for inputs, call-outs, notices, code and the graph.

## Shapes

Mostly square. 8px corners on the few real boxes (search fields, the search menu, call-outs, notices, the graph backdrop, code blocks); 6px on the rail's row highlight; 3px on inline code; 2px on tags and the current tab's yellow label. Strip cells and table rows are square-cornered and edge-to-edge. Icons are Remix line icons as SVG.

## Components

### Header
- **Style:** a hairline under it; the wordmark at left in the logo style; the search field fills the middle; the two tabs (Workflows, Components) sit at the right as a line icon over a small label.
- **States:** the current tab's label sits on a 2px-cornered yellow chip; others turn link blue on hover. Below `sm` the labels hide, the current tab's icon sits on a 4px-cornered yellow chip instead, and the search field drops to its own row.

### Search field and menu
- **Style:** 44px tall, Bench Grey fill, 8px corners, an ink search icon inset left, Pencil Grey placeholder. The table browser uses a 40px version at 15px.
- **Focus:** a 2px ink outline (the global focus ring elsewhere is 2px Signal Blue, 2px offset).
- **Menu:** white, hairline border, 8px corners, the menu float shadow; each match shows its kind in a mono label column and its name over a quiet detail line; the active match is on yellow. An empty match states what wasn't found.

### Rail list
- **Style:** a mono label, then records as rows divided by hairlines; 15px names, an optional mono count at the right.
- **States:** hover is Bench Grey; the current record is on yellow, semibold, with a 6px highlight that bleeds 8px past the column.
- **Foot:** an optional call-out below the list on wide screens (grey, 8px corners, a bold Hanken title and quiet text); below `lg` it follows the content instead.

### Page heading
The display-size name with its count at the right (the count's number in semibold), the mono fact line below it, then the lede. Breadcrumbs above it use link-blue underlined crumbs and a quiet slash.

### Strip of cells (signature)
- **Style:** equal cells (two columns below `sm`, one row from `sm` up); each holds a mono label, a figure, and a 12px detail line. A 2px ink rule above (omitted when it sits directly under a section's own rule) and a hairline below; hairlines between cells.
- **Uses:** a dashboard's KPI figures (static), a workflow's table chooser (buttons, `aria-pressed`), a component's Info/Evals switch (links, so the view is in the URL).
- **States:** interactive cells hover to Bench Grey; the chosen cell is on yellow with its label and detail in black.

### Section
An extrabold section-size heading with an optional quiet aside at the right on the same baseline, 16px of space, then the 2px ink rule and the content.

### Data table
- **Header:** mono label-style column names in Pencil Grey over an ink rule.
- **Rows:** 15px, tabular figures, 10px vertical padding, hairline below each, Bench Grey on hover; long cells truncate with a tooltip.
- **Lead column:** in the table browser, the column that names a row is the first match of `title`, then `name`, then any `*_id`, then `id`. When one is found it moves to the front, sticks to the left on a white ground and sets semibold, so the row's identity stays in view while the table scrolls sideways. With no match, no column is pinned or bold. Dashboard table widgets have no lead column.
- **Right-edge fade:** while columns are hidden to the right, a 48px gradient from transparent ground to ground covers the table's right edge; it disappears once the table is scrolled to the end.
- **Paging:** "Previous page" / "Next page" as text buttons at the right; a semibold range over the total sits beside the search field.

### Tags
Mono 12px on yellow with 2px corners, used for a component's extra and a passing eval.

### Text buttons
Actions that read as links: Signal Blue, underlined, underline drops on hover; disabled turns Pencil Grey with no underline. Used for "Show the whole README", paging. There is no filled button in the system.

### Notices and text states
- **Notice:** a grey 8px box with a name-size title and a quiet 15px line; used for unbuilt views.
- **Quiet / error / warn lines:** a single 15px line in Pencil Grey, Alarm Red (`role="alert"`) or Ochre, with 12px vertical padding.

### Markdown
READMEs, SPECs and digests render in body size with Hanken headings (24px h1, name-size h2, 17px bold h3), a 60ch measure, grey code blocks, mono uppercase table headers over an ink rule, and hairline-ruled blockquotes. Long documents show a first part cut between blocks with a text button to expand. Relative repo links render as semibold text, since the app doesn't serve those files.

### Charts and graph
Tremor bar charts in ink, then link blue, then Chart Grey; legends only for more than one series. A Markdown widget's source path sits as a right-aligned mono aside (13px, quiet) on the widget's heading row. The Mermaid graph draws white nodes with 1.5px black borders and grey edges on the Bench Grey backdrop, with the start and end nodes on yellow.

## Do's and Don'ts

### Do:
- **Do** mark exactly one chosen thing per group with the yellow accent and black type on it.
- **Do** open every section with a section-size Hanken heading over a 2px ink rule.
- **Do** reuse the strip of cells for any row of figures or any small set of mutually exclusive views.
- **Do** put record context in the mono fact line below the heading.
- **Do** use the named colour roles from `@theme` and the named type sizes (`text-display`, `text-section`, `text-name`, `text-logo`, `text-detail`, `text-label`); they are registered as font sizes with tailwind-merge in `lib/utils.ts`, so add any new size there too or a later colour class will drop it.
- **Do** underline links in Signal Blue and keep the 2px blue focus ring.
- **Do** keep the record's description to 52ch, other prose to 60ch, and tables to tabular figures.

### Don't:
- **Don't** put a kicker, eyebrow or small label above a heading.
- **Don't** box KPI figures as tiles or cards; they go in a strip.
- **Don't** nest cards in cards or tint panels to group content; use rules.
- **Don't** use yellow for emphasis or as a chart colour, or blue for anything that isn't a link or focus.
- **Don't** add a dark theme or `dark:` styles; the app is light only.
- **Don't** use raw hex or Tailwind palette steps (`blue-500`, `gray-600`) in pages.
- **Don't** add shadows to static surfaces; only floating menus get the menu float.
- **Don't** add filled buttons; actions are text buttons or strip cells.
