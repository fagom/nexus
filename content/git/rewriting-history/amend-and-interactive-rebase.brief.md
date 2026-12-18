### What this is about
Commits cannot change, but you can replace recent ones with better ones before anyone else has them. You practise amend and interactive rebase: adding to the last commit, combining commits, and reordering and dropping them.

### What you need to know
- `git commit --amend --no-edit` adds staged changes to the last commit and keeps its message.
- `git reset --soft HEAD~n` followed by one `git commit` squashes the last `n` commits.
- In `rebase -i` the todo list is oldest first; `fixup` folds a commit into the one above, `drop` removes it, and reordering lines reorders commits.
- In the lab, `repo.rebase_interactive(base, edit)` gives `edit` the todo lines and takes back your list.

### What you'll do
Run the cells to see a messy history and tidy part of it. Then do the tasks: amend the last commit, squash several commits into one, reorder and drop commits, and fold a fix into an older commit.

## Task 1
Write `fix_last_commit(repo, path, text)`. Write `text` to the file `path` and add it to the **last commit**, without creating a new commit and without changing its message.

## Task 2
Write `squash_last(repo, n, message)`. Combine the last `n` commits into **one** commit with `message`. All their changes must be kept, and the commits before them must not change.

## Task 3
Write `tidy(repo)`. The last four commits are, oldest first, `wip`, `add dosa`, `debug print` and `add idli`. Make the history read, oldest first, `add idli`, `add dosa`, with `wip` and `debug print` removed. The files of the commits you keep must remain.

## Task 4
Write `fix_older_commit(repo, rev, path, text)`. Write `text` to `path` and fold it into the **older** commit `rev`, so that every commit keeps its message, no `fixup!` commit is left, and the file is part of commit `rev`.
