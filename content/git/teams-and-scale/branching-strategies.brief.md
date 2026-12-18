### What this is about
Git has no opinion on how a team should use branches, so teams adopt a strategy. You practise the mechanics behind the common ones: cutting and tagging a release, landing a feature as a single squashed commit, and landing it with a straight history.

### What you need to know
- `git switch -c release/<version>` and `git tag -a v<version> -m ...` cut and name a release.
- `git merge --squash <branch>` stages the combined change; you then `git commit` it as one commit.
- `git rebase main` on the branch followed by `git merge --ff-only <branch>` on `main` lands every commit with no merge commit.
- Choose one landing method per repository and protect `main`.

### What you'll do
Run the cell to squash-merge a feature. Then do the tasks: cut an annotated release, squash-merge a branch, and land a branch with a straight line after `main` moved on.

## Task 1
Write `cut_release(repo, version)`. From `main`, create the branch `release/<version>` and an **annotated** tag `v<version>` with the message `Release <version>` on it. Leave `main` checked out.

## Task 2
Write `squash_merge(repo, branch, message)`. From `main`, bring the work of `branch` in as **one** new commit with `message`. There must be no merge commit, and the branch itself must be left alone.

## Task 3
Write `land_linear(repo, branch)`. `main` has moved on since `branch` was created. Land the branch's commits on `main` **one by one** with no merge commit, so the history is a straight line. End on `main`.
