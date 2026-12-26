# Mode 2: Technical design

Work through an approved PRD with the user in three stages: agree the architecture, outline the
tasks, then define and create the issues one at a time. Finish each stage before the next, and
don't show work from a later stage early.

## 1. Check the PRD

Read the feature issue. Stop unless it says `**Status:** Approved` and the user opened it: the repo
is public, so anyone can open an issue. In a private repo, the user's say-so is enough. If the PRD has gaps, go back to mode 1.

## 2. Agree the architecture

Read `standards/docs/`, and the READMEs of the existing components, clients and workflows. Then work
out the high-level design with the user, as a conversation:

- **Core concepts:** the main ideas and data, and what each one means here.
- **System design:** the main parts, what each is responsible for, and how data flows from source to
  output. Add a small diagram if it helps.
- **Hard problems and risks:** what could sink this, the options with their trade-offs, and which one
  you recommend.

Ask the user about any choice that is really theirs, such as a paid service. Stay at this level:
no task list, issues or field-by-field detail yet.

**Checkpoint: approve the architecture.** Sum it up in half a page or so, and revise it until the
user approves it.

## 3. Outline the tasks

List what has to be created or revised to build that architecture. Reuse before building new. Each
task is one pull request that can be reviewed on its own, and maps to one skill:

| Work | Skill |
| --- | --- |
| New component | `create-component` |
| Change or improve a component | `revise-component` |
| New workflow | `create-workflow` |
| Change or improve a workflow | `revise-workflow` |
| Anything else, such as a new or changed client, or a standards change | `none`: say so, the user handles it |

Show one table in build order, so that whatever a task needs comes first: task, repo (public or
private), skill, and what it depends on. One line per task; its scope is settled in section 4.
Together the tasks must cover every PRD requirement.

**Checkpoint: approve the outline.** Revise it until the user approves it. Then add the architecture
and the outline to the feature issue's Technical design section, and change nothing else in it. If
the feature issue is public, leave out private tasks and details.

`gh api -X PATCH repos/<owner>/<repo>/issues/<feature number> -F body=@<file>`

## 4. Define and create the issues, one at a time

Take the first task in the outline that has no issue yet, and do all of these steps before you
mention the next one. **Never draft, propose or create more than one issue at a time,** even if the
next ones look obvious.

1. **Propose the issue.** Show a draft from the
   [task template](../../../../.github/ISSUE_TEMPLATE/task.md), with its title, its repo and what it
   depends on. Be careful about the scope: what's in, what's out, and acceptance criteria that can
   be checked. Ask about anything unclear. Recommend a tag, and say why:
   - `[AI]`: `build-next-issue` can build it unattended. It has one of the four skills, its scope is
     settled, and it needs no paid calls to judge, so not "improve the eval results" tasks. It can be
     built the day it's created, with nobody to ask, so the issue must stand on its own.
   - `[Human]`: everything else.
2. **Checkpoint: approve the issue.** Stop and wait for feedback. Revise the draft until the user
   approves this issue. Approving the outline or an earlier issue doesn't count.
3. **Create it** in its repo, from the template without its `---` header. Keep its `number` and `id`:
   `gh api repos/<owner>/<repo>/issues -f title="<[AI] or [Human]> <task>" -F body=@<file> --jq '.number, .id'`
4. **Link it** to the feature, then to each task it depends on, unless the link would cross repos (see
   the rules in `SKILL.md`). Both take the `id`, not the number:
   ```bash
   gh api repos/<owner>/<repo>/issues/<feature number>/sub_issues -F sub_issue_id=<task id>
   gh api repos/<owner>/<repo>/issues/<task number>/dependencies/blocked_by -F issue_id=<other task id>
   ```
5. **Share the link,** then go back to step 1 for the next task.

If defining an issue shows that the outline or the architecture is wrong, stop and agree the change
with the user, update the feature issue, then carry on. If a step fails, check what already exists
before retrying, so nothing is created twice.

When every task has an issue, check that together they cover every PRD requirement. Finish with links
to the feature and its tasks, and which task to start with.
