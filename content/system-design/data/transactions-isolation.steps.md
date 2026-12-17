## 1
### What a transaction is for

A customer moves ₹5,000 from their savings to their current account. In the database that is two statements:

```sql
UPDATE accounts SET balance = balance - 5000 WHERE id = 1;
UPDATE accounts SET balance = balance + 5000 WHERE id = 2;
```

If the server loses power between the two lines, **₹5,000 has left one account and arrived nowhere.** Wrapping them in a transaction removes that possibility:

```sql
BEGIN;
UPDATE accounts SET balance = balance - 5000 WHERE id = 1;
UPDATE accounts SET balance = balance + 5000 WHERE id = 2;
COMMIT;
```

Either both happen or neither does.

### ACID, one letter at a time

The guarantees are usually listed as four letters. Each is easier with the failure it prevents:

| Letter | Promise | The disaster without it |
|---|---|---|
| **A**tomicity | All of it happens, or none | The crash between the two updates |
| **C**onsistency | Your declared rules hold afterwards | A balance ends up at −5,000 despite a `CHECK (balance >= 0)` |
| **I**solation | Concurrent transactions do not trip over each other | Two withdrawals both see ₹5,000 and both succeed |
| **D**urability | Once committed, it stays | "Payment successful", then a reboot, and no payment |

Three of them are roughly on or off, and your database simply provides them. **Isolation is different: it has levels, you choose one, and the default is probably weaker than you assume.** That is why this lesson is mostly about the I.

### Why isolation is the hard one

With one user at a time there would be nothing to discuss. But a real database is running hundreds of transactions at once, and they interleave. Watch the simplest version. An account holds ₹5,000 and two withdrawals of ₹4,000 arrive together:

```
time  transaction A             transaction B
  1   read balance → 5000
  2                             read balance → 5000
  3   5000 >= 4000, OK
  4                             5000 >= 4000, OK
  5   pay out 4000
  6                             pay out 4000
```

Each transaction, read on its own, is correct code. **Together they paid out ₹8,000 from an account with ₹5,000.** The bug is in the interleaving, which is why it never appears when you test by hand.

The ideal would be that the result is the same as if the transactions had run **one after the other, in some order.** That ideal is called **serializable**. Weaker levels give it up partly, to get more speed, and each one allows certain specific accidents. Learning those accidents is the lesson.

### The example we will use

A hospital requires that **at least one doctor is on call at all times.** Tonight two doctors are on call: Anika and Ben. Both feel ill. Both open the app, at the same moment, to take themselves off the rota.

The app does the responsible thing:

```python
if count_on_call() >= 2:
    set_on_call(me, False)
```

*If there are at least two of us, it's safe for me to leave.* Keep this in mind. It looks completely correct, and by step 3 we will have left the hospital with no doctor.

### Reading the diagram

Two transactions, A and B, each wanting to take a doctor off call, both pointed at the same database, which is running at a level called snapshot isolation. Each believes there are 2 doctors on call.

### What an interviewer will push on

*"What does ACID stand for, and which letter gives you the most trouble in practice?"* Do not stop at the expansion. Say isolation, give the two-withdrawals interleaving in one sentence, and mention that most databases do not default to serializable.

> **New words**
> - **Transaction:** a group of database operations treated as one unit.
> - **Commit / rollback:** make a transaction's changes permanent / discard them all.
> - **Concurrent:** happening over overlapping periods of time.
> - **Serializable:** the guarantee that the outcome equals some one-at-a-time execution of the transactions.
> - **Invariant:** a rule that must always be true, such as "at least one doctor on call".

### Check yourself

**1. A server crashes after the first of two statements in a transaction and before COMMIT. What is in the database after restart?**
Neither change. Atomicity rolls the first one back.

**2. Why do concurrency bugs like the double withdrawal pass all manual testing?**
They need two transactions to interleave in a particular way within milliseconds. One person clicking does not produce that.

## 2
### Four things that can go wrong

Isolation levels are confusing if you learn their names first. So learn the accidents first. There are four worth knowing, and each is a short story. The levels then fall out as "which accidents does this prevent?"

### Accident 1: dirty read
**Seeing data that was never committed.**

```
A: UPDATE price SET amount = 1          (a typo, not committed)
B: read price → 1
B: sells a laptop for ₹1
A: notices the typo. ROLLBACK
```

B acted on a value that, officially, never existed. Almost no database allows this in normal use.

### Accident 2: non-repeatable read
**Reading the same row twice in one transaction and getting different answers.**

```
A: read balance → 5000
B: UPDATE balance = 1000.  COMMIT
A: read balance → 1000
```

B committed properly, so nothing is dirty. But A is halfway through generating a statement, and page 1 now says ₹5,000 while page 2 says ₹1,000.

### Accident 3: lost update
**Two transactions read, modify and write the same row, and one change vanishes.**

```
A: read likes → 100
B: read likes → 100
A: write likes = 101.  COMMIT
B: write likes = 101.  COMMIT
```

Two people liked the post. The count went up by one.

### Accident 4: write skew
**Two transactions read the same facts, each changes a *different* row, and together they break a rule.** This is the doctors, and it gets the next step to itself because it is the one that surprises experienced engineers.

### Now the levels make sense

| Level | Dirty read | Non-repeatable read | Lost update | Write skew |
|---|---|---|---|---|
| Read uncommitted | Possible | Possible | Possible | Possible |
| **Read committed** | Prevented | Possible | Possible | Possible |
| **Snapshot isolation** | Prevented | Prevented | Usually prevented | **Possible** |
| **Serializable** | Prevented | Prevented | Prevented | Prevented |

Read it top to bottom: each level closes off more accidents, and costs more.

### How the two middle ones work

These are the ones you will actually run, so it is worth having a picture of each.

**Read committed:** every *statement* sees whatever was committed at the moment that statement started. Two statements in one transaction can therefore see two different worlds. This is the default in **Postgres**.

**Snapshot isolation:** the whole *transaction* sees the database **as it was at one instant**, when it began, as if someone took a photograph. Other people can commit all they like and your view does not change. The database does this by keeping old versions of rows around, a technique called MVCC. A nice consequence: **readers do not block writers, and writers do not block readers.**

In Postgres, snapshot isolation is what you get when you ask for `REPEATABLE READ`. If a second transaction there tries to update a row that a concurrent one has already changed, it is aborted with an error, which is how the lost update is caught.

### A naming trap

Database vendors use these names loosely. MySQL's `REPEATABLE READ`, which is its default, does not behave identically to Postgres's. Oracle's `SERIALIZABLE` is really snapshot isolation. **So reason from the accidents, and check what your particular database does.** Saying this in an interview is a good sign.

### Fixing a lost update without changing the level

Before reaching for a stronger level, notice that accident 3 usually has a one-line fix. The problem is reading in one step and writing in another. So do both in one statement:

```sql
-- racy: read in the app, then write
UPDATE posts SET likes = 101 WHERE id = 9;

-- safe: the database does the arithmetic
UPDATE posts SET likes = likes + 1 WHERE id = 9;
```

The same trick fixes the double withdrawal:

```sql
UPDATE accounts
SET balance = balance - 4000
WHERE id = 1 AND balance >= 4000;
-- 0 rows updated means: not enough money
```

The check and the change are one atomic statement. **This is the most useful practical technique in the lesson.**

### Reading the diagram

The same two doctors and the same database at snapshot isolation. Look at the table above, find the snapshot row, and read across to the last column. That "Possible" is about to matter.

### What an interviewer will push on

*"Inventory occasionally goes negative. The code checks stock before decrementing it. Why?"* Name it: a read-then-write race. Two requests read 1, both pass the check, both decrement. Give the fix: `UPDATE ... SET stock = stock - 1 WHERE id = ? AND stock > 0`, and check the affected row count.

> **New words**
> - **Dirty read:** reading another transaction's uncommitted changes.
> - **Non-repeatable read:** getting different values when reading the same row twice in one transaction.
> - **Lost update:** one transaction's write silently overwriting another's.
> - **MVCC:** multi-version concurrency control. Keeping several versions of a row so each transaction can see a consistent snapshot.

### Check yourself

**1. A report reads the orders table and then the payments table, and the totals do not match, although both are correct at all times. The database is at read committed. What happened?**
The two statements saw different moments. Orders and payments were committed in between. Run the report in one snapshot.

**2. Rewrite "read views, add 1 in Python, save" so that it cannot lose updates.**
`UPDATE videos SET views = views + 1 WHERE id = ?`.

## 3
### The doctors, frame by frame

Anika and Ben are both on call. The rule: at least one doctor on call. The database is at snapshot isolation, which sounds strong, and which prevents dirty reads, non-repeatable reads and lost updates.

Both press "Take me off call" within the same second.

```
time  Anika's transaction            Ben's transaction
────  ─────────────────────────────  ─────────────────────────────
  1   BEGIN  (takes a snapshot)
  2                                  BEGIN  (takes a snapshot)
  3   SELECT count(*) on call → 2
  4                                  SELECT count(*) on call → 2
  5   2 >= 2, safe to leave
  6                                  2 >= 2, safe to leave
  7   UPDATE Anika: on_call = false
  8                                  UPDATE Ben: on_call = false
  9   COMMIT ✓
 10                                  COMMIT ✓
```

Both commits succeed. No error, no warning. **There are now zero doctors on call.**

### Read it again slowly

It is worth checking each thing that could have saved us and seeing why it did not.

- **Was anything dirty?** No. Neither read uncommitted data.
- **Did a value change between two reads?** No. Each had a stable snapshot. In fact **the stable snapshot is the problem:** Ben's transaction kept seeing Anika as on call, because in his photograph she was.
- **Was an update lost?** No. Both updates are in the database. Anika's row says false and Ben's row says false, exactly as written.
- **Did they write the same row?** **No.** Anika wrote her row and Ben wrote his. The database detects two transactions writing the same row. These two never did.

So by every check the database makes at this level, nothing went wrong.

### The shape of the bug

This is **write skew**, and it always has the same four parts:

1. **Read** some rows to check a condition. *How many doctors are on call?*
2. **Decide**, based on the answer. *Two, so I can leave.*
3. **Write** something that changes the answer. *I'm no longer on call.*
4. **A concurrent transaction does the same**, writing a different row.

The decision was correct when it was made and false by the time it was committed. Each transaction **invalidated the premise of the other.**

### Once you know the shape, you see it everywhere

| Product | Check | Write | Result when two run at once |
|---|---|---|---|
| Meeting rooms | Is the room free at 3 pm? | Insert my booking | Two meetings in one room |
| Usernames | Is `priya` taken? | Insert user `priya` | Two users called priya |
| Coupons | Has this team used fewer than 5? | Insert a redemption | Six redemptions |
| Spending limits | Is today's total under ₹1 lakh? | Insert a payment | The limit is exceeded |
| A game | Is the square empty? | Move my piece there | Two pieces on one square |

The room booking has an extra twist: the conflicting row **did not exist yet** when the check ran. There was nothing to lock. That variant is called a **phantom**, and it matters for the fix.

### Why tests do not find it

The two transactions must overlap between their read and their commit, a window of a few milliseconds. In development it never happens. In production it happens twice a month, during busy minutes, and the bug report says "somehow we have a double booking". **You find these by recognising the shape in code review**, which is why the shape is worth memorising.

### You can reproduce it yourself

It is very convincing to see once. Open two terminals on any Postgres:

```sql
-- terminal 1
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT count(*) FROM doctors WHERE on_call;

-- terminal 2
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT count(*) FROM doctors WHERE on_call;

-- terminal 1
UPDATE doctors SET on_call = false WHERE name = 'Anika';
COMMIT;

-- terminal 2
UPDATE doctors SET on_call = false WHERE name = 'Ben';
COMMIT;
```

Then count again. Zero. Change both `BEGIN` lines to `SERIALIZABLE` and one of the commits fails.

### Reading the diagram

A new box appears after the database: write skew. Two arrows went in, each carrying a perfectly reasonable transaction, and what came out breaks the rule. Nothing in the picture is red until the end, which is an accurate picture of the bug.

### What an interviewer will push on

*"Design meeting room booking."* They are waiting for this. Say: "The naive check-then-insert has a write skew race, two requests can both see the room free. I'd enforce non-overlap in the database, in Postgres with an exclusion constraint on room and time range, so the second insert fails." Raising the race before being asked is the senior signal.

> **New words**
> - **Write skew:** two concurrent transactions each read the same data, make a decision from it and write different rows, together violating a rule.
> - **Phantom:** a row that would match a transaction's query but is inserted by another transaction after the query ran.

### Check yourself

**1. Is this safe at snapshot isolation? "If the user has no active subscription, insert one."**
No. Two concurrent requests can both see none and both insert. It is write skew with a phantom. A unique constraint on the user's active subscription fixes it.

**2. Why did the database's lost-update detection not catch the doctors?**
It detects two transactions writing the same row. The doctors wrote different rows.

## 4
### Three ways to close the gap

The bug exists because nothing connects Anika's decision to Ben's. Every fix is a way of **making the two transactions notice each other.** There are three, and it is worth knowing when each is the right one.

### Fix 1: lock what you based the decision on

Tell the database, at the time you read, "I am going to make a decision from these rows. Nobody else touch them until I'm done." That is `FOR UPDATE`:

```sql
BEGIN;
SELECT id FROM doctors
  WHERE on_call = true
  FOR UPDATE;               -- lock these rows
-- app: if fewer than 2 rows came back, ROLLBACK
UPDATE doctors SET on_call = false WHERE name = 'Anika';
COMMIT;
```

Replay the night:

1. Anika's transaction reads and **locks** both doctors' rows.
2. Ben's transaction tries to lock the same rows and **waits.**
3. Anika's commits. The locks are released.
4. Ben's query now runs and finds **one** doctor on call.
5. The app says: *"You're the only one left on call."*

This is called pessimistic locking: assume a conflict may happen and block it in advance.

**Use it when** you can name the rows to lock and the transaction is short. **Watch for** two things. It cannot lock rows that do not exist yet, so on its own it does not fix the meeting room. And two transactions that lock rows in opposite orders can deadlock, so lock in a consistent order.

### Fix 2: put the rule in the schema

Many rules can be declared, and then the database enforces them against every code path for ever, including the script someone runs at midnight.

A unique username is one line:

```sql
ALTER TABLE users ADD CONSTRAINT users_name_key UNIQUE (username);
```

Two concurrent inserts of `priya`: one succeeds and one gets an error, which you turn into "that name is taken".

And the meeting room, the case locks struggled with:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE bookings ADD CONSTRAINT no_overlap
  EXCLUDE USING gist (
    room_id WITH =,
    during  WITH &&
  );
```

Read it as: *no two rows may have the same room and overlapping time ranges.* It handles rows that do not exist yet, because the check happens at insert.

**Use it when the rule can be expressed as a constraint. It is the best of the three.** It cannot express everything: "at least one doctor on call" is hard to state this way.

### Fix 3: ask for serializable

Or tell the database to worry about it:

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
```

Postgres then tracks what each transaction read and wrote, notices when a combination could not have happened one-at-a-time, and **aborts one of them** with error `40001`, a serialization failure. Ben's commit fails. Anika's stands.

This is optimistic: let both run, check at the end. The important part is that **your code must be ready to retry:**

```python
for attempt in range(5):
    try:
        with db.transaction(isolation="serializable"):
            go_off_call(me)
        break
    except SerializationFailure:
        sleep(backoff(attempt))
else:
    raise TooMuchContention()
```

On the retry, the transaction reads fresh data, sees one doctor on call and declines.

**Use it when** the rules are complex or numerous and you do not want to reason about each. **Watch for** the retry loop, and for side effects inside it: if the transaction sends an email, a retry sends it twice. Send emails after commit.

### Choosing

| | Row locks | Constraint | Serializable |
|---|---|---|---|
| Fixes the doctors | Yes | Awkward | Yes |
| Fixes the meeting room | Not by itself | **Yes** | Yes |
| Protects against code you have not written yet | No | **Yes** | Only transactions using it |
| Cost under contention | Waiting | Very low | Aborts and retries |
| You must remember to | Lock in every code path | Nothing | Retry |

A good order of preference: **a single atomic statement if it fits, then a constraint, then explicit locks, then serializable for the remainder.**

### Keep locked transactions short

One rule applies to all of this. A transaction holding locks makes others wait, so **never do anything slow inside it.** Calling a payment provider, which may take 3 seconds, while holding a lock on a popular product row means every other buyer of that product waits 3 seconds. Do the external call outside, and keep the transaction to milliseconds.

### Reading the diagram

The same skew, now to be prevented. For each of the three fixes, point at where Ben gets stopped: at his read, with a lock, at his write, with a constraint, or at his commit, with serializable. That is a good way to remember them.

### What an interviewer will push on

*"We turned on serializable and our error rate went up. Roll it back?"* Not necessarily. Some `40001` errors are the feature working. Check that they are retried with backoff, that transactions are short and touch few rows, and whether one hot row is causing most of them. If so, that one path may be better served by an explicit lock or an atomic update.

> **New words**
> - **Pessimistic locking:** taking locks before acting, so conflicting transactions wait.
> - **Optimistic concurrency:** letting transactions proceed and aborting one if a conflict is detected.
> - **Deadlock:** two transactions each waiting for a lock the other holds.
> - **Exclusion constraint:** a Postgres constraint that forbids two rows from matching on a set of comparisons, such as overlapping ranges.

### Check yourself

**1. Which fix for "two users must not register the same email"?**
A unique constraint. It is one line and holds against every code path.

**2. A serializable transaction charges a card and then fails at commit with 40001. What is wrong with the design?**
An external side effect happened inside a transaction that can be aborted and retried, so the card may be charged twice. Charge outside the transaction, with an idempotency key.

## 5
### Nothing here is free

If serializable prevents everything, why is it not simply the default? Because every guarantee in the last step was paid for with **waiting or aborting.**

### Where the cost shows up

Take a flash sale: 500 people trying to buy from the same product row in the same second.

| Approach | What happens to those 500 |
|---|---|
| Read committed, check-then-write | All fast. **You sell 140 units of a product you have 100 of** |
| `FOR UPDATE` on the row | They form a queue. At 5 ms each, the last waits about **2.5 seconds** |
| Serializable | Many run, most **abort** and retry. Lots of wasted work, and some give up |
| One atomic conditional `UPDATE` | They still take turns on the row, but each turn is far shorter. **Exactly 100 succeed** |

```sql
UPDATE products SET stock = stock - 1
WHERE id = 42 AND stock > 0
RETURNING stock;
```

The last row of the table is correct **and** fast, because the time spent holding the row is a single statement. That is a general lesson: the cost of isolation scales with **how long you hold the contended thing** and **how many want it at once.**

### A method for deciding

Do not choose a level for the whole application. Go operation by operation:

1. **Write down the invariant.** "Stock never goes below zero." "One booking per room per time." "Balances across the two accounts sum to the same amount."
2. **Ask whether two concurrent requests could break it**, using the read, decide, write shape from step 3.
3. **If not, do nothing.** Most operations are fine at read committed. Editing your own profile has no invariant worth protecting.
4. **If so, pick the cheapest fix that holds it**: atomic statement, constraint, lock, then serializable.
5. **Write a comment naming the invariant.** Otherwise someone will "simplify" the lock away in a year.

### Know your defaults

| Database | Default isolation level |
|---|---|
| Postgres | Read committed |
| MySQL (InnoDB) | Repeatable read, with its own semantics |
| SQL Server | Read committed |
| Oracle | Read committed |
| CockroachDB | Serializable |

So on most stacks, **write skew is possible today, in code already in production.**

### When the data is in two databases

Everything so far assumed one database. Now the order is in the orders service's database and the payment is in the payments service's. **There is no `BEGIN` that covers both.** You have three options, and naming them is usually enough:

- **Keep them in one database** if they must change together. Often the best answer, and a good argument against splitting services too early.
- **A saga**: do step 1, then step 2, and if step 2 fails, run a **compensating action** for step 1. Charge the card, try to reserve the seat, refund if the seat is gone. Intermediate states are visible to the world.
- **Two-phase commit**: a coordinator asks both "can you commit?" and then tells both "commit". It is atomic, it is slow and it can leave both sides stuck if the coordinator dies at the wrong moment. Uncommon between microservices.

And a smaller, very common version of the problem: "update the database **and** publish an event". The standard answer is the **outbox pattern**: write the event into a table in the same transaction, and have a separate process publish it. Both have their own lesson later.

### How to say it in an interview

> "Postgres defaults to read committed, so check-then-write on seat availability would race. The invariant is one holder per seat, and I can enforce that with a unique constraint on show and seat, so the second insert fails and we show 'just taken'. I wouldn't use serializable for this, because a popular show would cause a storm of retries. The payment call happens outside the transaction, with the seat held by a short expiry."

It names the default, the race, the invariant, the mechanism, the rejected alternative and the external call. That is a full-marks answer, in five sentences.

### Reading the diagram

The doctors once more. You should now be able to say what invariant they have, which anomaly breaks it, at which level, and two ways to prevent it. If you can, you have the lesson.

### What an interviewer will push on

*"Ticket sales for a stadium open at 10 am and 200,000 people arrive. Is your locking design enough?"* Correct, and not sufficient. The database will be a queue of 200,000 waiters. Add a waiting room in front that admits people at a rate the database can serve, partition inventory by section so there is not one hot row, and hold seats with short expiries while people pay.

> **New words**
> - **Contention:** many operations wanting the same row or lock at the same time.
> - **Saga:** a sequence of local transactions with compensating actions to undo earlier steps if a later one fails.
> - **Compensating action:** an operation that semantically reverses an earlier one, such as a refund.
> - **Two-phase commit:** a protocol in which a coordinator first asks all participants to prepare and then tells them all to commit.

### Check yourself

**1. What is Postgres's default isolation level, and can write skew happen at it?**
Read committed. Yes.

**2. One product row receives 1,000 purchase attempts a second. Which is better: `SELECT ... FOR UPDATE`, then app logic, then `UPDATE`, or a single conditional `UPDATE`?**
The single conditional update. It holds the row for one statement and not for several round trips.

**3. Why can't a transaction cover "charge the card at Stripe and insert the order"?**
Stripe is outside your database and cannot be rolled back by it. You need idempotency and a compensating refund, or a saga.
