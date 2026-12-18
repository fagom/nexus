## Worktrees

`git worktree add ../hotfix hotfix` creates a folder `../hotfix` with branch `hotfix` checked out. `git worktree list` shows them, and `git worktree remove ../hotfix` deletes the folder. One branch can be checked out in only one worktree at a time.

## Submodules

`git submodule add <url> vendor/lib` clones the repository into `vendor/lib`, writes `.gitmodules`, and stages a **gitlink** (mode `160000`) pointing at the exact commit. Clone with `--recurse-submodules` or run `git submodule update --init` afterwards.

## Updating

`git submodule update --remote` moves the submodule to the newest commit of its branch. The parent then shows `M vendor/lib`; `git add vendor/lib` and commit to record the new pointer.
