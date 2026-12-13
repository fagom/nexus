## Questions to ask first

How many people edit one document at once, is offline editing required, what kinds of content exist, and how much history must be recoverable?

## Requirements

"Design Google Docs" or "design Figma's multiplayer". The core question: many people edit the same thing at once, everyone must end up with the same result, and typing must feel instant.

**Functional:** concurrent editing; live cursors and presence; offline edits that sync later; history and undo; permissions.

**Non-functional:** local edits apply immediately; others see them within a few hundred milliseconds; replicas **converge**; no acknowledged edit is lost.

## Numbers

A document rarely has more than a few hundred simultaneous editors. 10M concurrently open documents with 2 editors each is 20M connections; at 2 operations a second per active editor, tens of millions of operations a second across the fleet, but **only a few hundred per document**. So one process can own a document, and the system scales by number of documents.

## API and data model

```
WS  /docs/{id}/connect?since=<version>
  client → {op, base_version, client_op_id}
  server → {op, version, author} | {ack, client_op_id, version} | {presence}
snapshots(doc_id, version, blob)        ops(doc_id, version, op, author, at)
```

## Architecture

A gateway routes each connection to the **session server** that owns the document. That server holds the document in memory, orders operations, appends them to an operation log and broadcasts. Snapshots are written periodically so loading doesn't replay years of history.

## Deep dive 1: why naive merging fails

The text is `CAT`. Ana inserts `H` at position 1; Bo, concurrently, deletes position 2 (`T`). Applied as written on Ana's copy, Bo's "delete position 2" now removes `A`. Positions shift under you.

## Deep dive 2: operational transformation

The server assigns a global order. An operation made against an old version is **transformed** against those that happened meanwhile: Bo's delete becomes "delete position 3". Each client keeps unacknowledged operations and transforms incoming ones against them.

OT keeps documents compact and relies on a central server. The transform rules grow with every operation type and are notoriously easy to get wrong.

## Deep dive 3: CRDTs

Give every character a permanent identifier and describe edits relative to identifiers: "insert H after id 7", "delete id 9". Concurrent operations then commute. No server order is required, so offline and peer-to-peer work naturally.

The price is metadata per element and **tombstones** for deleted items, which need compaction. Good libraries make this much cheaper than early designs, but it is not free.

## Deep dive 4: the pragmatic middle

If there is a server, you can use it. Figma describes a design that is neither OT nor a strict CRDT: the server is the authority, conflicts are **last writer wins per property per object**, child order uses **fractional indexing** (a position between two neighbours), and clients show their own unacknowledged change rather than letting an older server value flicker over it. For structured objects this is far simpler than text merging.

State which data model you have; it decides the algorithm.

## A request end to end

1. Ana types; her editor applies it instantly and queues the operation with the version it was based on.
2. The session server receives it, checks permission, transforms or merges it, assigns the next version and **appends to the log**.
3. Only then does it acknowledge Ana and broadcast to others.
4. Bo's client applies it, adjusting its own pending operations.

Cursors and selections are **ephemeral**: broadcast, never logged, sent at a capped rate.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Session server dies | editors disconnect | new owner loads snapshot plus log tail |
| Two owners | divergent histories | lease with fencing on log appends |
| Client offline for days | large merge | accept and merge, or show a conflict copy |
| Operation log grows | slow open | snapshot and compact |
| Buggy transform | corrupted document | version history, checksums between peers |

Clients resend unacknowledged operations with the same id after reconnecting, so retries don't duplicate text.

## Rollout, operations and cost

Change the merge logic very carefully: run it in shadow on recorded operation streams and compare results. Watch acknowledgement latency, divergence checks, document load time and memory per open document. Cost is memory for open documents and storage of history; unload idle documents and compact old operations.

## Going deeper: ordering, undo and large documents

**Rich text** is harder than plain text: formatting ranges, lists and tables interact with concurrent inserts. Decide what happens when one person bolds a range while another types inside it, and test it; users judge the editor by these cases.

**Offline** sessions can return with thousands of operations. Merge them in batches off the request path, and if the result would be surprising, offer a copy with the offline changes rather than interleaving them silently.

**Large documents** should load progressively: split into blocks, each with its own version, and subscribe only to the visible ones. Block-level ownership also lets a very large document be served by more than one process, at the cost of coordinating moves between blocks.

## Permissions, comments and suggestions

Comments and suggestions anchor to content, so their anchors must move with edits: store them against stable identifiers, not offsets. A suggestion is an operation held pending until accepted.

## Capacity

A session server with 32 GB holding 200 KB per open document serves on the order of 100,000 documents, so 10M open documents needs about 100 servers plus headroom. Rebalancing moves ownership by releasing the lease after a snapshot, and clients reconnect.

## Debugging divergence

The worst bug is two users seeing different documents and never converging. Detect it: have clients periodically send a checksum of their state at a given version, and compare it with the server's. On mismatch, log the operation history around that version and force the client to reload. Because operations are recorded, the divergence can be replayed in a test until the transform or merge function is fixed.

Test with randomness. Generate concurrent edits from several simulated clients with random delays and reorderings, apply them, and assert that all replicas end identical and that no insertion vanished. Convergence bugs hide in rare orderings that hand-written tests never produce.

## Offline and reconnect

A laptop that was offline for a day returns with hundreds of edits made against an old version. With operational transformation the server transforms them against everything that happened since, which needs the history retained that far back; decide how far, and what happens beyond it. With a CRDT the client merges state, at the cost of metadata and tombstones that accumulate. Either way, preserve the user's work: if it cannot be merged cleanly, save it as a copy instead of discarding it.

The client must keep unsent operations durably, give each an id so that a retry is not applied twice, and show clearly what has been saved.

## Abuse and limits

Cap document size, paste size and concurrent editors, and rate-limit operations per client, or one script can exhaust the session server. Presence updates such as cursors are frequent and disposable, so send them on a separate, lossy path that is throttled first when the server is busy. Never let presence traffic delay document operations.

## Arguing OT against CRDT

With a central server, operational transformation gives compact operations and a single order, at the price of transform functions that are easy to get wrong. CRDTs work without a server and merge naturally offline, at the price of per-character identifiers and garbage collection. Libraries have made the overhead much smaller, so for a new product adopting a proven CRDT library is usually the pragmatic choice, while a server still handles permissions and persistence. Say which requirement decides it: true peer-to-peer or long offline editing pushes towards CRDTs.

## Harder follow-ups, answered

**How does undo work with several editors?** Undo should revert your own last change, not the latest change by anyone. Keep a per-user stack and transform the inverse operation against edits made since.

**The session server for a document dies.** Clients reconnect to a new owner, which rebuilds from the last snapshot plus the operation log; clients resend unacknowledged operations with their ids.

## The two-minute answer

"Each document has one owning session server holding recent state. Clients apply edits locally at once, send operations with a base version, and the server orders them, transforming against concurrent ones, persists to an operation log and broadcasts. Snapshots bound reload time. Presence travels on a separate lossy channel. Offline clients queue operations and merge on return; a CRDT is the alternative if peers must merge without a server. I detect divergence with checksums, fuzz the merge logic with random interleavings, enforce permissions on every operation and keep history for recovery. Failover reloads from snapshot and log, and clients resend unacknowledged operations by id."

## Follow-up questions

**Undo?** Undo *your own* last operation by issuing its inverse, transformed against what happened since; never rewind other people's work.

**Permissions revoked mid-session?** The server checks on every operation and drops the connection.

**Ten thousand viewers of one document?** Read-only viewers subscribe to a fan-out tier fed by the session server.

**Why not lock paragraphs?** Simple, and users hate it; offline makes it impossible.
