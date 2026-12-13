## The problem: concurrent edits without a referee

In a collaborative editor, a shared whiteboard or an offline-first app, several replicas change the same data **at the same time, without talking to each other**: two people typing in one paragraph, a phone editing a note on a plane while the laptop edits it too. When they reconnect, their states must merge, and every replica must end up **identical**, without losing anyone's intent and without a central server deciding in real time.

**CRDTs** (Conflict-free Replicated Data Types) are data structures designed so that merging always works: replicas can apply updates in any order, any number of times, and still **converge** to the same state. This property is called *strong eventual consistency*.

## The core idea

There are two styles:

- **State-based (CvRDT)**: replicas periodically send their whole state (or deltas), and merge with a function that is **commutative, associative and idempotent**, mathematically a *join* on a semilattice. Order and duplicates don't matter.
- **Operation-based (CmRDT)**: replicas broadcast operations; concurrent operations are designed to **commute**. This needs reliable, causally ordered delivery of each operation exactly once (or idempotent ops).

## Classic CRDTs

**G-Counter (grow-only counter).** Each replica keeps its own count in a map `{A: 5, B: 3}` and only increments its own entry. Merge = element-wise max. Value = sum. Concurrent increments on A and B both survive, which a single shared integer can't guarantee.

**PN-Counter.** Two G-counters, one for increments and one for decrements. Value = P − N. Useful for likes, inventory deltas and view counts.

**LWW-Register.** A single value with a timestamp; merge keeps the larger timestamp (with a tie-breaker). It's simple but loses one of two concurrent writes, which is fine for "user's current status", not for text.

**MV-Register (multi-value).** Keeps all concurrent values (detected with version vectors) and lets the application or user resolve them.

**OR-Set (observed-remove set).** Each add is tagged with a unique id; a remove deletes only the tags it has **observed**. So if A removes "milk" while B concurrently re-adds it, B's new tag survives and "milk" stays in the set, matching the intuition "add wins over a concurrent remove".

**Sequence CRDTs (RGA, Logoot, YATA, Fugue…)** for text and lists. Each character gets a **unique, stable identifier** with an ordering relation, instead of an integer index that shifts when others insert. Insertions are placed relative to neighbouring identifiers; deletions leave **tombstones** (or are garbage-collected later). Concurrent inserts at the same spot are ordered deterministically, so all replicas agree on the final text.

## CRDTs vs Operational Transformation

Google Docs-style editors historically used **Operational Transformation (OT)**: a central server transforms each incoming operation against concurrent ones (if Alice inserted 3 characters before position 10, shift Bob's insert at 10 to 13). OT works well with a server, but its correctness is notoriously hard to get right, and it relies on that central ordering.

CRDTs need no central transformer: peers can sync directly or offline for days. They pay with **metadata overhead** (identifiers per character, tombstones), which modern libraries (Yjs, Automerge) have reduced dramatically through compact encodings. Many production collaboration products now use CRDT libraries, often still with a server as relay, persistence and access control.

## What CRDTs don't solve

- **Semantic conflicts**: two people "correctly" merge into a sentence that no longer makes sense, or a merged state violates a business rule (two people both book the last seat). CRDTs guarantee convergence, not correctness of invariants. Invariants like "stock ≥ 0" need coordination.
- **Metadata growth**: tombstones and history need compaction, which requires knowing that all replicas have seen the deletes.
- **Authorisation and validation**: a malicious peer can send valid-looking operations; servers still validate.

## Worked example: a collaborative whiteboard

- Document = a map of shapes (OR-Map), each shape having LWW registers for position, colour and text, and a sequence CRDT for its text label.
- Clients apply edits locally (zero-latency UI) and send compact updates over WebSocket to a relay server, which broadcasts them to other clients in the room and persists them, compacting into periodic snapshots.
- Offline clients queue updates and sync on reconnect. Two people dragging the same shape converge to the later drag (LWW); two people typing in the same label both keep their text, interleaved deterministically.
- A 50-person session with ~20 updates per second per active user means ~1,000 small messages/s per room, so fan-out happens on the relay, not peer-to-peer.

## What interviewers probe

- **Senior:** recognise when concurrent offline edits need automatic merging; explain a G-counter or OR-set and LWW's trade-off.
- **Staff:** CRDT vs OT for a collaborative product, sequence CRDTs and metadata costs, the server's remaining roles (relay, persistence, auth, compaction), and which invariants still need coordination.
