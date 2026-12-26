---
name: create-prd-and-tdd
description: Create a PRD and a technical design doc (TDD) for a workflow-lab feature, saved as GitHub issues. Interviews the user to write the PRD, then works through an approved PRD in stages (architecture, task outline, then task issues one at a time). Use when the user wants to scope, plan or break down new work.
---

# Create PRD and TDD

Turn an idea into GitHub issues that are each ready to build. This skill plans; it doesn't write code.

Pick the mode, then read and follow its file:

| Mode | Use when | File |
| --- | --- | --- |
| **1. PRD** | There's no approved PRD yet | [`references/prd.md`](references/prd.md) |
| **2. Technical design doc (TDD)** | The user names a feature issue marked `Status: Approved` | [`references/technical-design.md`](references/technical-design.md) |

## Rules

- **Stop at every checkpoint.** Wait for a clear yes to (1) the PRD, before saving it as an issue,
  (2) the architecture, (3) the task outline, and (4) each task issue, before creating it. Silence,
  or an answer to a different question, isn't a yes.
- **One issue at a time.** Define a task issue, get it approved and create it before you start on the
  next. Never draft or create several together.
- **Pick the repo.** File issues where the code will change: shared clients, components, standards
  and skills in the public workflow-lab repo; private workflows in their private repo. There, the
  templates and `standards/` linked from the mode files are under `workflow-lab/`. In the `gh api`
  commands, `<owner>/<repo>` is that repo, not the one you're working in.
- **Public or private is the user's call.** Ask about each new workflow unless they've said; don't
  infer it from the folder you're in. If it's still unclear, treat it as private: a public issue
  can't be fully taken back.
- **Features that span both repos.** A task for shared code goes in the public repo, with nothing
  private in it. The private feature issue mentions it by URL; don't link it as a sub-issue or
  `blocked_by`, so no public issue points to a private one. Each private task that needs the shared
  code says so in its Scope: `**Needs:** <public issue URL>, merged and the submodule updated`.
- **Keep private details out of shared code.** Make a public component generic, and leave the private
  parts, such as sources, prompts and business rules, in the private workflow. If it can't be made
  generic, keep the code in the workflow.
- **Issues in the public repo are public.** Before each checkpoint there, point out anything that
  looks confidential.
- **Be brief.** Leave out anything that wouldn't change what gets built.
