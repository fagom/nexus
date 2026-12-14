## Decisions and trade-offs

- **Operational transformation or CRDT:** the first is compact and needs a server to order; the second works offline and carries more metadata.
- **One server per document** simplifies ordering and limits very large sessions.
- **History granularity** for undo and audit against storage.

## In production

Persist operations before acknowledging, snapshot regularly and test that replaying history reproduces the document. Fuzz concurrent edits for convergence. Enforce permissions on every operation, including after access is revoked mid-session. Move a document's session cleanly during deploys so no keystroke is lost.
