# Mode 2: Technical design

Turn an approved PRD into a short design, then into task issues.

## 1. Check the PRD

Read the feature issue. Stop unless it says `**Status:** Approved` and the user opened it: the repo
is public, so anyone can open an issue. In a private repo, the user's say-so is enough. If the PRD has gaps, go back to mode 1.

## 2. Design

Read `standards/docs/`, and the READMEs of the existing components, clients and workflows. Reuse
before building new. Then draft, in half a page or so:

- **Approach:** the data flow from source to output. Add a small diagram if it helps.
- **Reused, changed and new:** which components, clients and workflows fall in each group.
- **Risks:** what could sink this, and how to find out early.

Ask the user about any choice that is really theirs, such as a paid service.

## 3. Split into tasks

Each task is one pull request that can be reviewed on its own, and maps to one skill:

| Work | Skill |
| --- | --- |
| New component | `create-component` |
| Change or improve a component | `revise-component` |
| New workflow | `create-workflow` |
| Change or improve a workflow | `revise-workflow` |
| Anything else, such as a new client or a standards change | `none`: say so, the user handles it |

Start each title with who does the work:

- `[AI]`: `build-next-issue` can build it unattended. It has one of the four skills, its scope is
  settled, and it needs no paid calls to judge, so not "improve the eval results" tasks.
- `[Human]`: everything else.

An `[AI]` task can be built the day it's created, with nobody to ask, so its scope and acceptance
criteria must stand on their own.

Order them so that whatever a task needs is built first. Acceptance criteria must be checkable, and
together cover every PRD requirement.

## 4. Checkpoint: approve the plan

Show the design and a table of tasks: title, repo (public or private), skill, and what each depends
on. Revise until the user approves both.

## 5. Create the issues

1. Add the design to the feature issue's Technical design section. Change nothing else in it:
   `gh api -X PATCH repos/<owner>/<repo>/issues/<feature> -F body=@<file>`
2. Create each task in build order, from the
   [task template](../../../../.github/ISSUE_TEMPLATE/task.md) without its `---` header. Keep the
   `number` and `id` of each:
   `gh api repos/<owner>/<repo>/issues -f title="<[AI] or [Human]> <task>" -F body=@<file> --jq '.number, .id'`
3. Link each task to the feature, then to each task it depends on. Both take the `id`, not the
   number:
   ```bash
   gh api repos/<owner>/<repo>/issues/<feature number>/sub_issues -F sub_issue_id=<task id>
   gh api repos/<owner>/<repo>/issues/<task number>/dependencies/blocked_by -F issue_id=<other task id>
   ```

If a step fails, check what already exists before retrying, so nothing is created twice. Finish
with links to the feature and its tasks, and which task to start with.
