## Going deeper

The transaction and its connection are bound to the current thread, so work handed to another thread is outside it. `REQUIRES_NEW` suspends the current transaction and takes a second connection, which can exhaust the pool. An inner method that throws marks a shared transaction rollback-only even if the outer one catches the exception, leading to `UnexpectedRollbackException` at commit. Use `@TransactionalEventListener` or an outbox for effects that must happen only after commit.

## Harder questions, answered

**Why did a checked exception not roll back?** By default only unchecked ones do; set `rollbackFor`.

**How do you debug pool exhaustion?** Enable HikariCP's leak detection threshold and look for long transactions and remote calls inside them.

## A worked example

```java
@Transactional
public void place(Order order) {
    int updated = jdbc.update(
        "update stock set qty = qty - ? where sku = ? and qty >= ?",
        order.qty(), order.sku(), order.qty());
    if (updated == 0) throw new OutOfStock(order.sku());
    jdbc.update("insert into orders (id, sku, qty) values (?, ?, ?)",
        order.id(), order.sku(), order.qty());
}
```

`OutOfStock` is unchecked, so the transaction rolls back. The stock condition is part of the update, so concurrent requests cannot oversell. The `?` placeholders send values separately from the SQL, which prevents injection. The payment call does not belong inside this method: it would hold a connection and row locks for as long as the provider takes.

## Common mistakes

- Catching the exception inside the method, so Spring sees success and commits.
- Calling the annotated method through `this`.
- Building SQL by joining strings.
- One connection per loop iteration instead of one batch.
- Assuming the default isolation level prevents lost updates.

## What interviewers probe

Know the four properties of a transaction and the isolation levels with the anomaly each permits: dirty reads, non-repeatable reads, phantoms. Compare optimistic locking, a version column checked on update, with `select ... for update`. Expect propagation: `REQUIRED` joins an existing transaction, `REQUIRES_NEW` suspends it and takes a second connection, which can exhaust the pool. A deadlock is normal in a busy database; the answer is consistent update order and a bounded retry of the whole transaction.

## Check yourself

**Why is a huge connection pool a bad idea?** The database can only run so many queries at once. Extra connections add memory use and contention, so a small pool with a short wait timeout usually performs better.

## Practice

Reproduce a lost update with two threads that read, add one and write, then fix it three ways: a single update statement, a version column and `select for update`. Note what each does under contention, fail and retry, or wait.

Then call a `@Transactional` method from inside its own class and prove that no transaction starts, by throwing halfway and finding the first row still saved. Finally set the pool to two connections and hold one during a sleep, and watch other requests time out. Each of these is a production incident that is much cheaper to meet on your own machine.

## In one minute

A transaction makes several statements one unit. It is applied by a proxy, so self-calls miss it, and it rolls back on unchecked exceptions by default. Keep it short, keep remote calls outside, put concurrency checks into the write itself and use placeholders for every value. Size the pool small and let waiting requests time out quickly.

## One more question

**What should a retry repeat?** The whole transaction, never one statement inside it.
