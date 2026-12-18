### What this is about
A branch is just a movable label on a commit, and `HEAD` is the label that says where you are. You create branches, move between them, clean up merged ones, and rescue work made while HEAD was detached.

### What you need to know
- `git switch -c <name>` creates a branch and switches to it.
- Committing moves the branch you are on; other branches stay where they were.
- `git branch --merged main` lists branches whose work is already in `main`.
- In a detached HEAD, `git switch -c <name>` gives your new commits a branch.

### What you'll do
Run the cells to see branches diverge and your files change as you switch. Then do the tasks: start a feature branch, delete the merged branches, and rescue commits made in a detached HEAD.

## Task 1
Write `start_feature(repo, name, message)`. Create a new branch called `name`, switch to it and make one commit with `message`. The branch `main` must not move.

## Task 2
Write `delete_merged(repo)`. You are on `main`. Delete every local branch that is fully merged into `main`, **except** `main` itself. Branches with commits that are not in `main` must be kept.

## Task 3
Write `rescue(repo)`. The repository is in a detached HEAD with commits that belong to no branch. Create a branch named `rescued` at the current commit and switch to it, so the work is kept.
