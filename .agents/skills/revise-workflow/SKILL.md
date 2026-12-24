---
name: revise-workflow
description: Revise an existing workflow-lab workflow, either to change its scope (add sources, steps or outputs) or to improve its eval results (accuracy, cost, speed). Use when the user asks to extend, change, optimize or improve a workflow.
---

# Revise workflow

Read [`workflow.md`](../../../standards/docs/workflow.md), then the project's README, graph, nodes
and tests.

In a repo that includes workflow-lab as a submodule, such as `workflow-lab-private`, the files
linked here are under `workflow-lab/`, for example `workflow-lab/standards/docs/workflow.md`.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

Pick one path. If the request needs both, finish the scope change first.

| Path | Use when | Inputs and tables |
| --- | --- | --- |
| **A. Change the scope** | It needs new sources, steps or outputs | May change |
| **B. Improve the results** | It should do the same thing better, cheaper or faster | Stay the same |

If the change belongs inside a component, make it there with `revise-component`, in the public
workflow-lab repo.

## A. Change the scope

1. Agree what changes, and what must keep working. Show the new graph if its shape changes.
2. **Protect existing data.** Adding, removing or renaming a table field, or changing its key, makes
   the next run fail with `SchemaMismatchError`, because the database client doesn't migrate tables.
   Agree a plan with the user first. Never drop or rebuild a table that holds data without their
   say-so.
3. Update the tests first, and check the new ones fail. Then change the code until they pass.
4. Update the README and add eval cases for the new behavior. If the repo has the web app, check
   whether its dashboards (`apps/api/src/workflow_lab_api/workflows/dashboards.py`) use anything
   you changed.

## B. Improve the results

1. **Agree the target:** the metric to improve, by how much, and what mustn't get worse.
2. **Check the evals can show it.** If there are too few cases, or none cover the problem, add cases
   first and agree them with the user.
3. **Get a baseline.** Evals cost money, so ask before the first run and agree a budget:
   `uv run --with pydantic-evals python workflows/<project>/evals/eval_<workflow>.py`.
   Scores vary between runs, so run it about three times, and save the output outside the repo.
4. **Find the step to blame** before changing anything: look at what each node produced for the
   failing cases.
5. **Change one thing at a time**, rerun the same cases, and keep only what helps.
6. Stop at the target, the budget, or when changes stop helping.

Once the baseline is taken, don't touch the cases or scoring. A gain smaller than the variation
between runs isn't a gain. Don't write code or prompts that only fit the eval cases.

## Check

```bash
make interface   # writes the README Interface section
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

Fix the workflow, not `standards/`, and never loosen a test to get a pass.

## Report

In a few lines: what changed and why, any effect on existing data, test results, and anything not
run. For path B, add a before and after table with every metric, including any that got worse.
