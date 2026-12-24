---
name: create-workflow
description: Create a new LangGraph workflow in workflow-lab from the workflow template, built from existing components. Use when the user asks to create, seed or scaffold a workflow.
---

# Create workflow

Read [`workflow.md`](../../../standards/docs/workflow.md) and
[`testing.md`](../../../standards/docs/testing.md) first. They define what a workflow must be; this
skill is the order to work in.

In a repo that includes workflow-lab as a submodule, such as `workflow-lab-private`, the files
linked here are under `workflow-lab/`, for example `workflow-lab/standards/docs/workflow.md`.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

## 1. Agree the scope

Start from the task issue if there is one, and ask only about what's missing:

- **Sources:** where the data comes from, and an example of each.
- **Output:** the tables, their fields, and the key that makes a row unique.
- **Limits:** cost per run, how often it runs, and what it should ignore.

Read the READMEs of the existing components and clients, and plan to use them. If one is missing,
stop and tell the user: components are built first, with `create-component`, in the public
workflow-lab repo.

Show the graph as a small diagram with the output tables, and wait for the user's go-ahead. After
that, work through to the end, stopping only if the scope turns out to be wrong.

## 2. Build

1. Set up the project from the template, following its
   [README](../../../standards/templates/workflow/README.md). To add a workflow to an existing
   project, copy only the `{{workflow}}/` folder and its tests and evals.
2. Define the table models and state first. Choose keys carefully: they decide what counts as a
   duplicate, and are hard to change later.
3. Write unit tests for each node, then one full run with fakes. Check they fail for the right reason.
4. Write the nodes until they pass. Keep them thin, and record expected failures in `errors` so one
   bad source doesn't stop the run.
5. Write integration tests and evals if the README header calls for them, using saved real inputs.
6. Fill in the README, and add the project to the table in the root `README.md`.

## 3. Check

```bash
make interface   # writes the README Interface section
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

If a conformance test fails, fix the workflow, not `standards/`, and never loosen a test to get a
pass. Integration tests, evals and real runs call paid services: ask before running them. A small
real run is worth suggesting, because it shows problems that fakes can't.

## 4. Report

In a few lines: what it produces, how to run it, test results, cost per run if known, and anything
not run or left open.
