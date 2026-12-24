---
name: revise-component
description: Revise an existing workflow-lab component, either to change its scope (add or change a capability) or to improve its eval results (accuracy, cost, speed). Use when the user asks to extend, change, optimize or improve a component.
---

# Revise component

Read [`component.md`](../../../standards/docs/component.md), then the component's README, code and
tests. Find what uses it: `grep -rn "components.<name>" workflows components apps`.

Components and clients live only in the public workflow-lab repo. In a repo that includes it as
a submodule, stop and make the change in workflow-lab itself.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

Pick one path. If the request needs both, finish the scope change first.

| Path | Use when | Interface |
| --- | --- | --- |
| **A. Change the scope** | It should do something new or different | May change |
| **B. Improve the results** | It should do the same thing better, cheaper or faster | Stays the same |

## A. Change the scope

1. Agree what changes, and what must keep working. Prefer additions that don't break callers, such
   as an optional field with a default. If it would become two operations, suggest a new component.
2. Update the tests first, and check the new ones fail. Then change the code until they pass.
3. Update every caller, the README, and `SPEC.md` if there is one. Add eval cases for new AI behavior.

## B. Improve the results

1. **Agree the target:** the metric to improve, by how much, and what mustn't get worse.
2. **Check the evals can show it.** If there are too few cases, or none cover the problem, add cases
   first and agree them with the user. With no evals, agree another measure, such as success rate
   over a fixed list of pages.
3. **Get a baseline.** Evals cost money, so ask before the first run and agree a budget:
   `uv run --with pydantic-evals python -m components.<name>.evals.eval_<name>`.
   Scores vary between runs, so run it about three times, and save the output outside the repo.
4. **Change one thing at a time**, rerun the same cases, and keep only what helps.
5. Stop at the target, the budget, or when changes stop helping.

Once the baseline is taken, don't touch the cases or scoring. A gain smaller than the variation
between runs isn't a gain. Don't write code or prompts that only fit the eval cases.

## Check

```bash
uv run python standards/conformance-tests/component_interface.py   # writes the README Interface section
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

Fix the component, not `standards/`, and never loosen a test to get a pass.

## Report

In a few lines: what changed and why, callers affected, test results, and anything not run. For
path B, add a before and after table with every metric, including any that got worse.
