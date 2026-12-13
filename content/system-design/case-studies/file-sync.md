## 1. Requirements

**Functional**

- Users store files in a folder that stays in sync across their devices (desktop, mobile, web).
- Edits on one device appear on others; offline edits sync when back online.
- Sharing folders with other users; version history and restore.

**Non-functional**

- 50M users, 10M daily active; average 500 files changed per user per month; files from bytes to many GB.
- Durability is paramount — never lose a file.
- Efficient: don't re-upload a whole 2 GB file when a few bytes change; don't store the same content twice.
- Sync latency: a few seconds for small changes.

## 2. Estimates

- Storage: 50M users × average 20 GB used ≈ **1 EB** logical; deduplication and compression reduce physical storage considerably.
- Changes: 10M DAU × ~20 file changes/day = 200M changes/day ≈ **2,300 changes/s**, peaks ~10k/s.
- Metadata: billions of file entries (path, versions, block lists) → a large, sharded metadata store — this, not blob storage, is usually the hardest part.

## 3. Key idea: split files into blocks

Each file is split into **blocks** (chunks), e.g. 4 MB fixed-size, or **content-defined chunking** (boundaries chosen by a rolling hash over content, so inserting bytes early in a file shifts only nearby chunk boundaries). Each block is identified by its **hash** (SHA-256).

- A file version = an ordered list of block hashes.
- **Delta sync**: when a file changes, the client recomputes block hashes and uploads only blocks the server doesn't already have.
- **Deduplication**: identical blocks (across versions, files and even users) are stored once — the block store is content-addressed.
- Resumable uploads naturally happen block by block.

(Cross-user dedup has a privacy caveat: it can reveal whether a given file already exists in the system; mitigate by scoping dedup or using careful protocols.)

## 4. Components

1. **Desktop/mobile client**: watches the local filesystem, chunks and hashes changed files, maintains a local database of the sync state, uploads/downloads blocks, applies remote changes.
2. **Block service**: stores blocks in object storage keyed by hash; `has_blocks([hashes])` → which are missing; upload/download via pre-signed URLs.
3. **Metadata service**: the source of truth for the namespace — files, folders, versions, block lists, sharing permissions. Strongly consistent per namespace (a user's or shared folder's tree).
4. **Notification service**: tells online clients that a namespace changed (long polling or WebSocket), so they fetch changes promptly instead of polling constantly.

## 5. The sync protocol

**Upload a change:**

1. Client chunks the changed file and asks the block service which hashes are missing.
2. Uploads missing blocks.
3. Commits a new version to the metadata service: `commit(namespace, path, parent_version, block_list)`.
4. The metadata service appends to the namespace's **journal** (an ordered log of changes with a monotonically increasing cursor) and notifies other clients.

**Download changes:**

1. Notified client calls `list_changes(namespace, cursor)` → entries since its last cursor.
2. For each changed file, it downloads missing blocks and reassembles the file locally (atomically, via a temp file and rename).

The cursor-based journal makes sync **resumable and idempotent**: a client offline for a week replays changes since its cursor.

## 6. Conflicts

Two devices edit the same file offline. Both commits reference the same `parent_version`; the metadata service accepts the first and rejects the second (optimistic concurrency). The losing client keeps both: it saves its version as a **conflicted copy** ("report (Alice's laptop conflicted copy).docx") and syncs that. No data is lost, and the user resolves it. Automatic merging is only attempted for specific formats; general files can't be merged safely.

Moves and renames are metadata-only operations — no block transfer. Deletions go to a trash with retention; versions are kept for restore (e.g. 30–180 days).

## 7. Metadata storage at scale

- Partition by **namespace** (user root or shared folder): a namespace's tree and journal live on one shard, enabling transactional commits within it.
- Store files as rows with (namespace_id, path or file_id, latest_version, block_list ref); versions table; journal table per namespace.
- Huge shared namespaces (an organisation's shared drive) can become hot; split by sub-tree or use per-file concurrency with careful journal design.
- Heavy caching of directory listings; clients keep a full local copy of their metadata anyway.

## 8. Durability and security

- Blocks are erasure-coded/replicated across zones by the object store; metadata databases replicated synchronously with backups and point-in-time recovery.
- A block is referenced only after it's durably stored; garbage collection of unreferenced blocks happens later and conservatively (reference counting or mark-and-sweep with grace periods).
- Encryption in transit and at rest; per-user/namespace keys; permissions enforced on every metadata and block access (a block hash alone must not grant access).

## 9. Staff-level considerations

- Bandwidth and client CPU efficiency (chunking cost, battery on mobile), LAN sync between devices on the same network.
- Selective sync and on-demand files (placeholders downloaded when opened).
- Ransomware: mass encryption by malware looks like legitimate edits — detect unusual change rates and offer bulk restore to a point in time.
- Cost: storage dominates — dedup, compression, tiering cold blocks.

## In production

Dropbox rewrote its desktop sync engine in Rust, giving files and folders unique ids so that a move is one atomic operation rather than a delete plus an add, and making the core deterministic so that failures can be reproduced in randomised simulation tests. See [Rewriting the heart of our sync engine](https://dropbox.tech/infrastructure/rewriting-the-heart-of-our-sync-engine).

## API and data model

```
POST /blocks/check {hashes[]} → missing[]        PUT /blocks/{hash}
POST /commit {file_id, parent_revision, blocklist[]} → revision | conflict
GET  /changes?cursor=…                           long-poll for new changes
file(file_id, parent_id, name, revision)         revision(file_id, n, blocklist)
journal(namespace_id, seq, file_id, change)
```

## Deep dive: the commit

A client uploads missing blocks first, then commits a new block list **naming the revision it edited**. If that is no longer current, the server rejects it and the client keeps both versions. Blocks are immutable and content-addressed, so a retry is harmless and nothing visible changes until the commit.

## Deep dive: the change journal

Each shared namespace has an ordered journal. A client stores a cursor and asks for changes after it, which covers offline periods and new devices with one mechanism. Very old cursors trigger a full listing instead.

## Deep dive: deduplication and its risk

Identical blocks are stored once. Across users, "does this hash exist?" can reveal that someone else has a particular file, so deduplicate within an account or require proof of possession.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Crash mid-upload | orphan blocks | garbage-collect unreferenced blocks later |
| Mass local delete | propagates everywhere | version history, confirm large deletes |
| Notification lost | stale device | periodic polling as backstop |
| Metadata shard down | commits fail | replicas; clients queue changes |

## Rollout and cost

Sync bugs destroy data, so ship clients gradually with a kill switch and compare local and server state checksums. Cost is block storage: erasure coding and colder tiers for old revisions.

## Debugging a lost file

This is the failure users never forgive. Keep every version and every deletion marker for a retention period, record which device made each change and against which base version, and make restoring easy. Investigations then show whether a conflict created a copy, a client misread its local state after a crash and reported deletions, or a user removed the file elsewhere. Protect against the middle case on the client: if a large share of files appears deleted at once, stop and ask before propagating, and apply the same check on the server.

The client is where most bugs live: file watchers miss events, some applications save by renaming, and names differ in case between operating systems. Periodically rescan and compare hashes so that missed events heal themselves.

## Integrity and cost

Verify chunk hashes on upload and periodically in storage. Deduplicating by content hash saves space and raises a privacy question, since a client can learn whether some content already exists; limit deduplication to one account or organisation, or require proof of possession. Move old versions to colder storage, and count references carefully before deleting a chunk, because a race between a new reference and garbage collection destroys data. Mark first, wait, then delete.

## Harder follow-ups, answered

**Sync a 10 GB file with one small edit.** Content-defined chunking means only changed chunks move.

## The two-minute answer

"Files are chunked and content-addressed; a metadata service records versions per namespace, clients upload only missing chunks and are notified of changes, and conflicts keep both copies."

## Follow-up questions

**Why split into blocks?** Upload only what changed, resume transfers and deduplicate.

**Insert a byte at the start of a file?** Fixed blocks all shift; content-defined boundaries keep most unchanged.

## What interviewers look for

- **Mid level:** upload to blob storage, metadata DB, clients sync changes.
- **Senior:** block-level chunking with hashes, delta sync and dedup, metadata journal with cursors, notifications, conflict handling with conflicted copies, versioning.
- **Staff:** content-defined chunking, metadata sharding by namespace and hot namespaces, garbage collection safety, ransomware recovery, privacy of dedup, cost levers.
