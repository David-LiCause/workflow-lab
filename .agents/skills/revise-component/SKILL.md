---
name: revise-component
description: Revise an existing workflow-lab component, either to change its scope (add or change a capability) or to improve its eval results (accuracy, cost, speed). Use when the user asks to extend, change, optimize or improve a component.
---

# Revise component

> **Skeleton:** scope only, no steps yet.

**Goal:** change an existing component without breaking [the standard](../../../standards/docs/component.md) or the workflows that use it.

Start by settling which path applies. If a request needs both, do them one at a time.

**Path 1: change the scope.** Add or change a capability.
- The interface may change. Update the tests first, then the code and README.
- Update every workflow that uses the component.

**Path 2: improve the evals.** Better accuracy, cost, speed or throughput.
- The interface stays the same.
- Agree the target metric, and what mustn't get worse.
- Run the evals for a baseline, make the change, then rerun the same cases and compare.

**Out of scope**
- Creating a component: use `create-component`.
- Changing eval cases or scoring to make a result look better.
- Editing `standards/`.

**Done when:** unit and conformance tests pass, and the user has a short summary. Path 2 includes before and after numbers.
