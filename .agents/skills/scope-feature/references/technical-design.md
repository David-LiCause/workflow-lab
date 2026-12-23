# Mode 2: Technical design

> **Skeleton:** scope only, no steps yet.

**Goal:** turn an approved PRD into a design, then into issues that can each be built on their own.

**In scope**
- Check the feature issue says `Status: Approved`. If not, stop.
- Check which existing components, clients and workflows can be reused before proposing new ones.
- Write a short design: what gets built or changed, how data flows, and the main risks.
- Split it into issues, each small enough for one pull request, with the issues it depends on.

**Each issue maps to one skill**

| Work | Skill |
| --- | --- |
| New component | `create-component` |
| Change or improve a component | `revise-component` |
| New workflow | `create-workflow` |
| Change or improve a workflow | `revise-workflow` |
| Anything else, such as a new client or a standards change | None: flag it for the user |

**Issue pattern**
- One parent issue per feature, holding the approved PRD (created in mode 1): [`feature.md`](../../../../.github/ISSUE_TEMPLATE/feature.md).
- One child issue per piece of work, linked to the parent: [`task.md`](../../../../.github/ISSUE_TEMPLATE/task.md).

**Ends at checkpoint 2:** the user approves the issue list, then the task issues are created.
