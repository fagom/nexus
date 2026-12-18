## References, not copies

Branches, tags and remote-tracking branches are all **references** (refs): files under `.git/refs/` (or entries in a packed file) that map a name to a commit hash. `refs/heads/` holds branches, `refs/tags/` tags and `refs/remotes/` remote-tracking branches. `HEAD` is a **symbolic reference**: a file that holds the *name* of another reference rather than a hash. Because refs are tiny and the commit graph is immutable, creating, moving and deleting refs is nearly free, which is why Git encourages so many branches. Commands such as `git update-ref`, `git symbolic-ref` and `git show-ref` read and write them directly, and are useful for scripting and for understanding what the friendlier commands do.

## Reachability decides what survives

Git keeps a commit as long as something **reaches** it: a branch, a tag, a remote-tracking branch, the reflog, the stash, or another reachable commit's parent chain. Deleting a branch removes one way of reaching commits. If nothing else reaches them, they become **unreachable** and are candidates for garbage collection after the grace period. This single idea explains `-d` versus `-D`, detached HEAD warnings, why rebases leave old commits around, and why the reflog is a safety net: it is simply another set of references that keeps recent positions of HEAD alive.

## What a switch actually does

`git switch` compares the tree of the current commit with the tree of the target. Files identical in both are left alone, which is why switching is fast and why your edits to unchanged files come along. Files that differ are updated in the working folder and index. If you have uncommitted changes to a file that differs between the two commits, Git cannot reconcile them and refuses, unless the changes can be carried over cleanly. With `--merge` Git attempts a three-way merge of your edits into the target, and `--discard-changes` throws them away. Untracked files are never touched unless the target branch has a tracked file at the same path, in which case Git refuses rather than overwrite.

## Branching models

How a team uses branches is a policy choice. **Trunk-based development** keeps one main line and very short-lived branches, with incomplete work hidden behind feature flags, and suits teams that deploy continuously. **GitHub flow** is the same idea with pull requests: branch, review, merge, deploy. **Git Flow** adds long-lived `develop` and `release` branches and suits versioned products with scheduled releases, at the cost of more merging. The teams module compares these. For now, the useful rule is that the longer a branch lives, the more it costs.

## Remote-tracking branches are read-only mirrors

`origin/main` looks like a branch, but you cannot commit on it. It is a bookmark Git updates when it talks to the remote. Checking one out directly gives you a detached HEAD. To work on it, create a local branch that **tracks** it: `git switch main` does this automatically if only the remote branch of that name exists (it sets `main` up to track `origin/main`). The relationship is stored in `.git/config` as `branch.<name>.remote` and `branch.<name>.merge`.

## Limits and housekeeping at scale

Hundreds of branches are no problem for Git itself, but they are a problem for people: stale branches hide the live ones. Many teams auto-delete merged branches and run a periodic cleanup. Very large numbers of refs (tens of thousands) slow down operations like `git fetch` and `git branch`, which is why big monorepos enforce branch hygiene and sometimes use ref storage optimisations such as the reftable format that newer Git versions support.

## Decisions and trade-offs

Branches are nearly free, which tempts people to keep many long-lived ones; the cost shows up later as large, risky merges. Short-lived branches integrate cheaply but need discipline about splitting work. Naming conventions look trivial and pay off in tooling, search and cleanup.

## How it fails

Failures include committing on the wrong branch, switching with uncommitted changes that conflict, working in a detached HEAD and losing the commits, and deleting an unmerged branch with `-D`. Stale branches pile up and confuse everyone about what is current.

## In production

Teams delete branches after merge (often automatically), protect `main`, enforce a naming pattern, and show the current branch in the shell prompt. CI runs on every branch, and a regular clean-up removes remote branches that are merged or abandoned.

## Interview angles

- "What is a branch in Git?" A movable pointer to a commit; making one is O(1) and copies nothing. Contrast with tools that copy directories.
- "What is HEAD?" A pointer to the current branch (a symbolic reference), or directly to a commit in a detached state.
- "You committed in a detached HEAD and switched away. Is your work lost?" Not immediately: the commits are unreachable but remain until garbage collection; find them in `git reflog` and put a branch on them.
- "Difference between `git branch -d` and `-D`?" `-d` refuses to delete a branch with unmerged commits; `-D` forces it.
- "Why are Git branches cheap, and how does that change how you work?" Because they are references, you branch for every task, not just for big features.
