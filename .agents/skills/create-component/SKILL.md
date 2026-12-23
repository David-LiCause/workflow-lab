---
name: create-component
description: Create a new reusable component in workflow-lab from the component template, test-first. Use when the user asks to create, seed or scaffold a component.
---

# Create component

> **Skeleton:** scope only, no steps yet.

**Goal:** turn an idea into a finished component that follows [the standard](../../../standards/docs/component.md) and is quick to review.

**In scope**
- Agree the purpose, inputs, outputs and limits with the user before building.
- Start from the [component template](../../../standards/templates/component/README.md).
- Write the tests first, then the code, then the README. Add evals if an AI model produces the output.

**Out of scope**
- Changing an existing component: use `revise-component`.
- Creating a client: copy the client template by hand for now.
- Editing `standards/`.

**Done when:** unit and conformance tests pass, and the user has a short summary of what was built.

**Replaces:** `new-component`, which predates the standards. Remove it once this skill is built.
