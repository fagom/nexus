## Decisions and trade-offs

- **Component or end to end:** both; component scores say where to fix.
- **Human labels or a model judge,** calibrated against humans.
- **Synthetic questions** are cheap and easier than real ones.

## How it fails

Questions generated from chunks make retrieval look excellent. A judge rewards fluent unsupported answers. No unanswerable questions, so refusal is never tested. The set ages as documents change.

## In production

Keep a versioned set with real queries, expected sources and unanswerable cases. Gate releases on it, sample live traffic for review, and turn complaints into cases. Re-check expected sources when the corpus changes.
