## Remotes

A **remote** is a named URL of another copy of the repository. `git clone <url>` copies it and names it `origin`. Everything works offline; Git touches the network only for `clone`, `fetch`, `pull` and `push`.

## Tracking branches

`origin/main` is a **remote-tracking branch**: Git's memory of where `main` was on the remote the last time you looked. `git fetch` updates it. Your own `main` can be **ahead** (commits not pushed), **behind** (commits you have not pulled) or both.

## Integrating

`git pull` is `git fetch` followed by merging (or rebasing, with `--rebase`) `origin/main` into your branch. `git pull --ff-only` refuses to create a merge commit, which is a safe default.
