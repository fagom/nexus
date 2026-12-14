## Going deeper

The transaction and its connection are bound to the current thread, so work handed to another thread is outside it. `REQUIRES_NEW` suspends the current transaction and takes a second connection, which can exhaust the pool. An inner method that throws marks a shared transaction rollback-only even if the outer one catches the exception, leading to `UnexpectedRollbackException` at commit. Use `@TransactionalEventListener` or an outbox for effects that must happen only after commit.

## Harder questions, answered

**Why did a checked exception not roll back?** By default only unchecked ones do; set `rollbackFor`.

**How do you debug pool exhaustion?** Enable HikariCP's leak detection threshold and look for long transactions and remote calls inside them.
