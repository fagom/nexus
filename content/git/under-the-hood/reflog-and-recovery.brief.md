### What this is about
The reflog is Git's local diary of where `HEAD` and each branch have been. Because commits are never changed, an undone reset or a deleted branch can almost always be brought back, as long as the work was committed and not too much time has passed.

### What you need to know
- `git reflog` lists `HEAD@{n}` positions, newest first, with the reason for each move.
- `git reset --hard HEAD@{1}` returns to where HEAD was one move ago.
- A deleted branch's last commit is still in the reflog; recreate it with `git branch <name> <hash>`.
- `git log -g --format=%H%x09%gs` walks the reflog in a form a script can parse.
- Uncommitted work is not in the reflog, and the reflog is local and expires.

### What you'll do
Run the cells to delete a branch and undo a reset by reading the reflog. Then do the tasks: undo a hard reset, rescue a deleted branch, and find a lost commit by its message.

## Task 1
Write `undo_reset(repo)`. A `git reset --hard HEAD~2` has just thrown away two commits. Put the branch back where it was before the reset, with the files restored.

## Task 2
Write `rescue_branch(repo, name)`. The branch `name` was deleted with `git branch -D` and you are on `main`. Recreate it at the last commit it pointed to.

## Task 3
Write `recover_commit(repo, message)`. A commit with the subject `message` was made, then thrown away by a reset, and new commits have been made since. Find it in the reflog and create a branch called `recovered` at it.
