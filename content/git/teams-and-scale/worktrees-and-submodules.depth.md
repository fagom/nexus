## How linked worktrees are stored

The repository's `.git` directory holds `worktrees/<name>/` for each linked worktree, containing that worktree's own `HEAD`, `index`, `commondir` (a pointer back to the shared directory) and `gitdir` (the path to the worktree's `.git` file). In the linked folder, `.git` is a file with the line `gitdir: <path>/.git/worktrees/<name>`. Objects, refs (other than HEAD), configuration and hooks are shared through the common directory. Per-worktree state (HEAD, index, `MERGE_HEAD`, rebase state, bisect state) is separate, which is why a rebase can be running in one worktree while you work in another. Some refs are per-worktree, such as `refs/bisect/*` and `refs/worktree/*`, and `extensions.worktreeConfig` allows per-worktree configuration. Because several worktrees share one object store, `git gc` and `git prune` consider every worktree's HEAD and index when deciding what is reachable.

## Worktrees in automation

Scripts and automated agents benefit from isolation: `git worktree add --detach /tmp/job-123 <sha>` gives a clean checkout of an exact commit in seconds without cloning, and `git worktree remove --force` discards it. CI systems use the same trick to check out several commits of a large repository without re-downloading history. With sparse checkout and partial clone, a worktree can be small even for a huge repository. The limits: concurrent operations that take the repository's locks can still contend, and some operations (such as `git gc` running while others write) need care in heavily parallel use.

## Gitlinks, .gitmodules and the submodule config

A submodule involves three places: the **gitlink** entry (mode 160000) in the parent's tree, the **.gitmodules** file in the working tree (path, url, optional branch, update strategy, `shallow`), and the **local configuration** under `submodule.<name>.url`, written by `git submodule init`. The split is deliberate: `.gitmodules` is versioned and shared, while the local config lets a developer override a URL (for example to use a mirror) without changing the project. The submodule's own repository data lives in `.git/modules/<name>` of the parent, with the folder at the path holding a `.git` file that points to it, so removing the folder does not destroy the submodule's history. `git submodule update` checks out the recorded commit, in a detached HEAD by default; `--merge` and `--rebase` strategies integrate with the submodule's local branch instead.

## Security and submodules

Submodule URLs come from the repository you clone, so a malicious repository could point at a hostile server, use the `file` or `ext` transport to read local data, or exploit path tricks. Git has therefore tightened defaults over time: the `file` transport is blocked for submodules unless `protocol.file.allow` permits it (the reason the lab commands carry `-c protocol.file.allow=always`), and several path-handling vulnerabilities in submodule names and symlinks were fixed. Treat `--recurse-submodules` on untrusted repositories with the same caution as running its build scripts, review changes to `.gitmodules` in pull requests, and prefer `https` or `ssh` URLs to known hosts.

## Alternatives and when each wins

**Package managers** version published artifacts with semantic version ranges and lock files, resolve transitive dependencies, and are almost always better for libraries. **git subtree** (and `git subtree split`) copies another repository's content into a subdirectory, preserving history if you choose, with no initialisation step for users; its costs are bigger repositories and less clear separation. **Monorepos** remove the cross-repository coordination problem by putting the code in one history, with tooling to build only what changed. **Vendoring** (copying files with a script that records the upstream commit) trades update effort for simplicity. **Meta-tools** such as Google's `repo` or `west` manage many repositories declared in a manifest, popular in Android and embedded projects. Submodules remain the built-in way to pin an exact upstream commit with full history when the other project is independent.

## Decisions and trade-offs

Worktrees give parallel branches with no stash, using more disk and some tooling confusion. Submodules pin an exact version of another repository with full history, but add a second thing to clone, update and push. Package managers or a monorepo are often simpler when they fit.

## How it fails

Typical failures: cloning without `--recurse-submodules`, a parent that points at a submodule commit nobody pushed, edits in a detached HEAD that get lost, stale worktree entries after deleting a folder, and absolute local URLs in `.gitmodules`.

## In production

Teams document the clone command, set `submodule.recurse`, push the submodule before the parent, let a bot bump pinned versions in small reviewed pull requests, and use worktrees for hotfixes, reviews and parallel automated jobs.

## Interview angles

- "What is a Git worktree and why use one?" An additional working folder attached to the same repository, each with its own checked-out branch; use it to work on two branches at once without stash or a second clone.
- "What does a submodule actually store?" A gitlink entry: an exact commit hash of another repository at a path, plus the URL in `.gitmodules`; not the files.
- "How do you update a submodule?" `git submodule update --remote`, review with `git diff --submodule`, then commit the new pointer in the parent.
- "What goes wrong with submodules?" Not initialising them after cloning, pushing a parent that points to an unpushed submodule commit, detached-HEAD edits, and merge conflicts on the pointer.
- "Submodule or package manager?" Package manager when the dependency is published and versioned; submodule when you need an exact commit of an independent repository with its history.
