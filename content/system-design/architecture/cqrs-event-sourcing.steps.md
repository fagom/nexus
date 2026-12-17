## 1
### One table, pulled in two directions

You are building the wallet for a payments app. People add money, spend it and look at their balance. The obvious schema:

```sql
CREATE TABLE wallets (
  user_id bigint PRIMARY KEY,
  balance bigint NOT NULL CHECK (balance >= 0)
);
```

Top up: `balance = balance + 500`. Pay: `balance = balance - 120`. It works and you ship it.

### Then the questions start arriving

**A customer emails:** *"My balance is ₹380 and I'm sure it should be ₹880."*
You look at the row. It says 380. **That is all it says.** How it came to be 380 was overwritten, one update at a time. You cannot tell them whether they are right.

**The product team wants a history screen**, with each payment, the merchant's name and logo and a monthly total. That is a join over several tables plus aggregation, on every open of the screen.

**Finance wants a daily ledger**: total money in and out, per day, per payment method. A heavy query over everything, running against the same database that is trying to approve a coffee purchase in 100 ms.

**The auditor asks:** *"What was this customer's balance at 11:59 pm on March 31st?"* You have today's balance. **You have no way of answering.**

### Sort the problems into two piles

They feel like one problem, "the schema isn't good enough". They are two.

**Pile 1: we destroy information.** The customer's dispute and the auditor's question fail because an `UPDATE` replaces the old value. The *history* is gone.

**Pile 2: reads and writes want different shapes.** The history screen wants wide, pre-joined rows. Finance wants daily sums. Approving a payment wants one small row, locked briefly and checked strictly.

| | The payment (write) | The history screen (read) |
|---|---|---|
| Cares about | **Correctness**: never go below zero | **Speed**: render in 100 ms |
| Wants data | Small and normalised | Wide and pre-joined |
| Happens | 500 times a second | 20,000 times a second |
| Can tolerate staleness? | **No** | Yes, a second or two |

A schema tuned for either column is poor at the other, and most applications live with a compromise between them.

### Two ideas, one for each pile

This lesson's title names two patterns, and they map onto the two piles:

- **Event sourcing** solves pile 1: **store what happened**, and derive the balance from it.
- **CQRS** solves pile 2: **use one model for writing and separate models for reading.**

They are often mentioned in one breath and they are **independent.** You can have either without the other. Keeping that straight will make you sound clearer than most people who discuss them.

### A warning before we start

These are among the most over-applied patterns in software. For a to-do app, a CMS or most internal tools, **an ordinary table with ordinary updates is right** and everything in this lesson would be a mistake. A wallet, where history *is* the product, is a case where they earn their keep. The last step is about telling the difference.

### Reading the diagram

An app on the left, and on the right: an append-only event store at version 412 and two things that screens want, balances and history pages. Nothing connects them yet.

### What an interviewer will push on

*"Design a wallet or ledger service."* Before any event sourcing talk, say that money should be recorded as immutable entries and not as an updated balance, because disputes and audits need the history. That is the underlying insight, and double-entry bookkeeping has applied it for five centuries.

> **New words**
> - **Normalised / denormalised:** each fact stored once and joined when needed / facts copied together into the shape a particular read needs.
> - **Audit:** an examination of records to verify what happened.

### Check yourself

**1. A row holds `balance = 380`. Name a question about this wallet that the row can never answer.**
Anything about the past: how it got to 380, or what the balance was last March.

**2. Why is one schema a compromise for both approving payments and rendering a history screen?**
Approval wants a small, strictly consistent row. The screen wants wide, pre-joined data and tolerates slight staleness.

## 2
### Turn it inside out

Here is the wallet of a customer called Meera. The conventional database holds this:

```
balance: 380
```

An event-sourced one holds this:

```
#  when         event
1  2 Mar 09:14  MoneyDeposited   +1000   via UPI
2  2 Mar 13:02  MoneyWithdrawn   -120    Third Wave Coffee
3  9 Mar 20:41  MoneyWithdrawn   -600    BookMyShow
4  9 Mar 20:55  MoneyRefunded    +600    BookMyShow, show cancelled
5  1 Apr 08:30  MoneyWithdrawn   -900    Airtel
```

**There is no balance column.** The balance is what you get by going down the list and adding: 1000 − 120 − 600 + 600 − 900 = **380.**

That is event sourcing. **The events are the data. The current state is a calculation over them.**

It is the difference between being told the score of a match and having the list of goals. From the goals you can always get the score. From the score you can never get the goals.

### Look at what just became easy

- *"My balance should be 880."* → Read her five events with her. Ah, the Airtel bill on April 1st
- *"What was her balance on March 31st?"* → **Add up events 1 to 4: 880.** Stop before April
- *"Why did her balance go up on March 9th?"* → Event 4. A refund
- *Fraud team: "who withdrew and re-deposited the same amount within 20 minutes?"* → A query nobody planned for, answerable

### How a write happens

A request arrives: **Meera wants to pay ₹500.** Notice the distinction in words:

- `PayMerchant` is a **command.** A request, in the imperative. **It may be refused.**
- `MoneyWithdrawn` is an **event.** A fact, in the past tense. **It has happened and cannot be refused.**

Between them sits the code that decides:

```python
def pay(wallet_id, amount, merchant):
    events = store.load(wallet_id)
    balance = sum(e.delta for e in events)

    if balance < amount:
        raise InsufficientFunds()

    store.append(
        wallet_id,
        MoneyWithdrawn(-amount, merchant),
        expected_version=len(events),
    )
```

Her balance is 380, so this raises and **nothing is written.** Had it been 1,000, one event would be appended.

### The one line that keeps it correct

`expected_version=len(events)`. Ask what happens without it, when she taps Pay on her phone and her laptop in the same instant, with a balance of 600:

1. Request A loads 5 events, sees 600, decides 500 is fine
2. Request B loads the same 5 events, sees 600, decides 500 is fine
3. Both append. **She has spent 1,000 of her 600**

With the expected version, each append says *"add this as event 6, provided the stream still has 5."* **A succeeds. B's append is refused**, because there are now 6. B reloads, sees 100 and declines. This is optimistic concurrency, and in Postgres it is just a unique constraint on `(wallet_id, version)`.

### You never edit an event

Suppose event 2 was a bug and she was charged ₹120 for a coffee she never bought. You do not delete event 2. **You append a correcting event**: `MoneyRefunded +120, reason: duplicate charge`. The mistake and its correction are both part of the record. This is exactly what an accountant does with a ledger.

### "Isn't replaying all events slow?"

For Meera's five, no. For a merchant with four million, yes. The fix is a **snapshot**: periodically store *"as of event 3,999,000, the balance was X"*, and replay only what came after. It is a cache of the calculation and can be thrown away and rebuilt.

### Reading the diagram

The app sends a TopUp to a command handler labelled "checks invariants", and the handler appends to the event store, which is at version 412. All writes go down that one path. Reading comes next.

### What an interviewer will push on

*"In an event-sourced wallet, how do you prevent a negative balance under concurrent requests?"* Optimistic concurrency on the stream version: load, check, append with the expected version and retry on conflict. State that the check and the append are made safe by the version check, since on its own the check is a race.

> **New words**
> - **Event sourcing:** storing every change as an immutable event and deriving current state from them.
> - **Command:** a request for something to happen, which may be rejected.
> - **Invariant:** a rule that must always hold, such as a balance not going below zero.
> - **Snapshot:** a saved copy of derived state at a known event, to avoid replaying from the start.

### Check yourself

**1. Events for a wallet are +500, −200, +50. What is the balance, and where is it stored?**
350. It is not stored as such. It is computed from the events, possibly starting from a snapshot.

**2. A customer was charged twice by mistake. How is it fixed in an event-sourced system?**
Append a compensating event, such as a refund. Existing events are not edited or deleted.

## 3
### A new problem of our own making

We have a perfect record. Now open the app's home screen, which needs to show Meera's balance. To get it, we must **load and add up her events.** The history screen needs them joined with merchant logos. Finance wants daily totals **across every wallet in the company**, which would mean replaying billions of events.

An event log is excellent for writing to and terrible for asking questions of.

### So keep the answers ready

The idea: **have a program listen to the events and maintain ordinary tables, each shaped for one screen.** Such a program is called a **projector**, and the table it maintains is a **read model**, or projection.

For the home screen:

```python
@on(MoneyDeposited, MoneyWithdrawn, MoneyRefunded)
def update_balance(event):
    db.execute("""
        INSERT INTO balances (wallet_id, amount)
        VALUES (%(id)s, %(delta)s)
        ON CONFLICT (wallet_id)
        DO UPDATE SET amount = balances.amount + %(delta)s
    """, id=event.wallet_id, delta=event.delta)
```

*Every time money moves, adjust the number.* Now the home screen is `SELECT amount FROM balances WHERE wallet_id = 7`. One indexed row, under a millisecond.

### Follow one event fan out

Meera tops up ₹500. One event is appended: `MoneyDeposited +500`. **Three projectors hear it**, and each does something different:

| Projector | Table it maintains | What it does with this event |
|---|---|---|
| Balances | `wallet_id → amount` | 380 → **880** |
| History pages | One display-ready row per movement | Inserts *"Added via UPI, +₹500, 17 Dec, 7:04 pm"* with the UPI icon |
| Daily ledger | `date, method → total` | Adds 500 to *17 Dec, UPI, in* |

**One fact, three shapes.** Each screen reads a table that already looks like the screen.

### This is where CQRS comes in

The name is a mouthful for a simple idea. **Command Query Responsibility Segregation**: the model you use to *change* things is separate from the models you use to *read* things.

- **Command side**: the handler and the event store. Strict, small and consistent.
- **Query side**: the projections. Wide, denormalised and fast.

### The superpower: they are disposable

This is the property that makes the design worth it. **A projection contains nothing that cannot be recomputed.** So:

**A bug.** The daily ledger has been counting refunds as income for a month. Fix the projector, **drop the table and replay the events through it.** The table rebuilds itself, correct, back to the first day.

**A new feature.** Product wants "spending by category, with a chart, for the last two years". Write a new projector, run it over history and **on launch day the chart already has two years in it.** In a conventional system that data would have started accumulating today.

**A better store.** History search would work better in Elasticsearch? Write a projector that fills Elasticsearch. Nothing else changes.

### What projectors must get right

They are event consumers, so the rules from the queues and pub/sub lessons apply:

- **Idempotent.** The balance projector above *adds*. If it sees the same event twice, the balance is wrong. It must record the last event number it applied, **in the same transaction** as the update, and skip anything at or below it.
- **In order, per wallet.** Partition by wallet id.
- **Monitored for lag.** If a projector stops, its screen silently freezes in the past.
- **No side effects during replay.** A projector that sends "you received ₹500" emails would, when replayed, **email every customer about every top-up of the last two years.** Keep notifications in a separate consumer that is never replayed.

That last one has happened to real teams and is a memorable thing to mention.

### Reading the diagram

The event store now feeds a box of projectors, and the projectors feed three tables: balances, history pages and daily ledger. Writes enter on one side. Each kind of read has its own destination on the other.

### What an interviewer will push on

*"A projection is corrupted in production. What do you do, and what do users see meanwhile?"* Build a new copy alongside it by replaying events into a new table, verify it and switch reads over atomically. Do not truncate the live one, or users see empty or partial balances for the duration of the replay.

> **New words**
> - **CQRS:** command query responsibility segregation. Using separate models for writes and for reads.
> - **Projection (read model):** a table or index derived from events, shaped for a particular query.
> - **Projector:** the consumer that builds and maintains a projection.

### Check yourself

**1. You need a new report over the last three years of activity. What do you do in this architecture?**
Write a new projector and replay the event history through it.

**2. A balance projector processes the same deposit event twice. What happens, and how is it prevented?**
The balance is too high. Track the last applied event number in the same transaction as the update and skip events already applied.

## 4
### The read path, and the second it is wrong

Reading is now almost boring. The app calls a query API, the query API does a single lookup in the relevant projection and returns it. It never touches the event store, and it can be scaled, cached and replicated on its own: **20,000 reads a second against the query side, without adding any load to the part of the system that approves payments.**

There is one catch, and it is the thing that will bite you first.

### Meera tops up

Watch it in slow motion. Her balance is ₹380.

| Time | What happens |
|---|---|
| 19:04:11.000 | She taps **Add ₹500** |
| 19:04:11.020 | Command handler appends `MoneyDeposited +500`. **Committed** |
| 19:04:11.025 | The app receives "success" |
| 19:04:11.040 | **The app reloads her balance.** Query API reads the projection: **₹380** |
| 19:04:11.350 | The balance projector processes the event. Projection: ₹880 |

At 40 milliseconds, **she is told her top-up succeeded and shown that it did not.** She has just put money into an app and the app says she has not. A meaningful number of people will tap Add again.

Nothing malfunctioned. **The projection is updated asynchronously, so it is briefly behind.** This is eventual consistency, and in this architecture it is permanent: the gap is usually a fraction of a second and it is never zero.

### Ways to handle it

**1. Return the new state from the write.** The command handler already knows the answer, so tell the client:

```json
{
  "status": "ok",
  "balance": 880,
  "version": 413
}
```

The app displays 880 from this response and does not reload. **This is the simplest fix and usually the best one.**

**2. Wait for the projection to catch up.** The write returned `version: 413`. The next read says *"I need at least version 413"*:

```http
GET /wallets/7/balance
X-Min-Version: 413
```

If the projection is at 412, the query API waits a moment, up to a limit. This works across screens, at the cost of some plumbing.

**3. Update the UI optimistically.** Show 880 the moment she taps and reconcile when the server responds. It feels instant. For money, show it as *pending* until confirmed.

**4. Update that one projection synchronously**, in the same transaction as the event. It removes the lag for that screen and gives up some of the independence. A perfectly reasonable choice for the single most sensitive read model.

### Who is allowed to read stale data?

It helps to go screen by screen:

| Read | A second stale? |
|---|---|
| Finance's daily ledger | Fine |
| Spending-by-category chart | Fine |
| History page, scrolling last month | Fine |
| **Her balance, right after she changed it** | **Not fine.** Use 1 or 2 |
| **"Can she afford this ₹500 payment?"** | **Must never use a projection** |

### The last row is the important one

It is the mistake that turns a UX wrinkle into lost money. It is very natural to write:

```python
if balances_projection.get(wallet) >= amount:   # WRONG
    store.append(MoneyWithdrawn(-amount))
```

The projection may not yet include a withdrawal from 200 ms ago. **She can spend the same ₹380 twice.** Decisions are made on the command side, from the event stream itself, with the version check from step 2.

The rule, in one line: **projections are for showing. The event stream is for deciding.**

### Reading the diagram

A query API has been added, between the app and the projections. Trace the two loops separately. A write goes app, command handler, event store. A read goes app, query API, projection. **They meet only through the projectors, and that meeting takes time.**

### What an interviewer will push on

*"Users report that after renaming their profile, the old name shows until they refresh."* Recognise read-after-write against an asynchronous read model. Offer the cheap fix, return the updated resource from the write and render that, and the more general one, a minimum-version token on subsequent reads.

> **New words**
> - **Eventual consistency:** read models catch up with writes after a delay and are not guaranteed to be current at any given instant.
> - **Read-after-write:** reading data immediately after writing it, and expecting to see the write.
> - **Optimistic UI:** showing the expected result of an action before the server confirms it.

### Check yourself

**1. A top-up succeeded and the balance screen shows the old amount for half a second. Is something broken?**
No. The projection lags the event store. Show the balance returned by the write, or wait for the projection to reach that version.

**2. Why must a sufficient-funds check not read the balances projection?**
It may not include very recent withdrawals, so the check can pass when the money is already spent. Check against the event stream with a version guard.

## 5
### The bill, and who should pay it

The wallet now has an audit trail, fast screens and the ability to answer questions nobody has asked yet. It is an attractive design, which is the danger. This step is what it costs.

### Five things that will happen to you

**1. Events are for ever, and your understanding is not.** In year three you realise `MoneyWithdrawn` should have carried a currency. You have 400 million events without one, and you cannot edit them. So every consumer needs code that says *"if this is an old event, assume INR"*, **permanently.** This is schema evolution, and you accumulate it for the life of the system.

**2. "Delete my data."** A customer invokes their right to erasure. Your foundation is an immutable log containing their name and their merchants, plus a dozen projections and backups. The usual technique is **crypto-shredding**: encrypt personal fields with a key per customer and destroy the key. It works, and it had to be designed in from the start.

**3. Replays get long.** "Just rebuild the projection" is wonderful at 4 million events and takes **two days** at 4 billion. You end up building snapshots, parallel replay and a way to run it without affecting production.

**4. Debugging changes shape.** "Why does this screen show 880?" used to be: look at the row. Now it is: look at the projection, check the projector's position, read the events, check for a poison event and check the projector's version. Support tooling has to be built.

**5. Hiring and onboarding.** Every new engineer must learn a model that is unlike most of what they have done. Features that would be an afternoon with a normal table take a week until they have.

### So, when?

A test with four questions. **Event sourcing earns its cost when most of these are yes.**

1. **Is the history itself valuable to the business?** Ledgers, orders with legal weight, medical records.
2. **Will you be asked to explain or audit past states?**
3. **Do you need several very different views of the same facts**, and expect to need new ones?
4. **Is there a team that can carry the operational weight for years?**

Run it:

| System | Verdict |
|---|---|
| A wallet or bank ledger | **Yes.** History is the product |
| Insurance claims with regulatory audits | **Yes** |
| An e-commerce product catalogue | No. Nobody needs every past value of a description |
| User settings | **Definitely not** |
| An internal admin tool | **Definitely not** |
| Most CRUD APIs | No |

### The cheaper options, which are often the right answer

This is the part that shows judgement. Between "one table with updates" and "full event sourcing and CQRS" there are several steps:

| You want | Cheapest thing that gives it |
|---|---|
| To know who changed what and when | **An audit table**, written in the same transaction |
| Money you can reconcile | **An append-only ledger table** plus a balance column, updated together. Ordinary SQL |
| A fast screen over complex data | **A materialised view or a summary table** |
| Fast search while writing to Postgres | **CQRS without event sourcing**: Postgres for writes, a search index fed by change data capture |

Look at the second row. **For many wallets this is the whole answer**, and it has the history without the framework:

```sql
BEGIN;
UPDATE wallets SET balance = balance - 120
  WHERE user_id = 7 AND balance >= 120;
INSERT INTO ledger (user_id, delta, reason)
  VALUES (7, -120, 'Third Wave Coffee');
COMMIT;
```

History, a current balance, strong consistency and no projectors at all. (The application checks that the update affected a row before committing.)

And the fourth row is worth remembering: **CQRS without event sourcing is common and much cheaper.** Any system with a primary database and a search index fed from it is already doing it.

### How to say it in an interview

> "For the wallet I want immutable history, since we'll have disputes and audits. The simplest design that gives me that is a ledger table written in the same transaction as the balance. I'd move to full event sourcing with projections if we needed many evolving read models over the history, and I'd be accepting schema evolution for ever, erasure via per-user keys and eventually consistent reads. I wouldn't use either for user settings."

It names the requirement, offers the simple design first, states the trigger for the complex one and lists its price. **Declining to use the fashionable pattern, with reasons, is one of the stronger things you can do in a system design interview.**

### Reading the diagram

The complete architecture: command handler, event store, projectors, three read models and a query API. Count the boxes. Then compare it with a wallets table and a ledger table in one Postgres. Both can run a wallet, and you should now be able to say what the extra boxes are buying.

### What an interviewer will push on

*"A colleague proposes event sourcing for the whole company's platform. Respond."* Scope it down. Ask which domains need history and multiple evolving views, probably a few, and use it there. For the rest, ordinary tables with an outbox give reliable events to other services at a fraction of the cost.

> **New words**
> - **Schema evolution:** changing the structure of data over time while old records remain readable.
> - **Crypto-shredding:** making data permanently unreadable by destroying the key it was encrypted with.
> - **Materialised view:** a query result stored as a table and refreshed, to make reads fast.

### Check yourself

**1. A team wants an audit trail of admin actions in an internal tool. Event sourcing?**
No. An audit table written in the same transaction as the change does the job.

**2. Name one example of CQRS without event sourcing.**
Writing orders to Postgres and serving order search from Elasticsearch, kept up to date by change data capture.

**3. What makes deleting a user's personal data hard in an event-sourced system, and what is the usual answer?**
Events are immutable and copied into projections and backups. Encrypt personal fields with a per-user key and destroy the key to erase them.
