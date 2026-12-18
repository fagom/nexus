## What it records

Each time HEAD or a branch moves (commit, checkout, merge, rebase, reset, amend) Git appends a line to the reflog. `git reflog` shows HEAD's, newest first, as `<hash> HEAD@{n}: <what happened>`. Each branch has its own as well: `git reflog show main`.

## Recovering

To undo a bad reset, find the entry before it and run `git reset --hard HEAD@{n}`. To rescue a deleted branch, find the last commit it pointed at and `git branch <name> <hash>`. `git fsck --lost-found` lists unreachable commits when the reflog is not enough.

## Limits

Entries expire (90 days if reachable, 30 if not, by default) and the reflog is local. Uncommitted edits are not in it.
