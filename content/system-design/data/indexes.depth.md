## Decisions and trade-offs

- **Every index costs on writes** and storage; add them for queries that exist, and drop unused ones.
- **Composite column order:** equality columns first, then the range or sort column.
- **Covering index:** avoids visiting the table and grows the index.

## How it fails

A query ignores the index because a function wraps the column, the types differ or the planner judges the condition unselective. Building an index on a large table blocks writes unless done concurrently. Performance is fine until statistics go stale or data distribution shifts and the plan changes overnight. Too many indexes slow a write-heavy table to a crawl.

## In production

Capture slow queries and read their plans against production-sized data, since plans on a small database mislead. Create indexes online, in a migration that can be retried. Monitor index size, usage and bloat. Include pagination that uses the index (`WHERE (created, id) < (?, ?)`) rather than large offsets, which read and discard every skipped row.
