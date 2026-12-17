## 1
### A shop, a buyer and ₹1,240

Leela sells handloom saris on a marketplace. Kabir buys one for **₹1,240.** Behind the Pay button, four things have to happen:

1. **Kabir's card is charged ₹1,240**, once
2. **We record** that he paid, for this order
3. **We record that we owe Leela** ₹1,116, which is the price less our 10% fee
4. **Leela eventually receives** ₹1,116 in her bank account

That is a payment system. The reason it gets a whole interview is that every one of those four lines has a way to go wrong that **a person will notice with considerable force.**

### The requirements are upside down

In most system design questions, the hard words are *scale* and *latency.* Here, look at the numbers:

```
payments            5 million a day   ≈  60 per second
peak, festive sale  × 10              ≈  600 per second
storage             5M × ~2 KB        =  10 GB a day
```

**Six hundred transactions a second is a modest load for one Postgres server.** There is no sharding drama here and no need for one. If a candidate spends twenty minutes on throughput, they have solved a problem nobody has.

The hard words are different:

| Requirement | In human terms |
|---|---|
| **Never charge twice** | Kabir does not see ₹2,480 gone |
| **Never lose a payment** | If he was charged, we know it, even if a server died mid-request |
| **Always balance** | Every rupee that came in is accounted for as owed to someone |
| **Always explainable** | In three years, an auditor asks about order 8812 and we can answer |

And the trade-off is stated in the step: **correctness beats latency.** A checkout that takes 2.5 seconds and is right is excellent. One that takes 300 ms and is wrong once in ten thousand times is 500 wrong charges a day.

### Scope

- **Charge buyers** by card, through an external payment provider
- **Keep a ledger** of who is owed what
- **Pay sellers out** to their bank accounts
- **Detect discrepancies** with the outside world
- Out of scope unless asked: fraud scoring, currency conversion, subscriptions and being a bank

### Who else is involved

We do not move money ourselves. A chain of other organisations does:

```
Kabir  ──▶  our service  ──▶  PSP  ──▶  card network  ──▶  Kabir's bank
                              (Razorpay,   (Visa, RuPay)
                               Stripe)
```

The **PSP**, payment service provider, is the company we integrate with. For our design, the important fact is this: **the thing that actually takes the money is a remote system we do not control, reached over a network that can fail.** Most of the difficulty in the lesson follows from that sentence.

### A payment is a state machine

The first modelling decision. A payment is not a boolean `paid`. It moves through states, over seconds or days:

```
created ──▶ processing ──▶ succeeded ──▶ refunded
                │
                ├──▶ failed
                └──▶ unknown ──▶ succeeded | failed
```

Notice **`unknown`.** It is a real state that a payment can sit in, and a design without it will, sooner or later, record a charged customer as not charged. Step 7 is about that box.

### Money is an integer

A small rule that belongs in minute five, because getting it wrong undermines everything said afterwards. **Never store money in a float.**

```python
>>> 0.1 + 0.2
0.30000000000000004
```

Store the smallest unit as an integer, with the currency next to it:

```
amount_minor  124000      -- paise
currency      INR         -- ₹1,240.00
```

### The first tables

```sql
CREATE TABLE payments (
  id        text    PRIMARY KEY,    -- pay_8fk2
  order_id  text    NOT NULL,
  amount    bigint  NOT NULL,       -- in paise
  currency  text    NOT NULL,
  status    text    NOT NULL,       -- the state machine
  idem_key  text    UNIQUE NOT NULL
);
```

That `UNIQUE` on the last line will do a great deal of work in step 3.

### Reading the diagram

Three boxes. A **buyer** carrying an *idempotency key*, a **payment service** marked *state machine* and a database marked **payments + ledger, one transaction.** Each label is a later step. For now, notice that the database is singular and ordinary. That is a deliberate choice.

### What an interviewer will push on

*"Design a payment system."* Say first that throughput is modest and correctness is the problem. Then give the skeleton: a payment state machine in a relational database, idempotency on every call, a double-entry ledger in the same transaction and reconciliation against the provider.

> **New words**
> - **PSP:** payment service provider. A company that processes card and bank payments on a merchant's behalf.
> - **Ledger:** the record of all money movements and the resulting balances.
> - **Minor units:** the smallest unit of a currency, such as paise or cents.

### Check yourself

**1. Why is throughput not the main challenge in most payment system designs?**
Even large marketplaces see hundreds of payments a second, which a single relational database handles. The difficulty is correctness under failures.

**2. Why store ₹49.99 as 4999 and not as 49.99 in a float column?**
Floating point cannot represent most decimal fractions exactly, so sums drift. Integers in minor units are exact.

## 2
### Kabir types sixteen digits

To pay, Kabir has to give somebody his card number. **Who?**

The naive answer is: us. He types it into our checkout page, the page posts it to our API and our API forwards it to the PSP. Follow that number through our systems:

- It is in **our web server's memory**
- It is in **our load balancer**, and possibly in its logs
- A developer added request logging last month, so **it is in our log storage**, replicated, searchable by 40 employees
- An exception tracker captured a failed request, **so it is on a third party's servers too**

We now have to secure all of that, and **an attacker who gets into any of it can steal cards from every customer we have.**

### The rules that follow

Handling card numbers brings a company under **PCI DSS**, the security standard of the card industry. Its full scope means audits, network segmentation, penetration tests and a great deal of process, **for every system that touches the number.**

So the best design decision available is to arrange never to touch it.

### Let the PSP's page take the number

Every serious PSP offers **hosted fields.** The card input boxes on our checkout page look like ours **and are actually an iframe served from the PSP's domain.**

```
┌─ our checkout page ──────────────────┐
│  Handloom sari            ₹1,240     │
│                                      │
│  ┌─ iframe from the PSP ──────────┐  │
│  │  Card    4242 4242 4242 4242   │  │
│  │  Expiry  08/29     CVV  •••    │  │
│  └────────────────────────────────┘  │
│                                      │
│               [ Pay ]                │
└──────────────────────────────────────┘
```

Kabir types into the PSP's box. **The browser sends the digits straight to the PSP.** Our JavaScript cannot read them and our servers never see them.

### What we get instead

The PSP replies to the browser with a **token**: a random-looking string that stands for that card.

```
4242 4242 4242 4242   ──▶  stays with the PSP
tok_9fk2a81c          ──▶  comes to us
```

The flow:

1. Kabir types his card into the PSP's fields
2. **Browser → PSP**: here is a card. **PSP → browser**: here is `tok_9fk2a81c`
3. **Browser → us**: please charge order 8812 using `tok_9fk2a81c`
4. **Us → PSP**, server to server, with our secret key: charge `tok_9fk2a81c` ₹1,240
5. PSP → us: done, or declined

It is a cloakroom ticket. **The ticket lets us refer to the coat without ever holding the coat.** If our whole database leaks, the attacker has tokens, which are useless without our credentials at the PSP and typically cannot be used at any other merchant.

For display, the PSP also gives us safe fragments: *Visa ending 4242.*

### Never trust the amount from the browser

Look again at step 3. The browser told us the order and the token. **It did not tell us the price, and if it had, we should ignore it.** A buyer can edit any request their browser sends.

```python
def pay(order_id, token, key):
    order = orders.get(order_id, buyer=current_user())
    amount = order.total             # from our database
    return charge(order, amount, token, key)
```

"Pay ₹1 for a ₹1,240 sari" is a real bug class, and it comes from accepting `amount` in a request body.

### The answer may come later, twice

One more thing the diagram adds: the arrow to the PSP is labelled **charge · webhook.**

A card payment often is not decided in the time of one HTTP call. The bank may require Kabir to approve it with an OTP, which takes him 40 seconds. A UPI payment waits for him to open another app. So the PSP also tells us the outcome **by calling us**, at a URL we registered. That is a **webhook.**

Treat webhooks with three rules:

- **Verify the signature.** It is a public endpoint, and otherwise anyone can post "payment succeeded"
- **Expect duplicates.** PSPs retry until they get a 200, so handling one twice must be harmless
- **Expect any order, and expect some never to arrive.** It is a notification. The PSP's API remains the place to ask for the truth

And the corollary: **never mark an order paid because the browser came back to our success page.** Kabir can type that URL himself. Paid means the PSP said so, server to server.

### Reading the diagram

A new box, **PSP, hosted card fields**, and two new arrows. One goes from the **buyer** to the PSP, labelled *card → token*. **Notice that it does not pass through our service.** That bypass is the step. The other goes from our service to the PSP, for the charge and its webhook.

### What an interviewer will push on

*"Where do you store card numbers?"* Nowhere. Card details go from the browser directly to the provider through hosted fields, and we store a token, which keeps our systems largely out of PCI scope. Then add: the amount is computed server-side and webhooks are signature-verified and idempotent.

> **New words**
> - **Tokenisation:** replacing sensitive data with a substitute value that is useless outside a specific system.
> - **PCI DSS:** the security standard that applies to systems handling payment card data.
> - **Webhook:** an HTTP request that one system sends to another to report an event.

### Check yourself

**1. Our database is stolen. It contains PSP card tokens. Can the attacker shop with our customers' cards?**
Generally no. Tokens are scoped to our merchant account and need our credentials to be used. The card numbers were never stored.

**2. A buyer's browser is redirected to `/checkout/success?order=8812`. Is order 8812 paid?**
That tells us nothing. Anyone can open the URL. Payment status comes from the PSP through a server-side call or a verified webhook.

## 3
### The spinner

Kabir presses Pay. A spinner appears. It spins for 20 seconds, because he is on a train.

**He presses Pay again.**

This is the most ordinary event in e-commerce, and in a naive system it costs him ₹1,240 twice. This step makes it cost nothing, and then does the same for the two other places where a request can be repeated.

### See all the ways it repeats

A "retry" is not one thing. The same charge can be attempted twice because:

- **Kabir** taps Pay again
- **His browser or app** retries automatically after a network error
- **Our server** called the PSP, got no reply and retries
- **A queue** redelivered the job that does the charge after a worker crashed
- **The PSP** sent us the same webhook twice

Five different actors. The defence is one idea applied at each boundary.

### The idea: name the attempt

When the checkout page loads, it generates a random id **once**, and sends it with every press of the button for this purchase.

```http
POST /payments
Idempotency-Key: 6f1c2a9e-order-8812

{ "order_id": "8812", "token": "tok_9fk2a81c" }
```

The server's rule: **the first time I see this key, do the work. Every other time, return whatever the first time produced.**

### Hop 1: browser to us

The `UNIQUE` constraint from step 1 does it:

```python
def start_payment(order, key):
    row = db.fetch_one("""
        INSERT INTO payments (id, order_id, amount, status, idem_key)
        VALUES (%s, %s, %s, 'created', %s)
        ON CONFLICT (idem_key) DO NOTHING
        RETURNING *""", new_id(), order.id, order.total, key)

    if row is None:                       # seen this key before
        return db.payment_by_key(key)     # same payment, same answer
    return row
```

Kabir's two taps arrive 20 seconds apart, or 2 milliseconds apart. **One insert wins. The other gets the existing row**, `pay_8fk2`, and no second payment exists.

It has to be the constraint. "SELECT to see whether the key exists, then INSERT" has a gap between the two statements, and two simultaneous taps fit in it.

### Hop 2: us to the PSP

Now we call the PSP, and the same problem exists one level down. **Our call might succeed and its response be lost.** If we retry blindly, the PSP sees a second charge request and, quite reasonably, charges again.

PSPs solve it the same way, so we use their idempotency key, **and the value we pass is our payment id**:

```python
result = psp.charge(
    token=token,
    amount=payment.amount,
    currency="INR",
    idempotency_key=payment.id,      # pay_8fk2. Always the same
)
```

`pay_8fk2` is in our database, so **it is the same on the first attempt, on a retry ten seconds later and on a retry by a different server after ours crashed.** The PSP recognises it and returns the original result.

### Hop 3: the PSP to us

The webhook says `pay_8fk2 succeeded`, and then says it again. Make the handler a **conditional transition**:

```sql
UPDATE payments
SET    status = 'succeeded'
WHERE  id = 'pay_8fk2'
AND    status IN ('processing', 'unknown');
```

First delivery: one row changes, and we write the ledger entries. **Second delivery: zero rows change, so we do nothing** and reply 200.

### Three hops, one picture

```
Kabir ──key 6f1c…──▶  us  ──key pay_8fk2──▶  PSP
                      │                       │
        unique        │◀──── webhook ─────────┘
        constraint    │
                      conditional update
```

### What makes a good key

The callout says **never retry with a new key**, and it is worth seeing exactly why. Suppose our retry code did this:

```python
for attempt in range(3):
    psp.charge(..., idempotency_key=str(uuid4()))   # WRONG
```

It looks careful. It has an idempotency key. **And it generates a fresh one on each attempt, so the PSP sees three unrelated charges.** A key identifies *the thing we intend to happen once*, and must be created before the first attempt and reused for all of them.

Two further details for a strong answer:

- **Same key, different body is an error.** If `6f1c…` arrives again with a different order, reject it and do not return the old result
- **A genuinely new attempt gets a new key.** If the card was declined and Kabir enters a different card, that is a new intention, and a new payment

### A timeout is not a failure

The other half of the step, introduced here and finished in step 7. When the call to the PSP times out, **we do not know whether he was charged.** The tempting `except Timeout: mark_failed()` is wrong. The honest transition is to `unknown`, and then to find out: **ask the PSP about `pay_8fk2`, or wait for the webhook.**

### Reading the diagram

No new boxes. There are three arrows touching the payment service: in from the buyer, out to the PSP and back from the PSP. **Put a key or a guard on each arrow**, out loud. Then repeat every arrow twice and check that Kabir is charged once.

### What an interviewer will push on

*"How do you guarantee a customer isn't charged twice?"* Idempotency at each hop: a client key with a unique constraint, our payment id as the key to the provider and conditional state transitions for webhooks. Then raise the timeout case before they do.

> **New words**
> - **Idempotency key:** an identifier for an intended operation, letting the receiver recognise and ignore repeats of it.
> - **Conditional transition:** a state change applied only if the record is currently in an expected state.

### Check yourself

**1. A server crashes after calling the PSP and before recording the response. Another server retries the job. What must be true for the customer not to be charged twice?**
The retry must use the same idempotency key, such as the stored payment id, so the PSP returns the original result.

**2. Why is checking "does this key exist?" before inserting not sufficient?**
Two concurrent requests can both check before either inserts. A unique constraint makes the check and the insert atomic.

## 4
### "How much do we owe Leela?"

Kabir's payment succeeded. The easy way to record what follows is a balance column:

```sql
UPDATE sellers SET balance = balance + 111600
WHERE id = 'leela';
```

It works. Then, four months later, Leela writes in: **"My balance says ₹48,210. I think it should be more. Why is it that number?"**

Open the database. It says 48,210. **It cannot tell you why.** Every sale, refund and payout that produced that number has been collapsed into it and overwritten. If a bug added one order twice in August, there is nothing to find it with.

### Record the movements, derive the balance

Accountants solved this about five hundred years ago. **Never store the balance as the truth. Store every movement of money, and compute the balance by adding them up.**

And record each movement **twice**: once as leaving somewhere and once as arriving somewhere. This is **double-entry bookkeeping.**

### Watch one sari go through it

Kabir pays ₹1,240. Where is the money now? **The PSP owes it to us**, and we in turn owe most of it to Leela and have earned the rest.

```
txn t_01   order 8812 paid

  account              amount
  psp_receivable       +1,240     the PSP owes us this
  payable:leela        −1,116     we owe Leela this
  revenue:fees           −124     we earned this
                       ──────
                            0
```

Read the last line. **The entries of a transaction always sum to zero.** (The sign convention: what we hold or are owed is positive, what we owe or have earned is negative.) That is the rule that gives the method its power: money cannot appear or disappear, it can only move between accounts.

Three days later, the PSP sends the money to our bank, keeping ₹25:

```
txn t_02   PSP settlement

  bank                 +1,215
  expense:psp_fees        +25
  psp_receivable       −1,240
                       ──────
                            0
```

A week later, we pay Leela:

```
txn t_03   payout to Leela

  payable:leela        +1,116     we no longer owe her
  bank                 −1,116     it left our account
                       ──────
                            0
```

Now her question has an answer. **"How much do we owe Leela?" is the sum of the entries on `payable:leela`**, and "why?" is the list of those entries, each with an order number and a date.

### The table is very plain

```sql
CREATE TABLE ledger_entries (
  id        bigserial   PRIMARY KEY,
  txn_id    text        NOT NULL,
  account   text        NOT NULL,
  amount    bigint      NOT NULL,   -- signed, in paise
  currency  text        NOT NULL,
  at        timestamptz NOT NULL DEFAULT now()
);

SELECT -sum(amount) AS owed
FROM   ledger_entries
WHERE  account = 'payable:leela';
```

For speed, keep a cached balance per account, updated in the same transaction. It is a cache, **and it can be checked against the entries at any time.**

### Append only

**Entries are never updated or deleted.** Kabir returns the sari? Do not remove `t_01`. Write a new transaction that reverses it:

```
txn t_04   refund of order 8812

  psp_receivable       −1,240
  payable:leela        +1,116
  revenue:fees           +124
                       ──────
                            0
```

The history now says what really happened: he paid, and later he was refunded. **A mistake is corrected the same way, with a new entry that says it is a correction.** Enforce it in the database, by not granting the application `UPDATE` or `DELETE` on this table.

### In the same transaction as the state change

The payment's status and its ledger entries must not be able to disagree. Since both are in one database, this is easy:

```python
with db.transaction():
    n = db.mark_succeeded(payment.id)        # conditional update
    if n == 0:
        return                               # duplicate webhook
    ledger.post(f"paid:{payment.id}", [
        ("psp_receivable",             +124000),
        (f"payable:{order.seller}",    -111600),
        ("revenue:fees",                -12400),
    ])
    outbox.add("payment.succeeded", payment.id)
```

Either the payment is succeeded **and** the entries exist **and** the event is queued, or none of it happened. `ledger.post` also asserts that the entries sum to zero and refuses otherwise.

This is the concrete reason for choosing **one relational database** here. Split payments and ledger into two microservices with two databases and these four lines become a distributed transaction.

### Telling the rest of the company

Look at the last line of the code. Other systems want to know that the order is paid: email, shipping, analytics. **Calling them from inside this code is the dual write problem**, so the event is written to an **outbox** table in the same transaction, and a relay publishes it afterwards. That is the pattern from the sagas lesson, doing exactly its job.

### Reading the diagram

The database box has said **payments + ledger, one transaction** since step 1, and now you know why those words are together. A new box hangs off it: **outbox events.** Narrate the arrival of the success webhook for Kabir's payment, and list everything that is written and in how many commits. (One.)

### What an interviewer will push on

*"How do you track balances?"* A double-entry, append-only ledger: every event writes entries that sum to zero, in the same database transaction as the payment state change, and balances are derived from them. Refunds and corrections are new entries. Events to other services go through an outbox.

> **New words**
> - **Double-entry bookkeeping:** recording every money movement as balanced entries against at least two accounts.
> - **Append-only:** data that is only added to, never modified or deleted.
> - **Outbox:** a table of events written in the same transaction as the data change, published afterwards by a separate process.

### Check yourself

**1. A customer pays ₹500. The platform keeps ₹50 and owes the seller ₹450. Write the three entries.**
`psp_receivable` +500, `payable:seller` −450, `revenue:fees` −50. They sum to zero.

**2. An order was recorded as ₹5,000 by mistake and should have been ₹500. How is it fixed in the ledger?**
By posting new entries: a reversal of the wrong transaction and then the correct one. The original entries stay.

## 5
### Everything is correct, and the books are wrong

The system is well built. Idempotency keys, a double-entry ledger, conditional updates. It runs for three months.

Then somebody in finance compares our ledger with the company's bank statement. **They differ by ₹3,84,220.**

### How can they differ?

Because our ledger records **what we believe happened**, and the money moves in **systems that are not ours.** A few of the ways the two drift apart, all from real life:

- A webhook for a successful payment **was never delivered.** Kabir was charged and our order says unpaid
- A support agent **refunded a customer in the PSP's dashboard**, by hand. Our ledger has no idea
- A customer told their bank the charge was fraudulent. **The bank took the money back**, a chargeback, weeks after the sale
- The PSP changed its fee from 2% to 2.1% and nobody told the code
- **A bug of ours** recorded ₹1,240 as ₹12,400 for six hours on a Tuesday

No amount of care in our own code prevents the second or third. **So a payment system needs a process whose only job is to check its beliefs against the outside world.** That is **reconciliation.**

### It is balancing a chequebook

Every day, the PSP publishes a **settlement file**: a list of every charge, refund, fee and chargeback that they processed. Our bank publishes a statement: every rupee in and out.

A job fetches both and matches them against the ledger, line by line.

```
PSP file, 16 Dec                 our ledger, 16 Dec          result

pay_8fk2   charge   1,240        pay_8fk2   succeeded 1,240   ✓ match
pay_771a   charge     899        pay_771a   succeeded   899   ✓ match
pay_90cc   charge   2,150        pay_90cc   unknown           ✗ they have it, we don't
pay_14de   refund     640        —                            ✗ refund we never made
—                                pay_55b0   succeeded   300   ✗ we have it, they don't
pay_2ab9   charge   1,000        pay_2ab9   succeeded 10,000  ✗ amounts differ
```

Four kinds of line, and each means something different:

| Finding | Likely story | Action |
|---|---|---|
| **Match** | All is well | Mark reconciled |
| **They have it, we do not** | A lost webhook, or a manual action | Often automatic: query the PSP, apply the missed transition |
| **We have it, they do not** | We recorded a success that did not happen, **or** it settles tomorrow | Wait a day, **then a human** |
| **Amounts differ** | A bug, or fees | **A human, today** |

### The job itself

It is a full outer join on the payment id:

```python
def reconcile(day):
    theirs = {r.ref: r for r in psp.settlement_file(day)}
    ours   = {p.id: p  for p in ledger.payments_for(day)}

    for ref in theirs.keys() | ours.keys():
        t, o = theirs.get(ref), ours.get(ref)
        if t and o and t.amount == o.amount:
            mark_reconciled(ref)
        elif t and not o:
            open_exception(ref, "missing_locally", t)
        elif o and not t:
            open_exception(ref, "missing_at_psp", o)
        else:
            open_exception(ref, "amount_mismatch", t, o)
```

The reason we passed **our payment id** to the PSP as the reference in step 3 pays off again here: it is the column both sides can be joined on.

### Three levels of matching

It is worth knowing that there is more than one comparison to run:

1. **Ledger against PSP file**, transaction by transaction. *Do we agree on what happened?*
2. **PSP's payout against our bank statement.** They said they would send ₹48,31,220 on Tuesday. *Did that amount arrive?*
3. **Our ledger against itself.** *Do all entries sum to zero? Does `bank` in the ledger equal the bank's closing balance?*

### Mismatches go to people, with care

The exceptions form a **work queue for a finance operations team**, and designing for them is part of the system: each with both sides shown, the order linked and a way to post a correcting entry that requires a reason and, above a threshold, **a second person's approval.**

What the job must not do is **quietly adjust the ledger to make the numbers agree.** An automatic "plug" entry would have turned the ₹12,400 bug into a mystery that nobody ever investigated.

### Why daily, and why from day one

A discrepancy found the next morning involves a few dozen transactions and a deploy from yesterday. **The same discrepancy found at the end of the year involves four million transactions and code that nobody remembers.** The value of the job is mostly in how soon it speaks.

And one metric deserves an alert of its own: **the count and value of unreconciled items.** If it is normally 40 and is suddenly 4,000, something broke last night, perhaps before any customer has noticed.

### Reading the diagram

A new box: **reconciliation, daily files**, reading from the ledger. Take each of the five causes at the top of the step, the lost webhook, the manual refund, the chargeback, the fee change and the bug, and say which row of the findings table would catch it.

### What an interviewer will push on

*"How would you know if your system had recorded a payment incorrectly?"* Daily reconciliation: match the ledger against the provider's settlement file by payment id, and the provider's payouts against the bank statement. Missing webhooks are repaired automatically, and amount mismatches go to people. I would build it in the first version.

> **New words**
> - **Reconciliation:** comparing two independent records of the same events and resolving the differences.
> - **Settlement file:** a provider's report of the transactions it processed and the money it will pay out.
> - **Chargeback:** a reversal of a card payment initiated by the cardholder's bank.

### Check yourself

**1. The PSP's file shows a successful charge that our database has as `unknown`. What is the likely cause and fix?**
The response or webhook was lost. Confirm with the PSP, move the payment to succeeded and post the ledger entries.

**2. Why shouldn't the reconciliation job automatically post an adjustment whenever totals differ?**
It would hide the cause. A mismatch may be a bug or fraud, and someone needs to find out which.

## 6
### Now Leela would like her money

The ledger says we owe Leela ₹48,210, across 43 sales. Once a day, something has to turn that into **a bank transfer.**

Sending money out deserves even more care than taking it in, for a simple reason. **If we charge a buyer twice, we can refund them. If we pay a seller twice, we have to ask for it back.**

### Why not pay on each sale?

The obvious design transfers ₹1,116 the moment Kabir pays. Three problems:

- **Kabir may return the sari tomorrow.** We would have paid out money we must refund
- **The money has not reached us yet.** The PSP settles to our bank days later
- **Bank transfers have per-transfer costs.** Forty-three transfers cost much more than one

So payouts are **batched and delayed**: each day, pay each seller what they are owed from sales that are past the return window.

### Walk the job

**1. Compute what is payable**, from the ledger.

```sql
SELECT account, -sum(amount) AS owed
FROM   ledger_entries
WHERE  account LIKE 'payable:%'
AND    available_at <= :today
GROUP  BY account
HAVING -sum(amount) > 0;
```

**2. Create a payout record before doing anything external**, with an id that is determined by what it is:

```sql
INSERT INTO payouts (id, seller, amount, status)
VALUES ('po:leela:2026-12-17', 'leela', 4821000, 'created')
ON CONFLICT (id) DO NOTHING;
```

Look at the id. **Seller plus date.** If the job crashes and is rerun, or two schedulers start it, or someone triggers it by hand at noon, **there is still one payout for Leela for 17 December.**

**3. Reserve the money in the ledger**, in the same transaction, so that tomorrow's job cannot count it again:

```
txn  po:leela:2026-12-17

  payable:leela       +48,210     no longer payable
  payouts_in_flight   −48,210     committed, not yet confirmed
                      ───────
                            0
```

**4. Send it to the bank**, passing the payout id as the idempotency key.

```python
bank.transfer(
    to=seller.bank_account,
    amount=payout.amount,
    reference=payout.id,
    idempotency_key=payout.id,
)
```

**5. Record the outcome, when it is known.** Confirmed: move the amount from `payouts_in_flight` to `bank`. Rejected, because her account number was wrong: **reverse step 3**, so that it is payable again, and tell her.

### The order of those steps is the design

Crash the job between each pair and see what is left behind:

| Crash after | State | On rerun |
|---|---|---|
| 1 | Nothing written | Start again |
| 2 and 3 | Payout `created`, money reserved, **nothing sent** | Finds it and sends it |
| 4, before the reply | **Sent, perhaps.** We do not know | Retry **with the same key**, or query the bank |
| 5 | Done | Finds it done |

At no point is there a path to paying her twice or forgetting her. **Write down the intention, reserve the money, then act on the outside world.**

### Walk through a timeout

The callout says to do this unprompted, because it is the question they will ask. Here is what it sounds like, for the charge on Kabir's card:

> "We call the PSP and after ten seconds there's no response. I don't know whether he was charged, so I don't mark it failed and I don't retry with a new key. I move the payment to `unknown` and show him 'we're confirming your payment'. A worker then asks the PSP for the status by our payment id. If it says succeeded, I post the ledger entries. If it says it never saw the request, I retry with the same id. If the webhook arrives first, the conditional update handles it. And if all of that fails, it shows up in reconciliation tomorrow morning."

Practise it until it takes thirty seconds. **It touches idempotency, the state machine, the ledger, webhooks and reconciliation**, which is why it is such an efficient question for an interviewer.

### A few safeguards specific to money going out

- **A change of bank details holds payouts for a few days** and notifies the seller. Changing the account number is the first thing someone does after stealing a seller's login
- **Limits and anomaly checks**: a payout ten times a seller's usual size waits for a human
- **Negative balances are real.** If refunds exceed new sales, she owes us, and the job must handle a balance below zero
- **A global pause switch.** If the job has a bug, the ability to stop all outgoing money in one action is worth a lot

### Reading the diagram

Two new boxes: **payouts** and **bank**, with arrows from the ledger out to the outside world. Trace Leela's ₹48,210. Then kill the payout job while its arrow to the bank is in use, and say what the next run does.

### What an interviewer will push on

*"How do you pay sellers without ever paying one twice?"* A daily job derives what is owed from the ledger, creates a payout with a deterministic id such as seller plus date, reserves the amount in the ledger and sends the transfer with that id as the idempotency key. Reruns and crashes all converge on the same single payout.

> **New words**
> - **Payout:** a transfer of money owed from the platform to a seller.
> - **Deterministic id:** an identifier derived from what the operation is, so that repeating the operation produces the same id.

### Check yourself

**1. The payout job is accidentally started twice on the same day. What prevents a double payout?**
The payout id is derived from seller and date, so the second run's insert conflicts with the first, and the bank call would carry the same idempotency key.

**2. Why reserve the amount in the ledger before sending the transfer?**
Otherwise another run could see the same balance as still payable while the first transfer is in flight.

## 7
### The most important box in the state machine

This step stays on one situation, because it is the one that separates people who have built payments from people who have read about them.

```python
try:
    result = psp.charge(token, amount, idempotency_key=pay.id)
except Timeout:
    ???
```

**What goes where the question marks are?**

### Look at what a timeout means

We sent a request and heard nothing for ten seconds. Draw the possibilities:

```
(a)  us ──── request ────✗                       never arrived
     PSP did nothing.                  Kabir NOT charged

(b)  us ──── request ────▶ PSP ── charges card
     us ◀────── ✗ ─────── response lost
     PSP did everything.               Kabir IS charged

(c)  us ──── request ────▶ PSP ── still working, slowly
     us gave up waiting.               Kabir WILL BE charged, or not
```

**From our side, the three are identical.** It is the same exception, with the same message, at the same line of code. There is no amount of cleverness that distinguishes them by looking harder.

### The three wrong answers

**"Treat it as failed."** Show Kabir *payment failed, try again.* In case (b), he has been charged ₹1,240, has no order and now pays a second time. **This is the classic double charge, and it is produced by an optimistic `except` block.**

**"Treat it as succeeded."** Ship the sari. In case (a), **we have given it away.**

**"Retry with a fresh request."** In case (b) or (c), **that is a second charge.**

### The right answer: record that we do not know

```python
except Timeout:
    payments.transition(pay.id, "processing", "unknown")
    resolver.schedule(pay.id, delay=10)
    return PaymentPending(pay.id)
```

Three lines, three ideas:

- **`unknown` is a state**, stored durably, so that it survives our own restart
- **Something is responsible for resolving it**
- **The user is told the truth**: *"We're confirming your payment. This usually takes under a minute. You won't be charged twice."* And the Pay button is disabled for this order

### Then find out

The resolver asks the PSP, using the id we chose before the first attempt:

```python
def resolve(payment_id):
    pay = payments.get(payment_id)
    if pay.status != "unknown":
        return                            # a webhook beat us to it

    found = psp.lookup(idempotency_key=pay.id)

    if found is None:
        outcome = psp.charge(..., idempotency_key=pay.id)  # same key
    elif found.status == "succeeded":
        outcome = found
    elif found.status == "failed":
        outcome = found
    else:                                 # still in progress
        return resolver.schedule(pay.id, delay=backoff(pay))

    finalise(pay.id, outcome)             # conditional + ledger
```

Read the `found is None` branch. Even if the lookup was premature and the original request is crawling towards the PSP right now, **the retry carries the same key, so the PSP will collapse the two into one charge.** That is why the callout says: *a new key on retry is how customers get charged twice.*

(How to treat "no record found" depends on the provider, and on how long the purchase is still wanted. Many systems prefer to let an old attempt expire and ask the buyer again. The invariant is the same: never a second key for the same intention.)

### Three paths to the same answer

An `unknown` payment is resolved by whichever of these gets there first:

| Path | Typically takes |
|---|---|
| **The webhook** arrives | Seconds |
| **The resolver** asks the PSP | Seconds to minutes |
| **Reconciliation** sees it in the settlement file | By the next morning |

All three end in the same function, **a conditional update from `unknown` to a final state plus the ledger entries, in one transaction.** So it does not matter if two arrive at once. The first one changes the row and the second changes nothing.

This layering is worth pointing out: **a fast path that usually works, an active path for when it does not and a slow path that catches everything.**

### Put a clock on it

An unknown that stays unknown is a person waiting. So there is a deadline and an alert: **any payment in `unknown` for more than 15 minutes is paged or queued for a human**, and the dashboard shows how many there are. A sudden jump usually means the PSP is having an incident, which is also the moment to **stop offering that provider at checkout.**

### This generalises

The situation is not about payments. **Any call that changes something on a remote system, and then times out, leaves you in this state**: sending an SMS, booking a seat, creating a cloud resource. The recipe transfers whole: an idempotent operation, an explicit unknown state, a way to query and a process that resolves.

### Reading the diagram

No new boxes. Put your finger on the arrow from the payment service to the PSP and cut it in three different places, one per case (a), (b) and (c). For each, walk to the final state of Kabir's payment. All three walks should end with him charged once or not at all, and with our books agreeing.

### What an interviewer will push on

*"The charge request to the provider times out. What do you do?"* Treat the outcome as unknown: persist that state, tell the user it is being confirmed and resolve it by querying the provider with the same idempotency key or by webhook, with reconciliation as the backstop. Never mark it failed and never retry with a new key.

> **New words**
> - **In-doubt (unknown) state:** a state recording that an operation was attempted and its outcome is not yet known.
> - **Resolver:** a background process that determines the final outcome of in-doubt operations.

### Check yourself

**1. A charge call times out and the code catches the exception and sets the payment to `failed`. Describe the incident this causes.**
If the PSP had already charged the card, the customer is told it failed, has no order and may pay again, resulting in a double charge.

**2. The webhook and the resolver both learn that a payment succeeded, at the same moment. Why are the ledger entries not written twice?**
Both perform a conditional update from `unknown` in the same transaction as the ledger write. Only one finds the row in that state.

## 8
### The safety net, operated

Reconciliation appeared in step 5 as an idea and a job. This last step is about running it, because **a reconciliation system that produces a list nobody reads is the normal failure of reconciliation systems.**

### A morning

It is 8:05 am on Friday. The job ran at 6 against yesterday's files, and posted:

```
Reconciliation, 17 Dec 2026

  lines in PSP file          51,884
  matched automatically      51,831   99.90%

  exceptions                     53
    missing_locally              38   auto-repaired: 36, open: 2
    missing_at_psp                9   within settlement window: 9
    refund_unknown_to_us          4   open
    amount_mismatch               2   open
  
  needs a person today            8
  unreconciled value          ₹61,340
```

This is what good looks like. **Fifty-one thousand lines, and eight things for a human.** Walk through how that ratio is achieved.

### Automate the boring categories

**38 payments were in the PSP's file and not marked paid by us.** Yesterday the webhook endpoint returned errors for four minutes during a deploy. For each, the job asks the PSP for the current status and, if it is succeeded, **runs the same `finalise` function that the webhook would have run**: conditional update, ledger entries, outbox event. Kabir's order ships a day late and nobody had to notice.

Two could not be repaired automatically, because the order had been cancelled in the meantime. **Those need a refund, and a person.**

**9 were in our ledger and not in the file.** All were charged after 11:50 pm, so they will appear in tomorrow's file. The job knows about the **settlement window** and holds them for a day before calling them exceptions. Without that rule, the list would be full of false alarms every morning and people would stop reading it.

### Give the rest an owner and a clock

The callout: **every mismatch needs an owner and a deadline.** So an exception is a ticket, with fields:

| Exception | Value | Owner | Due | What they will do |
|---|---:|---|---|---|
| Refund unknown to us × 4 | ₹7,940 | Support lead | **Today** | Find who refunded from the PSP dashboard, and post the entries |
| Amount mismatch × 2 | ₹48,600 | **Payments on-call** | **Today, 12:00** | This smells like a bug. Find the deploy |
| Paid for a cancelled order × 2 | ₹4,800 | Finance ops | Tomorrow | Refund the buyers |

Ownership is assigned **by category, automatically.** Ageing is visible: an exception open for three days escalates. An exception with no owner is one that will be discovered by an auditor.

### Watch the shape and not only the list

Individual exceptions are work. **Their trend is a monitoring signal**, and often the earliest one available:

- `missing_locally` jumps from 30 to 3,000: **webhooks are broken**
- `amount_mismatch` goes from 1 to 400: **a release changed how we compute amounts**
- `refund_unknown_to_us` climbs steadily: **somebody has built a habit of refunding from the dashboard**, so the process needs fixing
- **The job did not run at all**: alert on that too. Silence looks exactly like a clean day

### Fixing things without breaking the ledger

Corrections are the riskiest writes in the system, because they are made by hand. So:

- They are **new ledger transactions**, never edits
- They must **sum to zero**, like everything else
- They carry **the exception id and a written reason**
- Above a threshold, **a second person approves**

Six months later, an auditor asking about an odd entry finds the ticket, the reason and both names.

### And make it rerunnable

A practical property. The job will fail halfway some morning, or a file will arrive late, or the PSP will republish a corrected file. **Running it twice for the same day must produce the same result**: match on ids, upsert exceptions by id and let the repairs be idempotent, which they already are.

### The whole answer, in one minute

> "Throughput is small, so I'd optimise for correctness with one relational database. Card details go straight to the provider and we hold a token. A payment is a state machine, with an idempotency key from the client and our payment id as the key to the provider. A timeout moves it to unknown and we resolve it by querying or by webhook. Every state change writes balanced, append-only ledger entries in the same transaction, with events leaving through an outbox. Sellers are paid by a daily job with deterministic payout ids, and a daily reconciliation against provider and bank files catches what all of that missed."

### Reading the diagram

The complete system. Follow ₹1,240 from Kabir's card to Leela's bank account, naming each box it passes. Then follow it again with one webhook deleted, and find **the box that notices.**

### What an interviewer will push on

*"Your reconciliation found 500 mismatches this morning. Then what?"* Classify them: auto-repair the ones with a known safe fix such as missed webhooks, hold the ones inside the settlement window and route the rest to owners with deadlines. A sudden spike is itself an incident, so I'd look for a deploy or a provider problem first.

> **New words**
> - **Settlement window:** the normal delay between a transaction occurring and its appearing in the provider's settlement report.
> - **Exception (reconciliation):** a discrepancy between two records that has not been explained or resolved.

### Check yourself

**1. A charge made at 11:58 pm is in our ledger and not in that day's settlement file. Is it an error?**
Probably not yet. It is likely to appear in the next file, so it should be held for the settlement window before being raised.

**2. Why alert when the reconciliation job does not run?**
No report and no exceptions look the same as a clean day. Without an alert, the safety net can be gone for weeks unnoticed.

**3. An operator finds a ₹900 discrepancy caused by a bug. How do they correct the ledger?**
By posting a new, balanced correcting transaction with a reference to the exception and a reason, approved as policy requires. Existing entries are not edited.
