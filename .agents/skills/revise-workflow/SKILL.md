---
name: revise-workflow
description: Revise an existing workflow-lab workflow, either to change its scope (add sources, steps or outputs) or to improve its eval results (accuracy, cost, speed). Use when the user asks to extend, change, optimize or improve a workflow.
---

# Revise workflow

> **Skeleton:** scope only, no steps yet.

**Goal:** change an existing workflow without breaking [the standard](../../../standards/docs/workflow.md) or the data it has already collected.

Start by settling which path applies. If a request needs both, do them one at a time.

**Path 1: change the scope.** Add or change sources, steps or output tables.
- Update the tests first, then the code and README.
- Check that existing tables still work with the new version.

**Path 2: improve the evals.** Better accuracy, cost, speed or throughput.
- The inputs and output tables stay the same.
- Agree the target metric, and what mustn't get worse.
- Run the evals for a baseline, make the change, then rerun the same cases and compare.
- If the problem is inside a component, fix it there with `revise-component`.

**Out of scope**
- Creating a workflow: use `create-workflow`.
- Changing eval cases or scoring to make a result look better.
- Editing `standards/`.

**Done when:** unit and conformance tests pass, and the user has a short summary. Path 2 includes before and after numbers.
