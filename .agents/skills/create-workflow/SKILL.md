---
name: create-workflow
description: Create a new LangGraph workflow in workflow-lab from the workflow template, built from existing components. Use when the user asks to create, seed or scaffold a workflow.
---

# Create workflow

> **Skeleton:** scope only, no steps yet.

**Goal:** turn an idea into a working workflow that follows [the standard](../../../standards/docs/workflow.md) and is quick to review.

**In scope**
- Agree the sources, output tables, graph shape and limits with the user before building.
- Reuse existing components and clients, and flag any that are missing.
- Start from the [workflow template](../../../standards/templates/workflow/README.md).
- Write the tests first, then the code, then the README. Add evals if an AI model produces the output.
- Register the graph so it shows up in Studio and the web app.

**Out of scope**
- Changing an existing workflow: use `revise-workflow`.
- Building a missing component: use `create-component` first.
- Scheduling or deploying the workflow.
- Editing `standards/`.

**Done when:** unit and conformance tests pass, and the user has a short summary of what was built.
