## How the three-way merge decides

For each path, Git compares three versions: the merge base, ours and theirs. If ours equals the base, take theirs. If theirs equals the base, take ours. If ours equals theirs, take either. Otherwise it merges the **content** line by line, using a diff of each side against the base, and where the changed regions overlap, it reports a conflict. This is why a merge needs the common ancestor: without it, two differing versions of a file offer no clue about who changed what. The default algorithm today is called **ort** (Ostensibly Recursive's Twin), which replaced **recursive** in Git 2.34. It is faster, handles renames better and handles large trees well.

## The merge base and criss-cross merges

Usually there is one best common ancestor, found with `git merge-base A B`. In repositories where branches have merged into each other repeatedly, two branches can have **more than one** equally good common ancestor (a "criss-cross" merge). The recursive and ort strategies handle this by first merging the ancestors into a virtual one. If you see surprising conflicts that seem to reappear, a criss-cross history is a likely cause, and `git merge-base --all` shows the candidates.

## Rename detection is heuristic

Git does not record renames. It **infers** them at merge time by comparing content: if a deleted path and an added path are similar enough (50% by default), Git treats the pair as a rename and applies the other side's edits to the new name. Large edits combined with a move can fall below the threshold and appear as a delete plus an add, producing a confusing conflict. A good habit is to do a rename in its own commit with no other changes, so the similarity is 100%.

## The index during a conflict

In a conflicted merge, the index holds up to **three versions** of each unmerged path, in numbered stages: stage 1 is the base, stage 2 is ours and stage 3 is theirs. `git ls-files -u` lists them. `git show :1:menu.txt`, `:2:` and `:3:` print each version. The working file contains the textual merge with markers. When you `git add` the file, Git collapses the three stages into one (stage 0), which is what "resolved" means. Understanding this explains how `git checkout --ours` and `--theirs` work: they copy stage 2 or 3 into the working file.

## Merge commits and the "first parent"

A merge commit has two or more parents, in order. The **first parent** is the branch you were on, and the **second** is what you merged in. `git log --first-parent` follows only the first-parent chain, which shows the history of `main` as a list of merges, without the individual commits of each branch. This is how teams read release history on a branch that uses merge commits. It is also why `-m 1` is used when reverting a merge: it says "undo relative to the first parent".

## Merge, squash and rebase

Merging preserves history exactly as it happened, including the fact that work happened in parallel. A **squash merge** collapses the branch into one new commit on the target, with a single parent: a tidy history, but the branch's individual commits are gone and Git no longer knows the branch was merged (`git branch --merged` will not list it). A **rebase** replays your commits on top of the target for a straight line with no merge commits, at the cost of rewriting those commits. Teams choose one for pull requests; the rebase lesson covers the trade-offs.

## Semantic conflicts

Git detects only textual overlap. Two branches can merge without a single conflict marker and still break the program: one renames a function and another adds a call to the old name. Continuous integration that runs on the **merged result** (many platforms test the merge of the branch with `main`, not just the branch) is the defence, together with merging `main` into long-running branches regularly.

## Decisions and trade-offs

A merge commit tells the truth about parallel work but makes history branchy; fast-forward keeps it linear when possible. Resolving conflicts early, with small branches, is far cheaper than late. Tools that propose resolutions save time but can hide a wrong choice, so the result still needs reading and testing.

## How it fails

A textually clean merge can still be semantically broken, because two people changed related code in different places. Committing conflict markers, resolving by always taking one side, and merging without running tests are the usual causes of a broken main. An aborted merge in a dirty working folder can also make recovery confusing.

## In production

Teams run the full test suite on the merge result, not only on each branch, often through a merge queue. They keep pull requests small, merge main into long branches regularly, and agree who resolves a conflict: usually the author of the later change.

## Interview angles

- "When does a merge create a merge commit?" When both branches have new commits; a fast-forward only moves the label, unless `--no-ff` is given.
- "How do you resolve a conflict?" Understand both changes, edit to the intended result, remove markers, `git add`, `git commit` or `git merge --continue`, then test.
- "What does `git merge --abort` do?" Restores the state from before the merge began.
- "What is the difference between `-X theirs` and `-s ours`?" `-X theirs` merges normally and prefers the other side only where lines conflict; `-s ours` keeps the current branch's tree entirely and discards the other's changes while still recording the merge.
- "How would you reduce conflicts on a team?" Short branches, frequent integration, formatters, clear ownership, and no hand editing of generated files.
