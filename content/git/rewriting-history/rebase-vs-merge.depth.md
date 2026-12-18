## Rebase is a series of cherry-picks

Under the hood `git rebase <upstream>` computes the commits reachable from your branch but not from `<upstream>` (`<upstream>..HEAD`), detaches HEAD at `<upstream>`, and cherry-picks each commit in order. A cherry-pick is a three-way merge of the commit's parent, the commit and the current tip. This explains many behaviours: each replayed commit can conflict independently, an empty result is dropped (a commit whose change already exists upstream simply disappears, which is why `--skip` is sometimes right), and the replayed commits have new parents and therefore new hashes. Git also looks at patch content to avoid replaying commits that are already upstream under a different hash, which is why rebasing after someone cherry-picked your commit often goes smoothly.

## The two meanings of ours and theirs

In a merge, the current branch is "ours" and the branch being merged is "theirs". In a rebase the roles are reversed in terms of the branches, because the rebase builds on top of the upstream: "ours" is the upstream plus what has been replayed so far, and "theirs" is the commit being applied. The same internal logic, applied to a different arrangement, produces the opposite wording. Configuring `merge.conflictStyle` to `zdiff3` and reading the commit identifiers on the markers (`>>>>>>> cd19373 (spicy)`) helps avoid mistakes, since the marker names the actual commit.

## Fast-forward after rebase

After `git rebase main`, the feature branch contains `main`'s tip as an ancestor, so `git merge feature` on `main` is a fast-forward. Teams that want linear history often enforce `--ff-only` merges, requiring a rebase before every merge. On busy repositories this creates a race: each merge makes the other open branches "out of date", and every author has to rebase again. **Merge queues** solve this by serialising and testing the combined result automatically.

## Rebase and merges

A plain rebase discards merge commits and replays only the non-merge commits, which flattens the shape of the history. `--rebase-merges` (formerly `--preserve-merges`, now removed) recreates the topology using `label`, `reset` and `merge` commands in the todo list, which is needed when the merges themselves carry meaning, for example a branch that integrated a long-running feature. It is a more advanced mode and conflicts are harder to reason about. For most daily use, avoid having merge commits inside a branch that you intend to rebase.

## Performance and large histories

Rebasing replays commits, so its cost grows with the number of commits and the size of their diffs. Rebasing hundreds of commits across a large rename can be slow and conflict-heavy. In such cases, squashing first (one replay, one conflict resolution) or merging may be cheaper. Git's `ort` merge machinery, used by rebase since Git 2.26, is much faster than the old apply-based rebase, and handles renames better.

## Reflog and ORIG_HEAD as safety nets

Before a rebase starts, Git records the original tip in `ORIG_HEAD`, and in the branch's reflog. This is why `git reset --hard ORIG_HEAD` immediately after a rebase restores the old state, and why you can recover from a rebase that went wrong days later, within the reflog expiry. A backup branch (`git branch backup`) before a risky rebase is cheaper than any investigation afterwards.

## Decisions and trade-offs

Rebase yields a linear history and per-commit conflict resolution; merge yields one conflict resolution and an accurate record. Rebase is a good way to keep a private branch current, and a bad way to integrate a shared one. Consistency across the team matters more than which side you pick.

## How it fails

The classic disaster is rebasing commits teammates already have, which creates duplicate histories. Conflicts repeated at each commit waste time, 'ours' and 'theirs' are reversed from a merge and cause wrong resolutions, and a rebase that silently drops an already-applied commit can surprise you.

## In production

Many teams rebase locally, then land with squash or fast-forward. They set `pull.rebase` or `pull.ff only` to avoid accidental merge commits, run CI on the rebased result, and document the rule so new people do not rewrite shared branches.

## Interview angles

- "Merge or rebase?" Merge preserves what happened and is safe on shared branches; rebase gives a linear history by rewriting commits and is for private branches. Many teams rebase locally and merge or squash on landing.
- "What is the golden rule of rebase?" Never rebase commits that others have; it makes their history diverge from yours.
- "In a rebase conflict, what does `--ours` refer to?" The branch you are rebasing onto (upstream); `--theirs` is the commit being replayed, which is your work.
- "What does `git rebase --onto A B C` do?" Replays the commits on `C` that are not on `B`, onto `A`.
- "Why does `git pull` sometimes create a merge commit and how do you avoid it?" Because your local commits and the remote's diverged, and pull merges; use `--rebase` or `--ff-only`, or set `pull.rebase`.
