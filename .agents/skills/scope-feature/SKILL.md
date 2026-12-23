---
name: scope-feature
description: Scope a new product idea or feature for workflow-lab, by interviewing the user and writing a PRD, or by turning an approved PRD into a technical design and GitHub issues. Use when the user wants to scope, plan or break down new work.
---

# Scope feature

> **Skeleton:** scope only, no steps yet.

**Goal:** turn a rough idea into GitHub issues that are each ready for one of the core skills to build.

| Mode | Use when | Produces | Details |
| --- | --- | --- | --- |
| **1. PRD** | There's an idea but no approved PRD | A short PRD | [`references/prd.md`](references/prd.md) |
| **2. Technical design** | The PRD is approved | A design, then GitHub issues | [`references/technical-design.md`](references/technical-design.md) |

**Checkpoints:** stop at each one and wait for the user.
1. **After the PRD:** it stays a draft in the conversation until the user explicitly approves it. It's then saved as a GitHub feature issue marked `Status: Approved`, and mode 2 can start.
2. **Before creating task issues:** show the full list. Create none of them until the user says yes.

**Out of scope**
- Building anything: the issues are handed to the core skills.
- Editing `standards/`.

**Done when:** the approved issues are on GitHub, linked to their parent issue and in build order.
