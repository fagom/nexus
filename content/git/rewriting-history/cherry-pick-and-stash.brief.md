### What this is about
Three tools for the ordinary slips of a working day: copying one commit to another branch, shelving work in progress, and moving commits you made on the wrong branch. None of them rewrites shared history.

### What you need to know
- `git cherry-pick -x <commit>` applies a commit's change as a **new** commit and records the original hash.
- `git stash` saves modified tracked files; `git stash -u` also saves untracked files; `git stash pop` brings them back.
- To rescue commits made on the wrong branch, create the new branch **first**, then reset the old one.
- `git cherry-pick A^..C` copies the range from `A` to `C`.

### What you'll do
Run the cells to copy a fix between branches and to shelve and restore work. Then do the tasks: backport a fix, stash everything, move commits to a new branch, and copy a range of commits.

## Task 1
Write `backport(repo, rev)`. You are on a release branch. Copy the commit `rev`, which is on another branch, onto the current branch as a **new commit**, and record the original commit hash in the message.

## Task 2
Write `shelve(repo)`. Your working folder has an edit to a tracked file **and** a new untracked file. Put both on the stash so that the folder is completely clean.

## Task 3
Write `move_to_branch(repo, name)`. The last commits on `main` have not been pushed and belong on a new branch. Create the branch `name` holding them, put `main` back to `origin/main`, and leave `name` checked out.

## Task 4
Write `backport_range(repo, first, last)`. You are on a release branch. Copy the commits from `first` to `last` inclusive (`first` is older), in order, onto the current branch.
