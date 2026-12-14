## Decisions and trade-offs

- **Start relational** unless a measured need says otherwise: joins, constraints and transactions are hard to rebuild in application code.
- **Model for queries:** key-value and wide-column stores are fast for the access paths designed in, and painful for new ones.
- **One store or several:** a second store for search or analytics fits each job better and must be kept in step.

## How it fails

A document model duplicates data, and the copies drift apart after a partial update. A partition key chosen for today's query creates a hot partition as one customer grows. "Schemaless" means the schema lives in code, where old records surprise new readers. A new question needs a full scan in production.

## In production

Ask how the data is backed up, and rehearse the restore. Check the consistency each read really gets by default. Plan schema changes that both old and new code can live with: add, backfill, switch, remove. Watch storage growth, slow queries and per-partition load. Managed services trade money for operational work, and on per-request pricing an inefficient query is directly visible on the bill.
