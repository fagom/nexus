## 1
### Boundary: one unit of work

Imagine **transferring ₹5,000 between two bank accounts**. Two things must happen: debit account A, credit account B. If the machine crashes after the debit but before the credit, ₹5,000 has vanished. Banks solve this with a rule: *either both happen or neither does*. A **transaction** is that rule in a database: a group of operations treated as a single, all-or-nothing unit of work.

The caption: *"Everything inside commits together."* The picture shows one box: `method (begin)`.

### ACID

The database's promise for a transaction:

| Letter | Property | Plain meaning |
|---|---|---|
| **A** | Atomicity | All or nothing: a failure rolls back every change in the transaction |
| **C** | Consistency | Constraints (keys, uniqueness, checks) hold before and after |
| **I** | Isolation | Concurrent transactions don't see each other's half-finished work (to a degree you choose, step 3) |
| **D** | Durability | Once committed, it survives crashes (the write-ahead log is flushed to disk) |

### JDBC in one minute

**JDBC** (Java Database Connectivity) is the low-level API: connection → statement → result set.

```java
try (Connection con = dataSource.getConnection();
     PreparedStatement ps = con.prepareStatement("SELECT id, status FROM orders WHERE customer_id = ?")) {
    ps.setLong(1, customerId);                         // parameters: NEVER concatenate strings into SQL
    try (ResultSet rs = ps.executeQuery()) {
        while (rs.next()) orders.add(new Order(rs.getLong("id"), Status.valueOf(rs.getString("status"))));
    }
}
```

Essentials:

- **`PreparedStatement` with `?` parameters** prevents **SQL injection** (`"... WHERE name = '" + name + "'"` with `name = "x' OR '1'='1"` returns every row) and lets the database reuse the plan
- Always **close** connection, statement, result set (try-with-resources)
- **Batch** writes (`addBatch`/`executeBatch`) to cut round trips: 1,000 inserts as one batch instead of 1,000 network calls
- Set **fetch size** for large reads, and **query timeouts**

In Spring you rarely write that: `JdbcTemplate` / `JdbcClient` / Spring Data handle connection lifecycle and exception translation:

```java
List<Order> orders = jdbc.sql("SELECT id, status FROM orders WHERE customer_id = :c")
        .param("c", customerId)
        .query((rs, i) -> new Order(rs.getLong("id"), Status.valueOf(rs.getString("status"))))
        .list();
jdbc.sql("UPDATE accounts SET balance = balance - :amt WHERE id = :id").param("amt", 5000).param("id", from).update();
```

### Connection pools

Opening a database connection costs 20–100+ ms (TCP, TLS, authentication) and the database can only handle a limited number (Postgres comfortably handles ~100–300 active; each uses ~5–10 MB). So applications keep a **pool** of open connections and lend them out. Spring Boot uses **HikariCP**:

```yaml
spring.datasource.hikari:
  maximum-pool-size: 20              # NOT "as many as possible": see below
  minimum-idle: 5
  connection-timeout: 2000           # ms to wait for a free connection before failing fast
  max-lifetime: 1500000              # retire connections before the DB/proxy kills them
  leak-detection-threshold: 20000    # warn if a connection is held > 20 s
```

Sizing: the pool should be **small**. Brian Wooldridge's pool-sizing analysis and the HikariCP guide suggest roughly `connections ≈ (core_count × 2) + effective_spindle_count` for the *database server*, often 10–30 total across the whole fleet. More connections mean more contention, not more throughput. With 10 service instances and a pool of 20 each, the database sees 200 connections: check its limit. The virtual-threads lesson's semaphore story applies: the connection pool *is* the concurrency limit.

A transaction holds **one connection for its entire duration**. Therefore: transactions should be **short**; never do a remote HTTP call, file upload or user wait *inside* a transaction (it holds a connection and row locks while waiting), or the pool drains and everything stalls.

### Spring's `@Transactional`

```java
@Service
class TransferService {
    private final AccountRepository accounts;
    TransferService(AccountRepository accounts) { this.accounts = accounts; }

    @Transactional                                          // begin before the method, commit after, roll back on RuntimeException
    public void transfer(long from, long to, long paise) {
        accounts.debit(from, paise);                        // 1
        accounts.credit(to, paise);                         // 2: if this throws, step 1 is undone
    }
}
```

What happens:

```
caller → [proxy: obtain connection, setAutoCommit(false), BEGIN]
        → transfer(...) runs: both statements use THE SAME connection
        → returns normally → COMMIT        |   throws RuntimeException/Error → ROLLBACK
        → release the connection to the pool
```

Rules to remember:

| Rule | Detail |
|---|---|
| **Rollback on unchecked exceptions by default** | `RuntimeException` and `Error` roll back; **checked exceptions commit** unless `@Transactional(rollbackFor = Exception.class)` |
| **Boundary in the service layer** | One business operation = one transaction; not in controllers, not in each repository call |
| **Read-only hint** | `@Transactional(readOnly = true)` lets Spring/Hibernate skip dirty checking and lets drivers route to replicas |
| **Timeout** | `@Transactional(timeout = 5)` bounds how long it may run |
| **Don't swallow exceptions inside** | Catching an exception and continuing means the transaction **commits** half the work (or is marked rollback-only, then fails at the end with `UnexpectedRollbackException`) |
| **Propagation** | `REQUIRED` (default: join the existing transaction or start one), `REQUIRES_NEW` (suspend and start a separate one: for audit logs that must persist even if the outer rolls back), `MANDATORY`, `SUPPORTS`, `NOT_SUPPORTED`, `NEVER`, `NESTED` (savepoint) |

### What belongs in the transaction (and what doesn't)

```java
// ✗ remote call inside the transaction: holds a connection and locks while waiting on the network
@Transactional void placeOrder(...) { repo.save(order); paymentApi.charge(order); emailer.send(order); }

// ✓ keep the database work short; do external calls outside, or use an outbox (production module)
@Transactional Order create(...) { return repo.save(order); }          // short DB transaction
// then call the payment gateway; record the result in a second short transaction
```

External side effects can't be rolled back by a database transaction (an email sent or a card charged stays done). Patterns: the **transactional outbox** (write the "to send" message in the same transaction, a relay publishes it) and **sagas** with compensations: the production module's idempotency and outbox lesson.

### Reading the diagram

One box: `method (begin)`. **The transaction starts when the method is entered and ends when it returns or throws; everything the method does with the database in between belongs to one unit, using one connection.** Say what happens to the debit if the credit step throws a `RuntimeException`.

### What an interviewer will push on

*"What does `@Transactional` do?"* "Spring wraps the bean in a proxy that begins a transaction on a pooled connection before the method, commits on normal return, and rolls back on an unchecked exception; all repository calls in the method share that connection. By default checked exceptions don't roll back unless configured."

*"Why keep transactions short?"* "A transaction holds a pooled connection and row locks for its duration; long ones, especially with remote calls inside, exhaust the pool, block other transactions and increase deadlocks."

> **New words**
> - **Transaction:** an all-or-nothing group of database operations.
> - **ACID:** atomicity, consistency, isolation, durability.
> - **JDBC:** Java's low-level database API.
> - **`PreparedStatement`:** a parameterised SQL statement.
> - **Connection pool (HikariCP):** reusable open database connections.
> - **Commit / rollback:** make permanent / undo.
> - **Propagation:** how nested transactional calls relate.
> - **Transactional outbox:** a pattern for reliably publishing events.

### Check yourself

**1. Does a checked exception roll back a default `@Transactional` method?**
No: only unchecked exceptions and errors roll back unless `rollbackFor` is set.

**2. Why is a bigger connection pool not always faster?**
The database can serve only so many concurrent queries; extra connections add contention, not throughput.

## 2
### Proxy: outside calls only

The caption: *"A method calling its own annotated method gets no transaction."* The picture adds `debit (row lock)` and `credit (same tx)`: `method → debit → credit`.

### What happens inside the transaction

```java
@Transactional
void transfer(long from, long to, long paise) {
    accounts.debit(from, paise);     // UPDATE accounts SET balance = balance - ? WHERE id = ?   → takes a ROW LOCK on `from`
    accounts.credit(to, paise);      // UPDATE ... WHERE id = ?   → row lock on `to`, same connection, same transaction
}                                    // COMMIT: both changes become visible together and locks are released
```

The first `UPDATE` places a **row lock** that is held until commit or rollback; other transactions wanting the same row wait (or, depending on isolation, read the old version). Two transfers touching the same accounts in opposite orders can **deadlock** (the locks lesson's lock-ordering), which the database detects and resolves by aborting one (`DeadlockLoserDataAccessException`: retry it). Update rows in a consistent order (by id) to avoid it.

### The proxy trap: self-invocation

Recall from the DI lesson: `@Transactional` works through a **proxy** wrapped around the bean. The proxy intercepts calls that come **from outside** the bean. A call from one method to another **inside the same class** goes directly to `this`, skipping the proxy, so no transaction is started:

```java
@Service
class OrderService {

    public void processAll(List<Order> orders) {
        for (Order o : orders) {
            this.processOne(o);                // ✗ direct call: NO transaction, annotation ignored!
        }
    }

    @Transactional
    public void processOne(Order o) { ... }    // only effective when called from OUTSIDE via the proxy
}
```

```
external caller ──▶ [proxy] ──▶ OrderService.processAll ──▶ this.processOne     ← no proxy on this internal call
```

Result: each statement runs in auto-commit mode, so a failure halfway leaves partial data, with **no error or warning**. Very common, very quiet.

Fixes, best first:

1. **Move the transactional method to another bean** and inject it (the call then crosses a proxy):

```java
@Service class OrderBatchService { private final OrderProcessor processor; ... void processAll(List<Order> os) { os.forEach(processor::processOne); } }
@Service class OrderProcessor { @Transactional public void processOne(Order o) { ... } }
```

2. Put `@Transactional` on the **outer** method if that is the intended unit of work
3. Use `TransactionTemplate` for programmatic, explicit boundaries (no proxy involved):

```java
tx.executeWithoutResult(status -> { accounts.debit(from, paise); accounts.credit(to, paise); });
```

4. Inject self (`@Lazy OrderService self`) or use AspectJ weaving: workarounds that obscure the design

### Other reasons `@Transactional` silently does nothing

| Cause | Why |
|---|---|
| **Method is `private`, `final` or `static`** | CGLIB can't override it (Spring warns for some); keep transactional methods `public` on non-final classes |
| **Bean not managed by Spring** (`new OrderService()`) | No proxy |
| **Exception swallowed** inside | No rollback trigger: transaction commits |
| **Checked exception thrown** | Commits unless `rollbackFor` set |
| **Wrong `@Transactional` import** | Use `org.springframework.transaction.annotation.Transactional` (or `jakarta.transaction.Transactional`, which has different defaults) |
| **Wrong transaction manager** (multiple data sources) | `@Transactional("ordersTx")` |
| **Different thread** (`@Async`, `CompletableFuture`, parallel stream, executor) | The transaction is **bound to the thread** (thread-local connection); new threads don't join it |
| **Called from a constructor / `@PostConstruct`** | The proxy isn't ready |
| **Calling `save()` on a repository outside any transaction** | Spring Data's own methods are transactional individually, but multiple calls aren't atomic together |

Diagnose with logging: `logging.level.org.springframework.transaction.interceptor=TRACE` (shows begin/commit/rollback with method names) or `logging.level.org.springframework.orm.jpa=DEBUG`. No "Getting transaction for [...]" line means no transaction.

### Propagation, practically

```java
@Transactional                                   // REQUIRED (default): join the caller's transaction if there is one
void placeOrder(...) {
    orderRepo.save(order);
    audit.record("order placed", order.id());     // audit.record is REQUIRES_NEW
}

@Transactional(propagation = Propagation.REQUIRES_NEW)    // suspend the outer tx, run in a fresh one, commit independently
void record(String what, long id) { ... }
```

Use `REQUIRES_NEW` sparingly: it takes a **second connection** while the first is held, so with a pool of 10 and 10 concurrent outer transactions each needing an inner one, the pool deadlocks (everyone holds one connection and waits for another). Typical legitimate uses: audit/ledger entries that must persist even when the main operation rolls back; do not use it as a workaround for design problems.

### Isolation: what concurrent transactions can see

(Step 3 goes deeper.) Default isolation is the database's: PostgreSQL, Oracle, SQL Server: **READ COMMITTED**; MySQL InnoDB: **REPEATABLE READ**. Spring: `@Transactional(isolation = Isolation.SERIALIZABLE)`.

### Testing transactional behaviour

```java
@SpringBootTest @Testcontainers
class TransferServiceTest {
    @Autowired TransferService service; @Autowired AccountRepository accounts;

    @Test void rollsBackDebitWhenCreditFails() {
        accounts.create(1, 10_000); /* account 2 does not exist */
        assertThrows(AccountNotFoundException.class, () -> service.transfer(1, 2, 5_000));
        assertEquals(10_000, accounts.balance(1));              // the debit was undone: atomicity proven
    }

    @Test void internalCallIsTransactional() {                  // guards against the self-invocation bug
        assertThrows(Exception.class, () -> batchService.processAll(listWithOneBadOrder()));
        assertEquals(0, orders.countProcessed());               // none committed: proves one transaction boundary
    }
}
```

Run against a **real database** (Testcontainers). Note: Spring's `@Transactional` on a *test* method wraps the test in a transaction that rolls back at the end, which **hides** problems with commit behaviour and the proxy: for transaction-semantics tests, don't wrap the test itself.

### Reading the diagram

Three boxes: `method (begin)`, `debit (row lock)` and `credit (same tx)`. **Both database steps sit inside the one transaction started by the first box; if the credit box fails, the lock and the debit are both rolled back, but only if the call came through the proxy.** Say what happens to a `@Transactional` method called as `this.method()` from another method of the same class.

### What an interviewer will push on

*"Why doesn't `@Transactional` work when I call a method in the same class?"* "The annotation is applied by a proxy around the bean, which only intercepts calls coming from outside. A self-call goes straight to `this`, so no transaction starts. I move the method to another bean, put the annotation on the outer method, or use `TransactionTemplate`."

*"What is `REQUIRES_NEW` and what's the risk?"* "It suspends the current transaction and runs the method in a new, independent one, which commits or rolls back on its own, useful for audit records. It needs a second connection, so under load it can deadlock the pool, and it breaks atomicity with the outer operation."

> **New words**
> - **Proxy interception:** advice applied only to calls through the proxy.
> - **Self-invocation:** a bean calling its own method directly.
> - **Row lock:** a lock on specific rows held until transaction end.
> - **`TransactionTemplate`:** programmatic transaction control.
> - **Propagation:** the rule for joining or creating transactions.
> - **`REQUIRES_NEW`:** always run in a new transaction.
> - **Thread-bound transaction:** the transaction follows the thread.
> - **`@Async`:** runs a method on another thread.

### Check yourself

**1. Name two other reasons `@Transactional` may silently have no effect.**
For example the method is private or final, the bean isn't Spring-managed, or the work runs on another thread.

**2. Why can `REQUIRES_NEW` exhaust the connection pool?**
Each outer transaction holds one connection while waiting for a second, so with a full pool everyone waits on each other.

## 3
### Concurrency: check in the write

The caption: *"A condition in the `UPDATE` makes the check and the change atomic."* The picture's last box: `commit (or roll back)`.

### The classic bug: check, then act

```java
@Transactional
void withdraw(long accountId, long amount) {
    Account a = accounts.find(accountId);          // SELECT balance → 10,000
    if (a.balance() < amount) throw new InsufficientFundsException();
    accounts.setBalance(accountId, a.balance() - amount);       // UPDATE balance = 10000 - 8000 = 2000
}
```

Two requests withdraw ₹8,000 from a ₹10,000 account at the same time:

```
T1: SELECT balance → 10,000
T2: SELECT balance → 10,000                 (T1 hasn't updated yet)
T1: 10,000 ≥ 8,000 ✓ → UPDATE balance = 2,000
T2: 10,000 ≥ 8,000 ✓ → UPDATE balance = 2,000     ← overwrites; total paid out ₹16,000 from a ₹10,000 account
```

This is a **lost update**, the database form of the check-then-act race from the memory-model lesson. A transaction alone doesn't prevent it under the default isolation level, because each transaction saw a consistent snapshot of the old balance.

### Isolation levels and the anomalies

SQL standard isolation levels trade safety for concurrency:

| Level | Prevents | Still allows |
|---|---|---|
| **READ UNCOMMITTED** | (nothing) | Dirty reads |
| **READ COMMITTED** (Postgres default) | Dirty reads | Non-repeatable reads, phantoms, **lost updates** |
| **REPEATABLE READ** (MySQL default) | + non-repeatable reads | Phantoms (in the standard; Postgres also detects some lost updates here with an error) |
| **SERIALIZABLE** | All of the above: as if transactions ran one at a time | Serialisation failures (you must retry) |

Anomalies in words:

- **Dirty read:** reading another transaction's uncommitted change (which may roll back)
- **Non-repeatable read:** reading the same row twice and getting different values because someone committed between
- **Phantom read:** re-running a range query and seeing new rows
- **Lost update:** two read-modify-write cycles overwrite each other (above)
- **Write skew:** two transactions each read overlapping data, make decisions that individually hold, and write different rows, jointly violating a rule (two doctors both go off-call, leaving none)

### Fix 1 (best): put the condition in the write

Make the check and the change **one atomic statement**:

```sql
UPDATE accounts
   SET balance = balance - :amount
 WHERE id = :id
   AND balance >= :amount;          -- the check lives inside the write
```

```java
int updated = jdbc.sql("UPDATE accounts SET balance = balance - :amt WHERE id = :id AND balance >= :amt")
                  .param("amt", amount).param("id", id).update();
if (updated == 0) throw new InsufficientFundsException();           // no row matched: not enough money (or no such account)
```

The database takes the row lock, **re-evaluates the `WHERE` against the latest committed value** and applies the change atomically. Two concurrent withdrawals serialise on the row: the first succeeds (10,000 → 2,000); the second waits for the lock, then sees 2,000, fails the `balance >= 8,000` test, and updates **0 rows**. Correct, fast, no extra locks, no retries, no reading the balance in Java at all.

The same shape works for: stock decrement (`SET qty = qty - :n WHERE sku = :s AND qty >= :n`), unique claims (`UPDATE coupons SET used = true WHERE code = :c AND used = false`), state transitions (`UPDATE orders SET status = 'SHIPPED' WHERE id = :id AND status = 'PAID'`), and counters (`SET views = views + 1`).

### Fix 2: pessimistic locking

Lock the row when reading, so others wait:

```sql
SELECT balance FROM accounts WHERE id = :id FOR UPDATE;     -- row lock held until commit
```

```java
@Lock(LockModeType.PESSIMISTIC_WRITE) @Query("select a from Account a where a.id = :id") Account lockById(long id);
```

Simple to reason about; cost: waiting, lock-ordering deadlocks across rows (lock in id order), lock held for the whole transaction (so keep it short), and `FOR UPDATE SKIP LOCKED` is the idiom for job queues (workers claim different rows).

### Fix 3: optimistic locking

Assume conflicts are rare; detect them at write time with a **version** column:

```sql
UPDATE accounts SET balance = :newBalance, version = version + 1 WHERE id = :id AND version = :versionIRead;
-- 0 rows updated → someone else changed it first → throw OptimisticLockException → retry the whole operation
```

```java
@Entity class Account { @Id long id; long balance; @Version long version; }       // JPA does the check and increment for you
```

Great for read-mostly data and user-edited records ("someone else modified this, reload"); wasteful under heavy contention on hot rows (retries pile up): use the atomic conditional update there. The HTTP analogue is `ETag`/`If-Match` (the REST lesson).

### Fix 4: higher isolation, with retries

`SERIALIZABLE` (or Postgres's `REPEATABLE READ`) makes the database detect conflicting patterns and abort one transaction with a **serialisation failure** (SQLSTATE `40001`). Correct for complex multi-row invariants (write skew), provided the code **retries** the whole transaction on that error, with bounded attempts and jitter:

```java
@Retryable(retryFor = {CannotSerializeTransactionException.class, DeadlockLoserDataAccessException.class}, maxAttempts = 3, backoff = @Backoff(delay = 50, multiplier = 2, random = true))
@Transactional(isolation = Isolation.SERIALIZABLE) void transfer(...) { ... }
```

(Put the retry **outside** the transaction boundary; retrying inside an aborted transaction is meaningless.)

### Choosing

| Situation | Use |
|---|---|
| Single-row invariant: balance, stock, status, counters | **Conditional atomic `UPDATE`** (first choice) |
| User edits a record they loaded earlier; conflicts rare | **Optimistic version column** |
| Must read, compute in Java, then write; moderate contention; short transaction | **Pessimistic `FOR UPDATE`** (ordered) |
| Job/queue claiming | **`FOR UPDATE SKIP LOCKED`** |
| Multi-row invariants / write skew | **SERIALIZABLE + retry**, or a constraint, or a single lock row |
| Uniqueness | **Unique index**; catch the violation |
| Cross-service consistency | Idempotency keys, outbox, sagas (production module) |

### Constraints as the last line of defence

Let the database enforce what must always hold:

```sql
ALTER TABLE accounts ADD CONSTRAINT balance_non_negative CHECK (balance >= 0);
CREATE UNIQUE INDEX uk_orders_reference ON orders(reference);
ALTER TABLE items ADD CONSTRAINT fk_order FOREIGN KEY (order_id) REFERENCES orders(id);
```

Application checks give friendly errors; constraints give **guarantees even when the application is buggy**, a second service writes the table, or a migration script runs. Translate violations into 409s.

### Commit and what "committed" means

`COMMIT` returns after the database flushes its **write-ahead log** (WAL) to durable storage (`fsync`, the file I/O lesson's durability): that's the D in ACID. With replicas: **synchronous** replication waits for the replica too (safer, slower); **asynchronous** may lose the last few transactions on failover. Reads from replicas can lag: a user who just wrote may not see it (**read-your-writes** problem): route their next read to the primary, or use session consistency.

### Reading the diagram

Four boxes: `method (begin)`, `debit (row lock)`, `credit (same tx)` and `commit (or roll back)`. **The last box is where the lock is released and the result becomes visible: a second transaction waiting on the debit's row lock proceeds only now, and re-checks its condition against the committed value.** Say what the second withdrawal's `UPDATE` returns when the first took the balance below the amount.

### What an interviewer will push on

*"How do you prevent two concurrent withdrawals from overdrawing an account?"* "Make the check part of the write: `UPDATE ... SET balance = balance - :amt WHERE id = :id AND balance >= :amt` and treat zero rows updated as insufficient funds. The row lock serialises concurrent updates, and the second one re-evaluates against the committed balance. Alternatives are `SELECT ... FOR UPDATE`, an optimistic version column, or serializable isolation with retries."

*"What are the isolation anomalies?"* "Dirty reads, non-repeatable reads, phantoms, lost updates and write skew; READ COMMITTED blocks only dirty reads, so read-modify-write cycles still need atomic updates, locks, versions or serializable isolation."

> **New words**
> - **Lost update:** concurrent writers overwrite each other.
> - **Write skew:** concurrent decisions on overlapping data break a rule.
> - **Isolation level:** how much concurrent transactions can see of each other.
> - **Pessimistic lock (`FOR UPDATE`):** lock rows when reading.
> - **Optimistic lock (`@Version`):** detect conflicts at write time.
> - **`SKIP LOCKED`:** skip rows locked by others, for queue claiming.
> - **Serialisation failure:** the database aborts a conflicting transaction.
> - **WAL (write-ahead log):** the durable log behind commits.

### Check yourself

**1. How does `WHERE balance >= :amt` make the withdrawal safe?**
The check and the change happen in one statement under a row lock, so a concurrent second update re-evaluates it against the new balance.

**2. When is optimistic locking a poor choice?**
On very hot rows with heavy contention, where retries pile up; use an atomic conditional update there.
