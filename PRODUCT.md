# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Primary: the maintainer.** They check each workflow's, component's and client's tests, evals and costs, and start new runs from a local copy of the app.
- **Secondary: open source developers on GitHub.** They find the repo interesting and want to look around, use it, or start their own factory from it. They need to see quickly what workflow-factory is, what makes it different, and that it works, often from the hosted app and with no knowledge of the repo.

## Product Purpose

Workflow-factory is a software factory for building LangGraph workflows from reusable components and clients. The app shows what the factory has built and how well each part performs.

It succeeds when the maintainer can quickly check what the factory has built, and when another developer leaves understanding how human review is kept narrow and how to start from the repo.

## Positioning

1. **Narrow human review (first priority).** AI builds and maintains the code and tests. People review only product intent, eval metrics, cost metrics and test coverage, and approve changes to the files that define the project structure.
2. **Proven by results (second priority).** The app shows actual test, eval and cost results, which demonstrate that the factory is live and working.

## Operating Context

- The hosted site is at [workflow-factory.davidlicause.com](https://workflow-factory.davidlicause.com). It is read-only and shows the latest results saved from `main`.
- The maintainer runs the app locally with `make app`. Run buttons start GitHub Actions jobs and work only when `ALLOW_TEST_RUNS=1`.
- The development process has three steps: a human defines the scope, AI completes the scoped work and opens a pull request, and a human reviews and merges it.
- A separate personal site is planned. It will link to the app and share its style, but it is outside the scope of this file.

## Capabilities and Constraints

**Built**
- **Main page:** one scrolling page with an overview (description, an animated graphic of the factory, development process with its human and AI scope, and how it works), then sections for workflows, workflow components and workflow clients, which the menu groups under Library. It is the landing page.
- **Workflows and Components:** each item has Docs, Unit tests, Integration tests, Evals and Cost metrics.
- **Clients:** each item has Docs, Unit tests and Integration tests. Clients have no evals or cost metrics.
- **Metrics:** evals and costs show the latest result beside its target.

**Planned, not built**
- Workflow run history, a record of the factory's contributions, and a drag-and-drop workflow builder.

**Constraints**
- Existing workflow, component and client pages, and their tabs, keep their structure.
- Runs other than unit tests can cost money, so the app asks before starting them.
- The stack is React, Vite, TypeScript and Tailwind with Tremor components, plus a FastAPI backend, hosted on Vercel.

**Terms**
- **Workflow:** a LangGraph graph that calls components and clients.
- **Component:** reusable logic for a single workflow node.
- **Client:** a reusable connection to an outside system, such as an LLM or database.

## Brand Commitments

- The app shows its name as Workflow Factory; the repo is `workflow-factory`.
- The agreed visual direction is in `project-docs/frontend-design.md` (git-ignored, so only on the maintainer's machine). Items marked *(proposed)* there are not agreed yet.

## Evidence on Hand

- Saved test, coverage, eval and cost results, served by the app's API.
- Workflow, component and client READMEs, including metric targets and workflow graphs.
- The human and AI scope diagram: `docs/images/human-vs-ai-scope.svg`.
- The factory's process, described in the root `README.md`, and its public record of issues and pull requests on GitHub.

No testimonials, customers, adoption figures or time-saved figures have been supplied. Do not invent them.

## Product Principles

1. **Clear to a skimmer.** The main point and key results make sense without reading the docs.
2. **Explain the review boundary first.** Show what people review and what AI handles before going into technical detail.
3. **Prove it with real results.** Use only actual numbers, and show missed targets and missing results honestly.
4. **Keep the detail within reach.** A reader who wants more can get from a summary to the tests, evals, costs and docs behind it.

## Accessibility & Inclusion

- Body text meets a contrast ratio of at least 4.5:1.
- Every interactive element has a visible keyboard focus state.
- Status and type are never shown by color alone.
- Motion respects the reduced motion setting.
