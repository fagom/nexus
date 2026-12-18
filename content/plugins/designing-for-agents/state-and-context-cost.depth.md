## Budgeting context like any shared resource

Context is a finite, shared resource, and every enabled plugin draws on it. The tragedy-of-the-commons dynamic is real: each author's descriptions are individually small, and together they crowd the window and dilute the model's attention. The author's job is to be a good citizen: measure the standing cost, keep it flat or falling across releases, put capabilities that most users will not need behind an opt-in, and delete components that nobody invokes. Report the cost in release notes when it changes, the way you would report a dependency size.

## State is a cache, and caches lie

Anything stored in the data directory can be stale, corrupt, missing or from a different version. Design the plugin so that losing the directory costs time but not correctness: recompute from sources of truth, tolerate absence, validate on read. Where the state is a user-visible preference, prefer an option declared in the manifest, which the product stores and displays properly. Where it is derived, treat it as disposable. This framing avoids a whole family of bugs in which a stale cache is trusted over reality.

## Consistency under concurrency

Multiple sessions, subagents and hooks can touch the same files. Atomic rename gives you torn-write safety. For read-modify-write cycles you also need a strategy: a lock file with a timeout, append-only logs that are folded on read, per-key files so unrelated updates do not collide, or an embedded database that provides transactions. Choose the lightest that meets the correctness requirement, and document what happens under a race, since silently losing an increment may be acceptable for a usage counter and unacceptable for a pending task list.

## Schema evolution

Treat stored state as a database schema. Version it, migrate it forward in small steps, refuse data from the future, test every historical fixture, and make migrations idempotent. Prefer additive changes (new optional fields with defaults) to renames and removals, since they let old and new code coexist during a rollback. When a breaking change is unavoidable, ship a release that reads both formats before the release that writes only the new one.

## Observability for plugin state

State bugs are hard to see because they surface far from their cause. Give your hooks a small debug log in the data directory, written only when an environment variable asks for it, recording which state file was read, which migration ran and why a default was used. When a user reports odd behaviour, a three-line log answers most questions. Keep the log bounded in size so it cannot fill a disk, and never write secrets or conversation content to it.

## Cleaning up

State accumulates. Decide what expires: caches older than a set age, entries for repositories that no longer exist, logs past a size. Run cleanup lazily when the state is touched rather than on a timer, and make it safe to interrupt. Document how a user can clear the data directory, because that is the first thing support will ask them to try.

## Decisions and trade-offs

Persist or recompute: persistence saves time and invites staleness. One file or many: one is simple, many avoid contention. JSON or a database: JSON is transparent and dependency-free, a database handles concurrency and size. Aggressive trimming of descriptions saves tokens and can hurt routing, so measure both.

## How it fails

State fails when written under the plugin root, when read without defensive handling, when written non-atomically, when shared defaults are mutated, when formats change without a version, when a downgrade meets newer data, when concurrent writers overwrite each other and when secrets are stored in plain files. Context cost fails by creeping upward release after release until users disable the plugin.

## In production

Teams track the standing token cost of each plugin in CI and fail the build on large jumps, keep migration fixtures, test hooks with the data directory deleted, log state errors to a file in the data directory for debugging, and document what is stored and how to clear it.

## Interview angles

- "What does an enabled plugin cost?" The names and descriptions of its components, on every turn, plus tool descriptions from its servers.
- "Where should a plugin store state?" In the persistent data directory, treated as a rebuildable cache.
- "How do you write a file safely?" To a temporary file in the same directory, then rename.
- "How do you evolve stored data?" Version it, migrate in small steps on read, refuse newer versions, and test fixtures for each version.
- "Why return a copy of the default?" A shared mutable default leaks changes between callers.
