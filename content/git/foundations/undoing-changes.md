## Three layers, three undos

To undo a **working folder** edit, `git restore <file>`. To undo **staging**, `git restore --staged <file>`. To undo a **commit**, choose between `git reset` (move the branch) and `git revert` (add a new commit).

## reset modes

`--soft` moves the branch and keeps everything staged. `--mixed` (the default) also clears the index but keeps your edits. `--hard` also overwrites your files, and is the one that can lose uncommitted work.

## Shared history

If a commit is already pushed, others may have built on it. `git revert <commit>` is safe, because it only adds.
