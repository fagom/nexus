## What a branch is

A branch is a name that points at one commit. `main` is just the branch Git creates first. When you commit while on a branch, Git creates the commit and moves that branch's pointer forward to it.

## HEAD

`HEAD` records where you are: usually the name of the current branch. `git switch <name>` points HEAD at another branch and rewrites your working folder to match that branch's snapshot. `git switch -c <name>` creates the branch first.

## Detached HEAD

Checking out a commit directly (`git switch --detach <hash>`) leaves HEAD pointing at a commit, with no branch. It is fine for looking around. If you commit there, give the work a branch with `git switch -c <name>` before moving away.
