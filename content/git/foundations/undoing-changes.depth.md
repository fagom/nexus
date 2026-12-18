## HEAD, the branch and what reset really edits

`git reset` has one core job: it moves the current branch (the thing `HEAD` points to) to another commit. The mode decides how much of the rest follows. This is why the same command is described as "undo a commit" and "unstage a file". With a path (`git reset <path>`) it does not move the branch at all; it only copies the index entry for that path from `HEAD`, which is the older spelling of `git restore --staged <path>`. Seeing that `reset` is a branch-and-index operation, and `restore` a file operation, removes most of the confusion. In the Git documentation the three modes are described as moving `HEAD`, optionally updating the index and optionally updating the working tree.

## restore versus checkout versus switch

For many years `git checkout` did two unrelated things: switched branches and restored files. Since Git 2.23 the two jobs are split. `git switch` changes branches, `git restore` restores files, and `git checkout` still works for both. The split is worth adopting because the old command's behaviour depended on whether its argument looked like a branch or a path, which led to real accidents: a file that happened to share a branch's name, for instance. If you see `git checkout -- file` in an older tutorial, it means `git restore file`.

## Revert of a merge commit

A normal commit has one parent, so the reverse patch is well defined. A **merge commit** has two or more parents, so Git needs to know which side you consider the "mainline". `git revert -m 1 <merge>` reverts relative to the first parent, which is almost always the branch you merged into. A well known trap follows: after reverting a merge, merging the same branch again brings in **nothing**, because Git thinks those commits are already merged. The usual fix is to revert the revert before re-merging. This is worth knowing for interviews about release management.

## Undoing a commit that is already in release branches

In a team that backports fixes, a bad commit may exist on several branches. The clean approach is to revert on each branch separately (with `git cherry-pick` of the revert commit if you prefer). Because revert is just a commit, it can be moved around like any other. Contrast with `reset`, which has no portable form: it only edits the one branch you run it on.

## Recovery windows and garbage collection

Unreachable objects are not deleted immediately. `git gc` prunes objects older than `gc.pruneExpire` (two weeks by default) when they are not reachable from any ref or reflog entry. Reflog entries expire after `gc.reflogExpire` (90 days) for reachable entries and `gc.reflogExpireUnreachable` (30 days) for unreachable ones. In practice this is a generous window, but it is not a promise: a server may run garbage collection aggressively, and a fresh clone has no reflog of your earlier work at all. Local reflogs are a personal safety net, not a backup.

## Making destructive commands safer

A few settings and habits reduce risk. `git clean` refuses to run unless `clean.requireForce` is on (the default) or you pass `-f`, which is the reason to always use `-n` first. `git push --force-with-lease` instead of `--force` refuses to overwrite remote commits you have not seen. Many people add aliases such as `git undo = reset --soft HEAD~1`. Git also stores the previous values of `HEAD` in `ORIG_HEAD` before dangerous operations such as reset and merge, so `git reset --hard ORIG_HEAD` often undoes the last operation.

## Decisions and trade-offs

Every undo tool trades safety against tidiness. `revert` is safe on shared history because it adds a commit, but leaves the mistake visible. `reset` gives a clean history but rewrites it, so it belongs only to commits nobody else has. `restore` and `checkout` discard working changes for good, so the question to ask first is whether the work was ever committed.

## How it fails

The dangerous failure is `git reset --hard` or `git checkout .` on uncommitted edits, which cannot be recovered by Git. Resetting a branch that others have pulled makes their history diverge. Reverting a merge commit without choosing a mainline parent fails or reverts the wrong side, and a later re-merge of the same branch can silently skip the reverted changes.

## In production

Teams treat shared branches as append-only and undo mistakes with revert, keeping reset for local clean-up. Protected branches block force pushes, and engineers get in the habit of committing or stashing before risky commands, and checking `git reflog` before assuming something is lost.

## Interview angles

- "How do you undo a commit that is already pushed?" `git revert`, because it adds a commit and rewrites nothing, so teammates are unaffected.
- "What is the difference between `reset --soft`, `--mixed` and `--hard`?" What happens to the index and the working tree: kept staged, kept unstaged, or overwritten.
- "I ran `git reset --hard` and lost commits. Can I get them back?" Yes, if they were committed: find them in `git reflog` and reset to that hash. Uncommitted changes are not recoverable.
- "Why not just amend a pushed commit?" It creates a new commit with a different hash, so everyone who pulled the old one ends up diverged.
