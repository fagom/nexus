## JDBC

`JdbcClient` runs parameterised SQL and maps rows to records. Connections come from a pool (HikariCP), because opening one is expensive.

## Transactions

`@Transactional` begins before the method and commits after it, rolling back on unchecked exceptions. Propagation says what happens when one is already open. Isolation says which concurrent changes you can see; read committed is a common default and allows lost updates in read-then-write code.

Spring's documentation warns that in proxy mode self-invocation does not start a transaction, so the code appears to work until a rollback is tested.

## Decisions and trade-offs

- **Pool size:** bigger is not faster. HikariCP's guidance starts near cores × 2 plus spindles on the database server, then measures.
- **Optimistic or pessimistic locking:** versions when conflicts are rare; `SELECT ... FOR UPDATE` when they are common.
- **SQL or ORM:** SQL is explicit and tunable.

## How it fails

- A remote call inside a transaction holds a connection and locks for its whole duration; the pool empties.
- Deadlocks when two transactions update rows in opposite order.
- Code reads a balance, checks it, then writes: two requests both pass.

## In production

Set statement and transaction timeouts. Watch pool wait time and slow queries. Migrate schema with versioned scripts (Flyway, Liquibase), and keep each step compatible with the previous application version.
