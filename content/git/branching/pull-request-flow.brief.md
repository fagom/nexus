### What this is about
A pull request proposes merging a pushed branch into `main`, with review and checks. You do the Git side of the cycle: branch and push, bring `main` into your branch, and land the work as a single squashed commit.

### What you need to know
- `git push -u origin <branch>` publishes a branch and sets its upstream.
- To update a branch: `git fetch origin` and `git merge origin/main`.
- A **squash merge** combines a branch into one new commit with a single parent: `git merge --squash <branch>` stages the changes and you commit them.
- After a squash merge, Git does not know the branch was merged, so `git branch -d` refuses.

### What you'll do
Run the cells to push a branch and let `main` move on. Then do the tasks: open a feature branch, update it with the new `main`, and squash-merge a branch into `main`.

## Task 1
Write `open_branch(repo, name, message)`. Create a branch called `name`, make one commit with `message` on it, and push it to `origin`, tracking it. `main` on the remote must not change.

## Task 2
Write `update_branch(repo)`. You are on a feature branch and `origin/main` has new commits. Fetch them and **merge** `origin/main` into your branch, so that your branch contains the new work as well as its own.

## Task 3
Write `squash_merge(repo, branch, message)`. You are on `main`. Land `branch` as a **single new commit** on `main` with the message `message`, and one parent. The branch's own commits must not become part of `main`'s history.
