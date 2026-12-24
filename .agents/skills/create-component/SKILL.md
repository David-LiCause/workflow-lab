---
name: create-component
description: Create a new reusable component in workflow-lab from the component template, test-first. Use when the user asks to create, seed or scaffold a component.
---

# Create component

Read [`component.md`](../../../standards/docs/component.md) and
[`testing.md`](../../../standards/docs/testing.md) first. They define what a component must be;
this skill is the order to work in.

Components and clients live only in the public workflow-lab repo. In a repo that includes it as
a submodule, stop and make the change in workflow-lab itself.

When [`build-next-issue`](../build-next-issue/SKILL.md) runs this skill, nobody is there to answer:
follow its "Working unattended" rules wherever this one says to ask, agree or wait.

## 1. Agree the scope

Start from the task issue if there is one, and ask only about what's missing: purpose, inputs,
outputs, edge cases, outside services and limits.

- Check that no existing component already does this. If one nearly does, suggest `revise-component`.
- If it needs to hold a connection between calls, that part is a client. Stop and tell the user.

Summarize the scope in a few lines, with the function's signature, and wait for the user's go-ahead.
After that, work through to the end, stopping only if the scope turns out to be wrong.

## 2. Build

1. Copy the template, following its [README](../../../standards/templates/component/README.md).
2. Define the input and output models. They are the interface, so get them right first.
3. Write unit tests for each agreed behavior and edge case, and check they fail for the right reason.
4. Write the code until they pass. If a test is wrong, fix it to match the agreed scope and say so;
   never loosen one to get a pass.
5. Write integration tests and evals if the README header calls for them. Base eval cases on
   realistic inputs, including hard ones.
6. Fill in the README, and add the component to the table in the root `README.md`.

Add packages with `uv add --package workflow-lab --optional <extra> <package>`. Add a new extra to
`workflow-lab[...]` in the root `pyproject.toml` dev group too, or the tests won't have it.

## 3. Check

```bash
uv run python standards/conformance-tests/component_interface.py   # writes the README Interface section
uv run pytest && make conformance-test
uv run ruff check . && uv run ruff format .
```

If a conformance test fails, fix the component, not `standards/`. Integration tests and evals call
paid services: ask before running them.

## 4. Report

In a few lines: what it does, its signature, test results, and anything not run or left open.
