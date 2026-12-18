## What a shallow clone really is

A shallow repository has a `.git/shallow` file listing the commits whose parents were deliberately omitted. History walks stop at them, treating them as roots. This keeps the object store small, but breaks assumptions: merge-base computations may fail or give wrong answers across the boundary, a push from a shallow clone can be rejected by older servers, and tools that assume complete history (changelog generators, `git describe` against old tags, license scanners) can misbehave. `--depth` also implies `--single-branch` unless `--no-single-branch` is given. CI systems commonly default to depth 1 to be fast, so jobs that need history (versioning from tags, diffs against the merge base) must deepen explicitly, with `--unshallow` or a fetch depth of zero.

## Partial clone and the promisor model

A partial clone records a **promisor remote** and a filter specification in the repository configuration. Objects that the filter excluded are known to exist remotely ("promised"), and when a command needs one, Git fetches it individually or in a batch, which is why `git blame`, `git log -p` and `git checkout` of an old commit can pause and need network access. Filters include `blob:none` (no file contents until needed), `blob:limit=<size>` (leave out big files), `tree:<depth>` (limit trees) and `sparse:oid`. Servers must support it (the `uploadpack.allowFilter` setting), and modern hosting platforms do. Combined with sparse checkout and the commit-graph, partial clones are how very large monorepos made clones that finish in under a minute feasible.

## Sparse checkout internals

Sparse checkout sets the `skip-worktree` bit on index entries outside the sparse set, so Git does not expect those files on disk and does not report them as deleted. **Cone mode** (the default for `git sparse-checkout set` since Git 2.37 or so) restricts patterns to directories, which allows a fast prefix-based matching algorithm and a **sparse index** that collapses whole excluded directories into single entries, making index operations proportional to the size of the checkout instead of the whole repository. Non-cone mode accepts gitignore-style patterns and is slower and more error-prone. Tools must understand sparse indexes, and some commands expand the index to full size, losing the benefit.

## Performance features for big repositories

The **commit-graph** file precomputes parents, dates and generation numbers so graph queries skip object parsing, and the **multi-pack index** lets many packs behave like one. **Reachability bitmaps** speed up server-side clone and fetch computation. A **file-system monitor** (`core.fsmonitor`, using the operating system's change notifications) lets `git status` examine only files changed since the last check, and the **untracked cache** avoids rescanning directories. `git maintenance` schedules prefetching, loose-object packing and commit-graph refreshes in the background, and **Scalar** applies the recommended set (partial clone, sparse checkout, maintenance, fsmonitor) in one command. For monorepos, further wins come from build systems that cache by content hash and test selection that uses the changed paths.

## Secret removal and the object model

History rewriting tools walk every commit, apply a filter to its tree, and write new commits with new hashes, so a secret must be removed from **every** commit that contains it, on every ref: branches, tags, notes and stashes. Replacing a string in file contents (`--replace-text`) is safer than deleting a file when later commits depend on it. After a rewrite, the old objects persist as unreachable garbage and as reachable-through-backup until backups, reflogs and packed objects are cleared and `git gc --prune=now --aggressive` runs; `filter-repo` does this by operating on a fresh clone and expiring the reflog automatically, which is why it prefers a fresh clone and refuses to run on a repository that has remotes configured unless forced. Packed objects can also hold the secret in a delta chain, so re-packing matters.

## Beyond the local copy

Public hosting adds copies you cannot reach: forks and their network, pull request refs (`refs/pull/*/head` and `merge`), cached commit views accessible by SHA even when no branch contains them, mirrors, search indexes and archives. Platforms offer sensitive-data removal procedures, and secret-scanning partnerships notify token issuers automatically so that exposed credentials are revoked quickly. A good organisational posture combines prevention (scanners, push protection, short-lived credentials, workload identity instead of static keys), detection (scanning full history and every branch, monitoring provider audit logs) and response (a rehearsed rotate-first runbook). Treat any credential that has touched a shared remote as burned, whatever you do to history afterwards.

## Decisions and trade-offs

Shallow clones are fastest but lose history; partial clones keep history and fetch data on demand but need network access; sparse checkout trims the working folder. For secrets, rotating is quick and certain, while rewriting history is slow, disruptive and never complete, so do the first immediately and the second only when worth it.

## How it fails

Large repositories fail by slowness: huge clones, slow status, bloated history from committed binaries. Secret handling fails when people delete the file and stop, rewrite history before rotating, forget backup refs and reflogs, or leave teammates' clones and platform caches holding the secret.

## In production

Organisations enable secret scanning and push protection, scan whole history, use short-lived credentials and a secrets manager, keep big files in LFS or an artifact store, run `git maintenance`, and rehearse a rotate-first incident runbook.

## Interview angles

- "A teammate pushed an API key. What do you do?" Rotate or revoke it immediately, check the audit logs, then optionally rewrite history with `git filter-repo`, force-push, have everyone re-clone, ask the host to purge caches, and add prevention.
- "Why isn't deleting the file enough?" The commit that added it is still in history and fetchable; deletion only adds a new snapshot.
- "How do you work with a huge repository?" Partial clone (`--filter=blob:none`), sparse checkout for the folders you need, shallow clones for CI, `git maintenance`, fsmonitor, and LFS for big binaries.
- "Shallow versus partial clone?" Shallow truncates history; partial keeps history but defers file contents (and optionally trees) until needed.
- "What does `git filter-repo` do that `filter-branch` does not?" It is fast, safe by default, prunes empty commits, and cleans backups and reflogs; `filter-branch` is slow, leaves `refs/original`, and is discouraged.
