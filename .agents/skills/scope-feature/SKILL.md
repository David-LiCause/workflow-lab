---
name: scope-feature
description: Scope a new product idea or feature for workflow-lab, by interviewing the user and writing a PRD, or by turning an approved PRD into a technical design and GitHub issues. Use when the user wants to scope, plan or break down new work.
---

# Scope feature

Turn an idea into GitHub issues that are each ready to build. This skill plans; it doesn't write code.

Pick the mode, then read and follow its file:

| Mode | Use when | File |
| --- | --- | --- |
| **1. PRD** | There's no approved PRD yet | [`references/prd.md`](references/prd.md) |
| **2. Technical design** | The user names a feature issue marked `Status: Approved` | [`references/technical-design.md`](references/technical-design.md) |

## Rules

- **Two checkpoints.** Stop and wait for a clear yes before (1) saving the PRD as an issue, and
  (2) creating task issues. Silence, or an answer to a different question, isn't a yes.
- **Pick the repo.** File issues where the code will change: shared clients, components, standards
  and skills in the public workflow-lab repo; private workflows in their private repo. There, the
  templates and `standards/` linked from the mode files are under `workflow-lab/`.
- **Issues in the public repo are public.** Before each checkpoint there, point out anything that
  looks confidential.
- **Be brief.** Leave out anything that wouldn't change what gets built.
