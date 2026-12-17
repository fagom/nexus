## 1
### 12:00:00

A singer announces one night in Mumbai. The stadium holds **50,000 people.** Tickets go on sale at noon on Saturday.

At 11:59, **two million people are looking at the page**, many of them in three browser tabs. At 12:00:00 they all press the same button. By about 12:20 it will be over, **and 1,950,000 of them will not have a ticket**, whatever we build.

That last clause is worth holding on to. This is an unusual design problem because **most users must fail**, and the quality of the system is in how they fail, and in never getting the successful ones wrong.

### Requirements

Two are absolute, and the step names both:

- **Never sell a seat twice.** Seat B-14 goes to one person. Two people arriving at the gate with a valid ticket for the same chair is the unforgivable outcome
- **Be fair.** The person with the fastest script should not take everything while ordinary people stare at an error page

And the ordinary ones:

- Choose seats from a map, **hold them while paying** and get a ticket
- A seat abandoned during checkout **goes back on sale**
- The rest of the site keeps working, **including sales for other events**

### Numbers

```
people at opening                2,000,000
if each sends 3 requests
in the first 10 seconds          ≈ 600,000 requests per second

seats                            50,000
average seats per order          2.5
successful orders, in total      ≈ 20,000
```

Look at the first and last results together. **Six hundred thousand requests a second are arriving, to produce twenty thousand purchases.** Over twenty minutes, twenty thousand orders is **about 17 a second.**

So there are two completely different problems here, and it helps to name them separately from the start:

| | The crowd | The sale |
|---|---|---|
| Size | **600,000 requests/s** | **Tens of orders/s** |
| Problem | Survive it | **Be exactly right** |
| Solution will look like | A waiting room | A database transaction |
| Steps | 2, 3, 7 | 4, 6, 8 |

### The data is small

One more observation that simplifies a great deal:

```sql
CREATE TABLE seats (
  event_id  bigint      NOT NULL,
  seat_id   text        NOT NULL,   -- 'B-14'
  status    text        NOT NULL,   -- free | held | sold
  held_by   text,
  held_until timestamptz,
  PRIMARY KEY (event_id, seat_id)
);
```

**Fifty thousand rows.** A few megabytes. The entire contested state of this event fits in the memory of a phone. Nobody needs a big data system. **We need one ordinary relational database to be correct, and we need to stop two million people from touching it at once.**

And because nothing about tonight's show in Mumbai relates to a play in Pune, **the table shards naturally by event.**

### The life of a seat

```
          hold                  pay
  free ──────────▶  held  ──────────▶  sold
    ▲                 │
    └─────────────────┘
      expires, or buyer gives up
```

Three states. **`held` is the interesting one**: it exists because paying takes a human two minutes, and during those two minutes the seat must be neither available to others nor committed.

### Scope

In: the on-sale, seat selection, holds, payment. Out unless asked: search, resale, dynamic pricing and scanning at the gate. General admission, with no seat numbers, is a simpler variant in which the contested state is a counter.

### Reading the diagram

Three boxes: **2M fans**, a **booking service** marked *conditional update* and **seats, sharded by event.** There is one arrow, *hold seat.* Look at the sizes on either end of the system, two million on the left and fifty thousand rows on the right, and notice that nothing yet stands between them. That is the next step.

### What an interviewer will push on

*"Design Ticketmaster."* Split it early into the crowd and the sale. The crowd is a traffic problem solved with a waiting room and admission control. The sale is a small correctness problem solved with conditional updates and expiring holds in a relational database.

> **New words**
> - **On-sale:** the moment tickets for an event become available for purchase.
> - **Hold:** a temporary, exclusive reservation of a seat while the buyer completes payment.

### Check yourself

**1. 1 million people each refresh twice in the first 5 seconds. How many requests a second is that?**
400,000.

**2. Why is this not a "big data" problem?**
The contested state is tens of thousands of rows. The challenges are the traffic spike and correct concurrent updates.

## 2
### Watch it fall over

Before designing the fix, it is worth narrating the failure properly. Suppose we built a perfectly reasonable booking site, with 100 app servers behind a load balancer and a good Postgres, and it is now **12:00:00.**

**12:00:00.** 600,000 requests a second arrive. The app servers can handle perhaps 50,000 between them. The rest begin queueing in connection backlogs.

**12:00:02.** The requests that got through all want the seat map, so **tens of thousands of queries a second read the same 50,000 rows.** The database's connection pool is exhausted. App servers block waiting for a connection.

**12:00:05.** People who got a map click the best seats. **Which are the same seats, for all of them.** Eight thousand transactions are trying to update row `A-1`. They queue on its row lock, each holding a database connection while it waits.

**12:00:11.** Page loads are now taking over 10 seconds. **What does a person do when a page hangs during an on-sale?** They press refresh. So does everyone. **Traffic doubles**, and every abandoned request is still being processed.

**12:00:30.** Health checks time out, because the app servers are saturated. The load balancer marks them unhealthy and **removes them, sending their traffic to the servers that are left.** Those fall faster.

**12:01:10.** The site is down. **Seats sold: 312.** Some people were charged and received an error. The clip of the error page has 40,000 reposts.

### Name what happened

Each line was a mechanism with a name, and naming them is what turns a story into an analysis:

| What we saw | The mechanism |
|---|---|
| Everyone wants row `A-1` | **Lock contention** on a hot row |
| Connections held while waiting | **Resource exhaustion**: waiting work consumes the pool |
| Slow pages cause refreshes | **A retry storm** |
| Removing servers made it worse | **A cascading failure** |
| It stayed down after the first spike | **A metastable failure**: the retries alone sustained the overload |

### Why "add more servers" does not save it

It is the first suggestion, and it deserves a real answer.

- **The spike is near-vertical.** From quiet to peak in one second. Autoscaling takes minutes to notice and start machines. It would finish scaling after the sale had failed
- **Pre-scaling the app servers moves the problem.** Ten times as many app servers will deliver ten times as many queries **to the same database**
- **The database cannot be scaled out of a hot row.** Every transaction for seat `A-1` must serialise, whatever hardware it runs on
- **And there is no point.** Recall the other number: **the sale needs about 17 orders a second.** Building capacity for 600,000 requests a second in order to complete 17 orders a second is solving the wrong problem

### What the numbers suggest instead

The system can comfortably serve, say, **5,000 people actively choosing and buying at once.** The difficulty is that two million want to be those people simultaneously.

So the design question changes from *"how do we handle two million people?"* to:

> **How do we let only as many people in as we can serve, and keep the rest waiting somewhere cheap?**

That reframing is the most valuable sentence in the lesson. A nightclub with a capacity of 500 does not respond to a crowd of 5,000 by building more dance floor. **It has a door and a queue.**

### Reading the diagram

The same three boxes. Run the minute above through them: which box hurts at 12:00:02, which at 12:00:05 and which at 12:00:30? Then find the place where you would want to put a door.

### What an interviewer will push on

*"Why not just autoscale for the on-sale?"* The spike arrives in a second, faster than scaling can react, and the bottleneck is contention on the same rows, which more servers make worse. The fix is admission control: limit how many users reach the booking path at once.

> **New words**
> - **Lock contention:** many transactions waiting to modify the same data.
> - **Cascading failure:** a failure that increases load on the remaining components and causes them to fail in turn.
> - **Metastable failure:** an overload that sustains itself, often through retries, after its original trigger has passed.

### Check yourself

**1. During an overload, the load balancer removes servers that fail health checks. Why can that make things worse?**
Their traffic moves to the remaining servers, which are already saturated, so those fail too.

**2. A team proposes tripling the number of app servers for the on-sale. What is the main objection?**
The bottleneck is the database and contention on popular seats. More app servers send more concurrent work to the same place.

## 3
### A door, and a queue outside it

We want at most a few thousand people in the booking flow at once, and everyone else waiting somewhere that cannot fall over. That is a **virtual waiting room.**

### The experience

It is easiest to describe from a fan's side. Divya opens the page at 11:47.

- **11:47.** *"Tickets go on sale at 12:00. You're in the waiting room. Everyone here at noon gets an equal chance."*
- **12:00:00.** *"You're number 38,214 in the queue. Estimated wait: 9 minutes."*
- **12:06.** *"Number 11,902. About 3 minutes."*
- **12:09.** *"It's your turn. You have 10 minutes to choose your seats."*
- She is now on a fast, responsive seat map, **as if nobody else existed**

That is a much better product than the previous step's error page, even for the people who will not get tickets.

### Randomise at the start

The first design decision is how positions are assigned. **"First come, first served" sounds fair and is not**, when "first" is decided in milliseconds: it rewards scripts, fibre connections and living near a data centre.

So **everyone who arrives before noon is given a random position at noon.** Arriving at 11:30 or at 11:59 makes no difference, which also removes the incentive to hammer the site early. People who arrive after noon join the back, in order.

### Waiting must cost us almost nothing

Two million people will sit on this page for twenty minutes, so it must not involve our booking servers or our database at all.

- **The page is static**, served by the CDN
- **The one dynamic fact** is "which position are we admitting now?", a single number, the same for everybody. It is **served from the CDN with a TTL of a few seconds**
- Each browser compares that number with its own position locally

So two million waiting people generate, at the origin, **a trickle of requests for one cached number.**

### The ticket to get in

When Divya's number comes up, she needs something that proves it, **and it must not be something she could have made herself.** The waiting room issues a **signed token**:

```python
def issue(event_id, user_id):
    payload = f"{event_id}|{user_id}|{int(now()) + 600}"
    sig = hmac.new(SECRET, payload.encode(),
                   "sha256").hexdigest()
    return f"{payload}|{sig}"
```

*This user may use the booking flow for this event, until ten minutes from now*, plus a signature that only our secret can produce.

The booking service checks it on every request:

```python
def admitted(token, event_id, user_id):
    payload, _, sig = token.rpartition("|")
    good = hmac.new(SECRET, payload.encode(),
                    "sha256").hexdigest()
    if not hmac.compare_digest(sig, good):
        return False
    ev, who, expires = payload.split("|")
    return (ev == event_id and who == user_id
            and int(expires) > now())
```

Notice that **verification is a calculation and needs no lookup.** No session store, no database call. Every booking server can check it independently in microseconds. Without a valid token, a request is turned away at the edge, **so someone who finds the booking URL and skips the queue gets nothing.**

### The questions that follow

Each has a short answer, and interviewers tend to walk through them:

| Question | Answer |
|---|---|
| She opens five tabs for five positions | **One position per account**, or per verified phone number |
| She shares her token with a friend | It is **bound to her user id** |
| She closes the laptop at number 30,000 | Her position is in a cookie. **She keeps it** |
| She is admitted and wanders off | **The token expires**, and capacity goes to the next person |
| Bots create 100,000 accounts | Bot detection before the queue, verified accounts, **a cap on tickets per card.** It is an arms race, and say so |
| Seats run out at number 24,000 | **Tell everyone behind.** Do not let 1.9 million people wait an hour for nothing |

### How fast to open the door

The rate of admission is the control that protects everything behind it. Admit 500 a minute, watch the booking path, adjust. How to choose that number is step 7. For now: **it is a dial, held by us, and it can be turned to zero.**

### Reading the diagram

A new box between the fans and the booking service: **waiting room, signed tokens.** The arrow out of it is labelled **admitted.** The width of the system has changed at that box: two million on the left, a few thousand on the right. Narrate Divya's twenty minutes along it.

### What an interviewer will push on

*"How do you handle millions of users hitting the site at once?"* A virtual waiting room: a static page from the CDN, random positions at opening and admission at a controlled rate with a signed, expiring token that the booking service verifies without a lookup.

> **New words**
> - **Admission control:** limiting how much work is allowed into a system so that it stays within capacity.
> - **Signed token:** data with a cryptographic signature, which a server can verify without storing it.

### Check yourself

**1. Why assign queue positions randomly to everyone present at opening time?**
Ordering by arrival time rewards scripts and fast connections and encourages people to hammer the site. Random assignment gives everyone present an equal chance.

**2. Why use a signed token for admission and not a row in the database?**
A signature can be verified by any server with no lookup, so checking admission adds no load to the database.

## 4
### Seat B-14

Divya is in. So are 5,000 others. She taps seat **B-14.** In the same quarter of a second, **so does a man called Faisal.**

This step is the correctness core of the whole design, and it fits in one SQL statement.

### The version with the bug

It is worth writing the wrong one first, because it looks fine:

```python
seat = db.get(event, "B-14")
if seat.status == "free":
    db.update(event, "B-14", status="held", held_by=user)
    return "It's yours for 10 minutes"
```

Run Divya and Faisal through it:

| Time | Divya's request | Faisal's request | B-14 |
|---|---|---|---|
| .210 | reads: `free` | | free |
| .212 | | reads: `free` | free |
| .215 | writes: held by Divya | | held, Divya |
| .217 | | writes: held by Faisal | **held, Faisal** |
| | *"It's yours"* | *"It's yours"* | |

**Both were told they have the seat.** Both will pay. This is check-then-act, and it will happen hundreds of times in the first minute of an on-sale, because the whole point of an on-sale is that people want the same seats at the same moment.

### Put the check inside the write

```sql
UPDATE seats
SET    status = 'held',
       held_by = 'divya',
       held_until = now() + interval '10 minutes'
WHERE  event_id = 881
AND    seat_id  = 'B-14'
AND    status   = 'free';
```

Read the last line. **"Make it hers, but only if it is still free."** The database locks the row, so the two statements run one after the other:

- Divya's runs first. The row is free. **1 row updated.** She has it
- Faisal's runs a moment later. The row is now held, so the `WHERE` does not match. **0 rows updated**

The application looks at the count:

```python
n = db.execute(HOLD_SQL, event, seat, user)
if n == 1:
    return Held(seat)
return Taken(seat)       # "Someone just got this one. Try B-15?"
```

**Exactly one buyer succeeds, however many try.** No distributed lock, no queue, no Redis. It is the same compare-and-set that assigned a driver in the ride-hailing lesson.

### Holds must expire

Divya has B-14 for ten minutes. Then her phone dies. **If nothing releases it, B-14 is unsold for ever**, and after an on-sale with thousands of abandoned carts, the show is "sold out" with 3,000 empty chairs.

The natural idea is a cleanup job that runs every minute and frees expired holds. Now think about the day that **the job crashes, or falls behind, or was never deployed.** Seats stay locked, and nobody can buy them.

The callout has the better answer: **make expiry part of the condition.**

```sql
UPDATE seats
SET    status = 'held',
       held_by = :user,
       held_until = now() + interval '10 minutes'
WHERE  event_id = :event
AND    seat_id  = :seat
AND   (status = 'free'
   OR (status = 'held' AND held_until < now()));
```

*You may take this seat if it is free, **or if somebody's hold on it has run out.*** Divya's hold ends at 12:19:00. At 12:19:01, Faisal's tap succeeds, **with no job having run at all.** An expired hold is free, by definition, at the moment anyone asks.

You can still have a tidy-up job for the look of the data. **Correctness no longer depends on it.** That distinction, a mechanism you need against a mechanism that is merely nice, is a good one to articulate.

Note also whose clock is used: **`now()` is the database's.** One clock decides.

### Several seats at once

Faisal wants C-7, C-8 and C-9, together or not at all. **All three in one transaction**, and roll back unless all three rows matched:

```python
with db.transaction() as tx:
    n = tx.execute(HOLD_MANY_SQL, event, seats, user)
    if n != len(seats):
        raise Rollback()      # give back the ones we did get
```

A detail for the deep dive: **acquire them in a consistent order**, such as sorted by seat id. Otherwise one transaction locking C-7 then C-8 and another locking C-8 then C-7 can deadlock.

### "Why not a lock in Redis?"

It is a common suggestion. It works most of the time, and it introduces a second system whose state must agree with the database: the lock can expire while the holder is paused, or Redis can fail over and forget it. **The seat row is already the thing we are protecting, and the database can protect it itself.** Prefer the answer with one source of truth.

### Reading the diagram

The label on the booking service has said it from the start: **conditional update.** And the arrow to the seats table, *hold seat*, is this one statement. Act out 12:00:14 with Divya and Faisal, and say which component decides who wins.

### What an interviewer will push on

*"Two users click the same seat at the same time. What happens?"* Both issue a conditional update that only matches a free seat or an expired hold. The database serialises them, one updates a row and the other updates none and is told the seat is taken. Holds carry an expiry that is checked in the same condition.

> **New words**
> - **Conditional update:** a write that is applied only if the current data satisfies a stated condition.
> - **Check-then-act race:** a bug in which state is checked and then acted on in separate steps, allowing it to change in between.
> - **Deadlock:** two transactions each waiting for a lock held by the other.

### Check yourself

**1. A conditional update to hold a seat reports 0 rows affected. What does the application do?**
Tell the user the seat was just taken and offer another. It must not retry the same seat blindly or assume success.

**2. The job that cleans up expired holds has been broken for a week. Can buyers still get seats whose holds expired?**
Yes, if expiry is part of the hold condition. An expired hold matches the `WHERE` clause like a free seat.

## 5
### The map is a lie, and that is fine

When Divya is admitted, she sees this:

```
              STAGE
   A  ■ ■ ■ ■ ■ ■ ■ ■ ■ ■
   B  ■ ■ ■ □ ■ ■ □ □ ■ ■        ■ taken
   C  □ □ ■ ■ □ □ □ □ □ ■        □ available
   D  □ □ □ □ □ □ □ □ □ □
```

A picture of which of 50,000 seats are free. This step is about where that picture comes from, and it contains a principle that is useful far beyond tickets.

### The expensive way

Every admitted user's browser asks the database for the state of every seat, and asks again every couple of seconds to stay current.

> 5,000 users × 50,000 rows ÷ 2 seconds = **125 million rows read per second**

from the same table on which we are trying to run conditional updates. **The map would take down the sale.**

### Ask what accuracy is worth

How correct does the picture need to be?

Suppose it is **perfectly** correct at the instant it is generated. It takes 100 ms to reach Divya. She looks at it for **eight seconds**, deciding between B-4 and C-5, texting her sister. During those eight seconds, during an on-sale, **hundreds of seats change state.**

**The map is out of date by the time a human acts on it, however it was produced.** No amount of engineering changes that. So spending heavily on making it exact buys nothing at all.

And correctness does not depend on it, because of step 4: **if she taps a seat that has gone, the conditional update says so.**

### So cache it, aggressively

Keep the availability picture in a cache, updated from the database's changes, and serve every user from that.

```
                       changes
  seats (database) ───────────────▶  seat map cache
        ▲                                  │
        │ hold: conditional update         │ picture, ~1 s old
        │                                  ▼
     "I'll take B-4"                   5,000 browsers
```

The shape of it:

- **The picture is compact.** One state per seat, so 50,000 seats is a few kilobytes as a bitmap
- **It is rebuilt or patched about once a second**, from a change stream
- **All 5,000 users are sent the same bytes**, so it can come from memory or a CDN
- Better still, **push the changes** over a WebSocket or server-sent events: *B-4 taken, C-5 taken*

The database now sees **only holds and purchases.** Reads for the map have gone to zero.

### The moment of truth

So there are two questions that sound alike, and they go to different places:

| Question | Answered by | May be wrong? |
|---|---|---|
| *"Which seats look free?"* | **The cache** | **Yes**, by a second or so |
| *"Can I have B-4?"* | **The database**, with a conditional update | **Never** |

That is the principle, and it is worth stating in general: **read for display from something fast and approximate, and re-check at the point of commitment against the source of truth.** It is how product pages show "3 left in stock", how flight search shows fares and how a food app shows a delivery estimate.

### Make losing pleasant

Since taps will sometimes fail, design that moment. Divya taps B-4 and it is gone.

- Bad: *"Error 409."*
- Good: **B-4 turns grey under her finger, B-7 next to it pulses and a line says "Someone just got that one. B-7 is free."**

And there is a product lever that reduces contention enormously: **a "best available" button.** *Give me two seats together, best I can get for ₹4,000.* The server picks them, so thousands of people are no longer fighting over the same visually attractive chair:

```sql
UPDATE seats SET status = 'held', held_by = :user,
       held_until = now() + interval '10 minutes'
WHERE (event_id, seat_id) IN (
  SELECT event_id, seat_id FROM seats
  WHERE event_id = :event AND status = 'free'
  ORDER BY rank
  LIMIT 1
  FOR UPDATE SKIP LOCKED
);
```

`SKIP LOCKED` is the interesting part: **if another transaction is in the middle of taking the best seat, do not wait for it, take the next best.** A hundred buyers at once get a hundred different seats, with no queueing on one row. It is a very good detail to know.

### Reading the diagram

A new box: **seat map cache**, fed from the seats table and serving back towards the users. There are now two paths to the word "seats": one for looking and one for taking. Trace each with Divya's thumb.

### What an interviewer will push on

*"Thousands of users are viewing the seat map and it changes constantly. How do you serve it?"* From a cache updated from the change stream, pushed to clients, accepting that it is slightly stale. The hold request is checked against the database, so staleness can cause a polite retry and never a double sale.

> **New words**
> - **Source of truth:** the one system whose data is authoritative.
> - **`SKIP LOCKED`:** a SQL option that skips rows locked by other transactions instead of waiting for them.

### Check yourself

**1. The seat map cache says C-9 is free and it was sold 800 ms ago. A user taps it. What happens?**
The conditional update on the database matches no rows, and the user is told it has just gone. No double sale is possible.

**2. Why does a "best available" option reduce database contention?**
The server can give different buyers different seats, using `SKIP LOCKED`, so they no longer compete for the same rows.

## 6
### The clock is running and money is moving

Divya holds B-7 until **12:19:00.** She presses Pay at 12:16. Now two systems are involved, ours and a payment provider, and a timer.

### The happy path, in order

```
12:09:00  hold B-7                    seats: held, divya, until 12:19
12:16:00  press Pay                   payments: created, key = order_5521
12:16:01  charge via PSP              
12:16:04  PSP: succeeded              
12:16:04  one transaction:            seats: sold
                                      payments: succeeded
                                      tickets: issued
12:16:05  "See you there, Divya"
```

The order is deliberate. **The seat is secured before any money moves**, so we never charge for a seat somebody else holds. And the seat becomes `sold` only **after** the money is confirmed.

### Selling is conditional too

The statement at 12:16:04 checks that the world is still as we expect:

```sql
UPDATE seats
SET    status = 'sold'
WHERE  event_id = 881
AND    seat_id  = 'B-7'
AND    status   = 'held'
AND    held_by  = 'divya';
```

*Sell it, if it is still held, by her.* **One row: issue the ticket. Zero rows: something happened while she was paying**, and we had better find out before printing anything.

### Paying must be idempotent

Everything from the payment lesson applies here, at its most stressful, because **this is a person who waited in a queue for nine minutes and is now frantically pressing a button.**

- One idempotency key per order, **so five presses are one charge**
- Our order id as the key to the PSP, **so our own retries are one charge**
- A timeout from the PSP means **unknown**, to be resolved by querying or by webhook
- Webhooks may arrive twice, so the transition to paid is a conditional update

```python
def on_payment_succeeded(order_id):
    with db.transaction():
        if not orders.mark_paid(order_id):
            return                        # duplicate webhook
        sold = seats.sell(order.seats, order.user)
        if sold == len(order.seats):
            tickets.issue(order)
        else:
            refunds.enqueue(order, reason="hold_lost")
```

### The bad path: paid, and the seat is gone

Look at the `else`. How can it be reached?

```
12:09:00  Divya holds B-7 until 12:19
12:18:52  she presses Pay
12:18:53  her bank shows an OTP screen. She looks for her phone
12:19:00  ── her hold expires ──
12:19:06  Faisal taps B-7. It matches "held and expired". He holds it
12:19:41  Divya enters the OTP. PSP: succeeded. ₹6,500 taken
12:19:41  sell B-7 where held_by = 'divya'  →  0 rows
```

**She has paid for a seat that Faisal now holds.**

There is one right thing to do at this point, and it is in the step: **refund her, automatically and immediately**, and tell her honestly. *"Your payment arrived after the seat was released, so we've refunded ₹6,500. Here are the closest seats still available."*

What we must **not** do is take the seat back from Faisal, or sell it to both. The invariant from step 1 outranks her disappointment.

Refunding correctly is the safety net. Making this path **rare** is step 8.

### Isolate the hot event

The callout. All through this on-sale, **the same platform is selling tickets for a comedy night in Kochi and a football match in Kolkata.** If they share a database, a connection pool and booking servers with the stadium show, **a fan of football cannot buy a ticket today because of a singer.**

So a known big event is given its own resources:

| | Shared | Dedicated for the on-sale |
|---|---|---|
| Seat data | Shards with many events | **Its own shard** |
| Booking servers | The common fleet | **Its own pool** |
| Waiting room | None needed | **Its own, with its own admission rate** |
| If it melts | **Everything melts** | **One event has a bad day** |

This is the bulkhead again, and it is easy here because events share no data. It also makes the on-sale **rehearsable**: the dedicated stack can be load tested on Wednesday.

### Reading the diagram

Two new boxes: **payment, idempotent** and the **PSP.** Walk the happy path along the arrows with timestamps. Then walk the bad path, and find the exact arrow that is slow when it goes wrong.

### What an interviewer will push on

*"Payment succeeds after the seat hold has expired. What do you do?"* The sale is a conditional update on the hold, so it affects no rows and we don't issue a ticket. Automatically refund and offer alternatives. Then describe how to make it rare by extending the hold when payment begins.

> **New words**
> - **Invariant:** a property that must hold at all times, such as "each seat is sold to at most one buyer".
> - **Bulkhead:** isolating resources so that overload in one workload does not affect others.

### Check yourself

**1. Why hold the seat before charging the card and not after?**
Charging first could take money for a seat that someone else secures in the meantime, turning a normal race into refunds.

**2. A success webhook for an order arrives twice. Why are tickets not issued twice?**
Marking the order paid is a conditional update. The second delivery changes nothing and returns early.

## 7
### How fast should the door open?

We have a waiting room with a dial on it: **how many people to admit per minute.** Candidates often leave it at "a rate the system can handle." This step computes it, on a whiteboard, in about two minutes, **and it is one of the most impressive two minutes available in this interview.**

### Start from what is behind the door

Measure, in a load test, what the booking path can do. Suppose:

```
people the booking flow can hold at once
while staying fast                              5,000

how long an admitted person takes,
from seat map to paid or given up               4 minutes
```

### One formula

There is a law that relates exactly these quantities. **Little's Law**: the number of people inside a system equals the rate at which they enter, times how long each stays.

```
inside  =  arrival rate  ×  time spent

 5,000  =  rate          ×  4 minutes

  rate  =  1,250 people per minute
```

**Admit 1,250 a minute**, about 21 a second, and in steady state there will be about 5,000 people choosing seats at any moment. That is the dial setting, derived and not guessed.

It is a restaurant with 100 seats where a meal takes an hour: **it can seat 100 new guests an hour**, however long the line outside is.

### Check it against the sale

Now see whether the numbers make sense end to end:

```
admitted per minute                1,250
of those, who complete a purchase    60%   →  750 orders/min
seats per order                      2.5   →  1,875 seats/min

50,000 seats ÷ 1,875               ≈  27 minutes to sell out
```

And the database load that implies: 750 orders a minute is **about 13 a second**, plus holds, perhaps 100 writes a second. **Trivial.** Two million people outside, and the database is bored.

This also gives the product what it wants for the waiting screen. Divya at position 38,214 will reach the door in **38,214 ÷ 1,250 ≈ 31 minutes**, and the show sells out in 27. **We can tell her now that she is unlikely to get a ticket**, in place of letting her wait half an hour to find out.

### Admit by completions, not by the clock

A fixed 1,250 a minute assumes that the four-minute figure is right. **On the day, something will be different.** Suppose the payment provider slows down and checkout takes 9 minutes. Run Little's Law again:

> 1,250 per minute × 9 minutes = **11,250 people inside**

More than twice what the booking path can hold. Keep admitting at 1,250 and **we rebuild the stampede from step 2, inside the building.**

So close the loop. **Admit a new person when somebody leaves**, or more precisely, keep the number inside at the target:

```python
TARGET = 5_000

def tick():                               # every 5 seconds
    inside = sessions.active(event)
    room = TARGET - inside
    if health.p99_ms() > 800 or health.errors() > 0.01:
        room = min(room, 0)               # unwell: admit nobody
    queue.admit(max(0, min(room, 300)))   # cap each step
```

Read the three rules in it:

- **Fill up to the target**, so admission follows the rate at which people finish
- **If the booking path looks unwell, admit nobody** until it recovers
- **Never open the door by more than 300 at once**, so that a glitch in the measurement cannot release 5,000 people in one tick

When the payment provider slows down, people leave more slowly and **admission slows by itself.** That is the sentence in the step: the queue releases people at the rate the booking path completes, and not the rate they arrive.

### How to present it

In the interview, this is about six lines on the board:

> "Say the booking path is comfortable with 5,000 concurrent users and a user takes 4 minutes to check out. By Little's Law I can admit 5,000 ÷ 4, so about 1,250 a minute. With 60% converting at 2.5 seats, that sells 50,000 seats in under half an hour and puts about 13 orders a second on the database. I wouldn't fix the rate: I'd admit to keep 5,000 inside, so if checkout slows down, admission does too."

### Reading the diagram

The same boxes. Write three numbers on the diagram: **2,000,000** before the waiting room, **5,000** after it and **~13/s** on the arrow to the seats table. Those three numbers are the design.

### What an interviewer will push on

*"How many users do you let through the waiting room?"* Little's Law: concurrent capacity divided by average time in the booking flow gives the admission rate. Then make it adaptive, admitting to maintain a target number of active users and pausing when latency or errors rise.

> **New words**
> - **Little's Law:** the average number of items in a system equals their arrival rate multiplied by the average time each spends in it.
> - **Closed-loop control:** adjusting an input, such as admission rate, based on measurements of the system's current state.

### Check yourself

**1. The booking path comfortably holds 3,000 users and checkout takes 5 minutes on average. What admission rate follows?**
600 people a minute.

**2. The payment provider slows and average checkout time doubles. What should happen to the admission rate?**
It should roughly halve. Admitting to keep a fixed number of users inside does this automatically.

## 8
### Thirty seconds too late

Back to the worst moment in step 6, because it deserves a proper fix. Divya pressed Pay with **eight seconds left on her hold**, her bank took 49 seconds over an OTP and she ended up charged and seatless. Refunding her was correct. **It should almost never have been necessary.**

### She had done everything right

Look at what the hold timer is for. It exists to take seats back from people who **wandered off.** At 12:18:52, Divya had not wandered off. She had pressed Pay. **A person in the middle of paying is the opposite of an abandoned cart, and we treated them the same.**

### Extend the hold when payment starts

So the hold has two phases, with different lengths:

```
choosing     held, 10 minutes      "pick and get ready to pay"
paying       held, +5 minutes      "we are talking to your bank"
```

Pressing Pay **renews the hold before the charge is attempted**, in a conditional update:

```sql
UPDATE seats
SET    held_until = now() + interval '5 minutes'
WHERE  event_id = 881
AND    seat_id  = 'B-7'
AND    status   = 'held'
AND    held_by  = 'divya'
AND    held_until > now();
```

And the code that uses it has an important shape:

```python
def pay(order):
    if seats.extend(order) != len(order.seats):
        return HoldExpired()          # STOP. No charge is made
    return psp.charge(order, idempotency_key=order.id)
```

Read the two outcomes:

- **The extension succeeds.** She now has five minutes, and her bank's 49 seconds are irrelevant
- **The extension fails**, because her hold had already run out. **We find out before taking any money**, and tell her the seats were released. No charge, no refund, no anger

Replay Saturday. At 12:18:52 she presses Pay, the hold moves to 12:23:52, Faisal's tap at 12:19:06 is told *taken* and **at 12:19:41 she has her ticket.**

### Limit it

An extension is also something to abuse: press Pay, abandon, press Pay again and a script could hold front-row seats all afternoon. So **the extension is allowed once or twice per hold**, and there is an absolute ceiling on how long one person can hold a seat without buying it.

### And still keep the refund path

Extension makes the bad case rare. It does not make it impossible: **a UPI payment can sit pending for longer than five minutes**, or a webhook can be delayed by an incident at the provider. So the path from step 6 remains, fully automatic:

```
payment succeeded
     │
     ├── seats still held by this buyer   ──▶  sell, issue ticket
     │
     └── seats gone                       ──▶  refund at once
                                               email with apology
                                               offer equivalent seats
```

And it has a metric with an alert: **refunds with reason `hold_lost`, per thousand orders.** If that climbs during an on-sale, the provider is slow, and the right response may be to lengthen the payment extension live.

### The control room

The callout makes a claim worth explaining: **a dial on admission is worth more than autoscaling.**

On the day of a big on-sale, a few engineers are watching. Something unexpected happens, because it always does: the SMS provider for OTPs is slow, or a query has a bad plan. Compare what they can do:

| Lever | Takes effect | Helps with |
|---|---|---|
| Add servers | **Minutes** | Only problems that more servers solve |
| Deploy a fix | **Tens of minutes**, and risky | It depends |
| **Turn admission down** | **Seconds** | **Nearly everything** |
| **Turn admission to zero** | **Seconds** | Buys time to think |

Reducing the number of people inside relieves a slow database, a slow provider and a bug that scales with traffic, all with the same control, **and nobody outside loses their place in the queue.** So the runbook's first instruction is: *turn admission down, then diagnose.* Alongside it belong a few other switches that exist before they are needed: pause the sale, disable seat selection and fall back to best-available, lengthen holds.

### The whole answer, in one minute

> "I'd separate the crowd from the sale. Two million people wait in a CDN-served waiting room with random positions, and are admitted with a signed token at a rate from Little's Law, adjusted live to keep a few thousand inside. Behind that it's a small relational problem, sharded by event: holding a seat is a conditional update that matches free or expired, the seat map is a cached approximation and payment is idempotent. We extend the hold before charging, and if money still arrives for a lost seat we refund automatically. The main operational control is the admission dial."

### Reading the diagram

The complete system. Run Divya from left to right, from 11:47 to her ticket, naming the mechanism at each box. Then put your hand on the one box where you would reach **first** during an incident.

### What an interviewer will push on

*"The user clicks Pay with five seconds left on their hold. What happens?"* Before charging, extend the hold with a conditional update that requires it to still be theirs and unexpired. If that succeeds, charge, and if it fails, stop without taking money. An automatic refund remains for payments that complete after even the extended hold.

> **New words**
> - **Hold extension:** lengthening a reservation at the point the buyer begins payment.
> - **Runbook:** written instructions for operating a system, especially during incidents.

### Check yourself

**1. Why extend the hold before calling the payment provider and not after?**
If the extension fails, we learn that the seat is gone before any money is taken, which avoids a charge and a refund.

**2. Latency on the booking path suddenly triples during an on-sale and the cause is unknown. What is the first action?**
Turn the admission rate down or to zero. It reduces load within seconds while the cause is investigated.

**3. Which invariant must hold even if holds, extensions and refunds all misbehave?**
A seat is sold to at most one buyer, enforced by the conditional update on the seat row.
