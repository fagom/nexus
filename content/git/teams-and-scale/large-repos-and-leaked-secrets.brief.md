### What this is about
Two problems that appear when a repository grows up. Big repositories need smaller checkouts: shallow, partial and sparse. And a committed secret needs the right order of response: revoke it first, then rewrite history and clean every leftover.

### What you need to know
- `git clone --depth N file://<path> <dir>` fetches only the newest `N` commits (plain local paths ignore `--depth`).
- `git sparse-checkout set <folder>` limits the working folder to that folder; the others stay in the repository.
- `git filter-branch --index-filter 'git rm --cached --ignore-unmatch -q <file>' -- --all` removes a file from every commit; set `FILTER_BRANCH_SQUELCH_WARNING=1` to hide the warning.
- The rewrite leaves backups under `refs/original`, reflog entries and unreachable objects. Remove them with `update-ref -d`, `reflog expire --expire=now --all` and `gc --prune=now`.

### What you'll do
Run the cell to build a small repository. Then do the tasks: make a shallow clone, scrub a file from history and clean up the leftovers, and limit a checkout to one folder.

## Task 1
Write `shallow_clone(origin, name, depth)`. Clone the repository `origin` (a `Repo`) into a sibling folder called `name` with only the newest `depth` commits of history, and return the new folder's path. Use a `file://` URL.

## Task 2
Write `scrub_file(repo, path)`. A file holding a secret was committed in the past. Remove `path` from **every** commit on every branch, keeping the other commits and their messages. Then remove what the rewrite leaves behind, so the old commits cannot be found any more: the `refs/original` backup, the reflogs and the unreferenced objects.

## Task 3
Write `only_folder(repo, folder)`. Limit the working folder to `folder`, so that other top-level folders disappear from disk but stay in the repository.
