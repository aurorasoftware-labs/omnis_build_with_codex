# How changes reach this repository

This file is for contributors and coding agents. The repository owner reviews each proposed change before it is committed or published.

## Find the work

1. Read the README, AGENTS.md, CONTRIBUTING.md, and relevant architecture or deployment docs.
2. Check the current branch and working tree with `git status --short --branch` and inspect recent history with `git log -5 --oneline`. Preserve unrelated work.
3. Find the relevant files with `rg --files`, then search symbols or text with `rg "pattern" path`. Read the surrounding implementation and tests before editing.

## Edit and verify

1. Make a focused change on a separate branch. Do not put credentials, private user data, generated build output, or local environment files in a commit.
2. Run the checks documented in CONTRIBUTING.md for the affected area. Record the exact commands and their results. State clearly when a check was not run or could not run.
3. Review `git diff --check`, `git diff --stat`, `git diff`, and `git status --short`. Confirm that every changed file belongs to the proposal. Update documentation when behavior or configuration changes.

## Owner approval and publication

Before **committing, pushing, opening or updating a pull request, merging, tagging, releasing, or deploying**, show the owner a concise review of the exact proposed changes: repository and branch, changed files, purpose, verification results, risks, and the specific next action. Wait for explicit approval from the owner for that action. Approval for one proposal or action does not cover later changes or a different action. Keep the approved diff intact; if it changes materially, request approval again.

After approval, commit with a descriptive message, push the approved branch, and open a draft pull request unless the owner specifies another path. Include verification results and remaining limitations in the PR. Do not merge or deploy until the owner separately approves that step. Never bypass branch rules or required checks.

Git commands for the approved handoff:

```sh
git add <reviewed-files>
git diff --cached --check
git diff --cached
git commit -m "Describe the reviewed change"
git push -u origin <reviewed-branch>
```

These commands are examples, not permission to run them before approval.
