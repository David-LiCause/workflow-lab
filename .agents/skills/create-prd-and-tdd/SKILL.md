---
name: create-prd-and-tdd
description: Create a PRD and a technical design doc (TDD) for a workflow-lab feature, saved as GitHub issues. Interviews the user to write the PRD, then turns an approved PRD into a TDD and task issues. Use when the user wants to scope, plan or break down new work.
---

# Create PRD and TDD

Turn an idea into GitHub issues that are each ready to build. This skill plans; it doesn't write code.

Pick the mode, then read and follow its file:

| Mode | Use when | File |
| --- | --- | --- |
| **1. PRD** | There's no approved PRD yet | [`references/prd.md`](references/prd.md) |
| **2. Technical design doc (TDD)** | The user names a feature issue marked `Status: Approved` | [`references/technical-design.md`](references/technical-design.md) |

## Rules

- **Two checkpoints.** Stop and wait for a clear yes before (1) saving the PRD as an issue, and
  (2) creating task issues. Silence, or an answer to a different question, isn't a yes.
- **Pick the repo.** File issues where the code will change: shared clients, components, standards
  and skills in the public workflow-lab repo; private workflows in their private repo. There, the
  templates and `standards/` linked from the mode files are under `workflow-lab/`. In the `gh api`
  commands, `<owner>/<repo>` is that repo, not the one you're working in.
- **Features that span both repos.** A task for shared code goes in the public repo, with nothing
  private in it. The private feature issue mentions it by URL; don't link it as a sub-issue or
  `blocked_by`, so no public issue points to a private one.
- **Issues in the public repo are public.** Before each checkpoint there, point out anything that
  looks confidential.
- **Be brief.** Leave out anything that wouldn't change what gets built.
