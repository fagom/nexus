### What this is about
Git records **snapshots** of your project, and changes move through three places before they are history: the working folder, the staging area and the repository. You practise moving changes between them.

### What you need to know
- A commit is a snapshot, not a list of edits.
- `git add` copies content into the staging area; `git commit` records the staging area.
- `git status --short` shows two columns: staged on the left, unstaged on the right.
- `git show <commit>:<path>` prints a file as it was in that commit.

### What you'll do
Run the cells to build a small history and look inside a commit. Then do the tasks: commit only part of your work, read an old snapshot, and find what changed between two commits.

## Task 1
Write `commit_only(repo, path, message)`. Two files have changed in the working folder. Stage and commit **only** `path`. The other changed file must stay as an unstaged change, and the new commit must hold the new content of `path`.

## Task 2
Write `snapshot(repo, rev)`. Return a dictionary `{path: text}` with every file as it was in commit `rev` (for example `"HEAD~1"`). Reading history must not change your working folder or index.

## Task 3
Write `changed_files(repo, old, new)`. Return the **sorted** list of paths whose content differs between commit `old` and commit `new`, counting files that were added or deleted. Files that are identical in both are not listed.
