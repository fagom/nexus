## What rebase does

`git rebase main` (run on your branch) finds the commits that are on your branch but not on `main`, sets them aside, moves your branch to the tip of `main`, and applies each set-aside commit again. The result has the same changes on a new base, so history is a straight line and there is no merge commit. Every replayed commit is a new commit with a new hash.

## Conflicts

Each commit is applied in turn, so a conflict can appear at any of them. Resolve the file, `git add` it and run `git rebase --continue`. `git rebase --abort` returns to where you began. During a rebase, "ours" is the branch you are rebasing onto and "theirs" is your own commit being replayed, the opposite of a merge.

## The golden rule

Rebase rewrites commits, so do it only to commits that are yours alone. If you must push rebased commits to a branch you share, tell the others, and use `--force-with-lease`.
