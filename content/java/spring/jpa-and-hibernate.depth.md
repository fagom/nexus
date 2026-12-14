## Going deeper

Entities pass through transient, managed, detached and removed states; only managed ones are tracked. Flush happens before commit and before queries that could be affected, so an error can surface on an unrelated line. Bulk `@Modifying` queries bypass the persistence context and leave stale objects unless it is cleared. `@Version` adds optimistic locking. Join fetching two collections at once multiplies rows, and paginating a collection fetch may be done in memory.

## Harder questions, answered

**How do you insert a hundred thousand rows?** JDBC batching with periodic flush and clear, or plain SQL; identity-generated keys prevent Hibernate from batching inserts.

**Entity or projection for reads?** Projections for screens: fewer columns, no tracking and no lazy surprises.
