### What this is about
Rebase replays your commits on a new base to give a straight line, where a merge would record that the work happened in parallel. You rebase a feature onto an updated `main`, resolve a conflict in the middle of a rebase, and move a branch to a new base with `--onto`.

### What you need to know
- `git rebase main` on a feature branch copies its commits onto the tip of `main`, with new hashes.
- A conflict stops the rebase: edit, `git add`, then `git rebase --continue`; or `git rebase --abort`.
- During a rebase, **theirs** is your own commit being replayed, the reverse of a merge.
- `git rebase --onto <new-base> <old-base> <branch>` moves just the commits after `<old-base>`.
- Never rebase commits that others already have.

### What you'll do
Run the cells to see the graph before and after a rebase. Then do the tasks: rebase a feature onto `main`, finish a rebase that stopped on a conflict, and move a branch to a new base.

## Task 1
Write `rebase_onto_main(repo)`. You are on `feature`, which branched from `main`, and `main` has moved on. Replay the feature's commits on top of `main` so that the history is a straight line with no merge commit.

## Task 2
Write `finish_rebase(repo)`. A `git rebase main` of the branch `spicy` has stopped on a conflict in `menu.txt`. Make the final file keep **both** lines (`masala chai` and `filter coffee`) with no markers, and finish the rebase so that you are back on `spicy`.

## Task 3
Write `move_topic(repo)`. The branch `topic` was started from `feature`, and `feature` has stalled. Move only `topic`'s own commits onto `main`, so that `topic` no longer includes `feature`'s commits. `feature` itself must not change.
