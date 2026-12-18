## Cherry-pick is a three-way merge

To pick commit `C` with parent `P` onto the current commit `H`, Git performs a three-way merge where the **base** is `P`, "ours" is `H` and "theirs" is `C`. The result is the changes between `P` and `C` applied to `H`, committed with `C`'s message and author. This is why a pick succeeds when the surrounding code is unchanged and conflicts when it differs, and why picking a commit onto a branch that already contains the same change produces an empty commit, which Git reports. Because it is the same operation that rebase repeats, understanding cherry-pick explains rebase conflicts.

## Backporting and release maintenance

Maintaining several release lines (`release/2.3`, `release/2.4`, `main`) usually means fixing a bug on `main` first and then backporting. Good practice: fix on the oldest supported branch that has the bug, or on `main` first, and pick forward or backward with `-x` so that the origin is traceable; keep each fix as a single self-contained commit, which makes picking trivial; and automate the common case. Tools and bots exist that open a backport pull request when a label such as `backport-2.3` is added. `git cherry` and `git log --cherry-pick --left-right main...release` show which commits exist on one side and not the other, comparing by patch content rather than by hash, so they find the copies that cherry-picks created.

## The shape of a stash

`git stash` creates a commit for the working tree state whose parents are the current HEAD and a second commit holding the index state, and stores it on `refs/stash`. With `-u`, a third parent commit holds the untracked files. These are normal objects, so the usual rules apply: they are protected from garbage collection only while referenced, which is why a dropped stash can be recovered with `git fsck --unreachable` shortly afterwards. Older entries live in the stash's reflog, which is how `stash@{1}` works. The stash is per repository and is not transferred by push or clone.

## Stash, worktrees and branches

Stash is a convenience for context switching, not a storage system. For longer-lived parallel work there are better tools. A work-in-progress branch (`git switch -c wip/login`, commit, switch away) is durable, can be pushed for backup and can be tidied later with a rebase. `git worktree add ../hotfix main` checks out a second branch in another folder so you can work on two things at once without stashing at all; the teams module covers worktrees. Many developers use stash for minutes and branches for hours.

## Reset, restore and the wrong-branch recipe

The rescue recipe relies on the fact that `git reset --hard <rev>` moves the **current branch** to `<rev>`, rewrites the index and working folder, and leaves the old commit reachable only through whatever else points at it. Creating the branch first gives it that second pointer. The equivalent without moving the working folder is `git branch -f main origin/main` while on the new branch, which moves the `main` label directly without touching files. It is a cleaner variant when you are already on the feature branch, and it refuses to move the branch you are currently on, which makes it harder to hurt yourself.

## Duplicated commits and merges

Cherry-picking creates duplicate changes with different identities. When the two branches are later merged, Git compares trees rather than commit identity, so identical changes merge cleanly because both sides made the same edit. Trouble arises when one copy was later modified: the merge sees two differing edits on the same lines and reports a conflict. Rebase has a special case that detects an already-applied patch by its content hash (`git patch-id`) and skips it. Teams that cherry-pick between long-lived branches benefit from agreeing a single direction, fix on `main` and backport, so that duplicates are predictable.

## Decisions and trade-offs

Cherry-pick copies exactly the change you want, at the cost of duplicate commits with different hashes that can conflict later. Stash is fast for a short interruption but easy to forget; a work-in-progress branch is more durable. For parallel long-running work, a worktree beats both.

## How it fails

A cherry-pick can conflict when the surrounding code differs, or apply a change that depends on an earlier commit you did not take. Stashed work is forgotten, popped onto the wrong branch, or left behind because untracked files were not included. Dropped stashes are recoverable only for a short time.

## In production

Release teams backport with `cherry-pick -x` so the origin is traceable, often by bots that open a pull request per supported branch. Developers name their stashes, clear old ones, and prefer a branch or worktree when the interruption is long.

## Interview angles

- "When would you use cherry-pick?" Backporting a fix to a release branch, rescuing a single commit, or moving a commit to the right branch; not as a routine way to share work.
- "What does `git stash` save, and what does it miss by default?" Modified tracked files and staged changes; untracked files need `-u` and ignored files `-a`.
- "You committed on `main` instead of a feature branch and have not pushed. Fix it." `git branch feature`, `git reset --hard origin/main`, `git switch feature`. Branch first so the commits stay reachable.
- "What is the difference between `git stash pop` and `git stash apply`?" Pop removes the entry after applying it; apply keeps it.
- "Why does a cherry-picked commit have a different hash?" Its parent and committer date differ, and the hash covers the parent, so it is a new commit with the same change.
