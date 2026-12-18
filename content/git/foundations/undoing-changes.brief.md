### What this is about
Mistakes happen at three layers: edits in the working folder, content in the staging area, and commits. Each has its own undo, and the safe choice depends on whether the work has been shared.

### What you need to know
- `git restore <file>` copies a file from the **index**; add `--staged` to undo staging instead.
- `git reset --soft HEAD~1` removes the last commit and keeps its changes **staged**.
- `git revert <commit>` adds a new commit that cancels an old one, and leaves history untouched.
- Uncommitted edits are the only work Git cannot bring back.

### What you'll do
Run the cells to see each undo in action. Then do the tasks: throw away only your latest unstaged edit, take back a commit while keeping its work, and revert an old commit from the middle of the history.

## Task 1
Write `clean_up(repo, path)`. The file `path` has an edit that is **staged**, and a further edit on top that is **not**. Discard only the unstaged edit. Afterwards the file must hold the staged version, and still be staged.

## Task 2
Write `uncommit(repo)`. Remove the last commit from the branch but keep its changes **staged**, ready to commit again. Nothing may be lost from your files.

## Task 3
Write `revert_commit(repo, rev)`. Undo the commit `rev` by adding a **new** commit that cancels it. The history must keep every existing commit, and the other files must be unchanged.
