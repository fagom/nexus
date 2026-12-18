### What this is about
Two ways of dealing with more than one checkout. A worktree gives one repository several working folders, each on its own branch. A submodule embeds another repository at an exact, pinned commit, which you move forward deliberately with a commit.

### What you need to know
- `git worktree add -b <branch> <path>` makes a new branch in a new folder; a branch can be checked out in only one worktree.
- `git submodule add <url> <path>` stages `.gitmodules` and a gitlink (mode `160000`) naming one commit.
- In this sandbox, local-path submodules need `-c protocol.file.allow=always` placed before `submodule`.
- `git submodule update --remote <path>` moves the submodule forward; the parent then needs `git add <path>` and a commit.

### What you'll do
Run the cell to create a worktree and see Git refuse a second checkout of the same branch. Then do the tasks: add a worktree, add a submodule, and move a submodule forward and commit the new pointer.

## Task 1
Write `add_worktree(repo, branch, name)`. Create a **new** branch `branch` in a **new worktree** folder called `name` next to the repository's folder, and return the folder's path.

## Task 2
Write `add_submodule(repo, url, path)`. Add the repository at `url` as a submodule at `path` and commit it with the message `Add submodule <path>`.

## Task 3
Write `bump_submodule(repo, path)`. The repository the submodule came from has new commits. Update the submodule at `path` to the newest commit of its remote branch, and commit the new pointer with the message `Update <path>`.
