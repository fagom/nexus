---
title: The ticket for ₹1,850 and the spinning circle
level: advanced
minutes: 12
summary: "You press \"Pay\", the circle spins, the connection breaks off. Has it been paid? If you press again, have you paid twice? How to build operations that may be repeated, and how database and message don't lose each other."
outcomes:
  - Make POST operations repeatable
  - Handle simultaneous repetitions
  - Explain the problem of writing in two places
  - Build an outbox
key_points:
  - After a timeout you don't know what happened. So repeating must be safe.
  - The client makes the key, before the first attempt.
  - Key and effect in the same transaction.
  - Database and message can't be written together. The outbox can.
  - Messages arrive at least once. Recipients have to be able to cope with duplicates.
references:
  - {kind: article, title: "Designing robust and predictable APIs with idempotency", url: "https://stripe.com/blog/idempotency", source: Stripe, minutes: 10, why: "The three points at which a connection can break, clearly drawn."}
  - {kind: article, title: "Making retries safe with idempotent APIs", url: "https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/", source: AWS, minutes: 15, why: "What the answer to a repetition should look like, and what happens when the content's changed."}
  - {kind: docs, title: "Pattern: Transactional outbox", url: "https://microservices.io/patterns/data/transactional-outbox.html", source: "Chris Richardson, microservices.io", minutes: 6, why: "The pattern on one page."}
  - {kind: article, title: "Reliable Microservices Data Exchange With the Outbox Pattern", url: "https://debezium.io/blog/2019/02/19/reliable-microservices-data-exchange-with-the-outbox-pattern/", source: Debezium, minutes: 20, why: "The grown-up version: reading the outbox from the database's log."}
interview:
  - q: How do you implement an idempotency key?
    level: advanced
    a: "The client creates a random ID per intention and sends it with each attempt. On the server I insert it into a table with a unique constraint, in the same transaction as the effect. If the insert succeeds, I do the work and save the answer with it. If not, I return the saved answer. If it's the same key with different content, 422 or 409. And if the first is still running, the second waits at the constraint, or gets a 409."
  - q: What problem does the outbox solve?
    level: advanced
    a: "Writing to the database and sending a message are two systems without a common transaction. If I crash in between, either the order's there without a message or the other way round. With the outbox I write the message as a row in the same transaction. A separate process reads the table and sends. If it crashes after sending and before ticking it off, it sends again. So at least once, and the consumers have to be idempotent."
---
₹1,850 for a train ticket. You press **Pay**. The circle spins. And spins. Then: "Connection lost".

## Three endings that look the same

Has it been paid? There are three possibilities:

:::slides
title: Where did it break?
nodes:
  c: client 0,1.4 App
  s: service 6,1.4 Server
  d: db 11,1.4 Payment
frames:
  - title: "1. On the way there"
    text: "The server knows nothing about it. Pressing again is right."
    links: ["c ..> s: lost"]
    hot: [c]
  - title: "2. In the middle"
    text: "The server is still working on it. Pressing again may double it."
    links: ["c -> s", "s ~> d"]
    hot: [s]
  - title: "3. On the way back"
    text: "Paid! Only the \"OK\" was lost. Pressing again costs another ₹1,850."
    links: ["c -> s", "s -> d", "s ..> c: lost"]
    hot: [d]
:::

From the outside, all three look **exactly the same**. So the app can't decide. The only way out: build it so that pressing twice **does no harm**.

## The key

The app makes up a random number **before the first attempt**: `Idempotency-Key: 8f3a…`. It stands for the *intention* "I want to buy this ticket", not for the attempt. With each repetition it sends the same one.

```java
class Payments {
    private final Map<String, String> done = new HashMap<>();
    private int charged = 0;
    synchronized String pay(String key, long amount) {
        String old = done.get(key);
        if (old != null) return old;                     // known: the same answer
        charged++;
        String receipt = "receipt-" + charged + " for " + amount;
        done.put(key, receipt);
        return receipt;
    }
}
var p = new Payments();
p.pay("8f3a", 1850)                                      // "receipt-1 for 1850"
p.pay("8f3a", 1850)                                      // "receipt-1 for 1850", not charged again
p.pay("c771", 1850)                                      // "receipt-2 for 1850", a new intention
```

In real life, the map is a table, and the most important thing about it is one word:

```text
BEGIN;
INSERT INTO idempotency (key, request_hash) VALUES ('8f3a', '…');   -- UNIQUE(key)
INSERT INTO payment …;
UPDATE idempotency SET response = '{"receipt": 1}' WHERE key = '8f3a';
COMMIT;
```

**UNIQUE** and **one transaction**. If two attempts come at the same moment, the second waits at the `INSERT` until the first has finished, and then gets "already exists" → read the saved answer.

:::quiz
questions:
  - q: "The app creates a new key for each attempt. What does it do?"
    options: ["More security", "Nothing at all: for the server each is a new intention, so paid twice", "Better logs", "It's faster"]
    answer: 2
    why: "Create the key when the payment page opens, and keep it across restarts of the app."
  - q: "The same key, but this time ₹9,000. What does the server answer?"
    options: ["An error: the same key with different content is a bug in the client", "The old answer", "It pays ₹9,000", "It pays the difference"]
    answer: 1
    why: "That's what `request_hash` is for. Silently returning the old answer would hide the bug."
:::

Often you don't even need a key, because the operation can be formulated so that it doesn't matter:

:::sort
prompt: "What happens if it's done twice?"
buckets: [No harm done, Needs a key]
items:
  - {text: "\"Set status to PAID\"", into: No harm done, why: "Twice PAID is PAID."}
  - {text: "\"Balance minus 1,850\"", into: Needs a key, why: "Twice minus is twice minus."}
  - {text: "\"Create an order with the ID that I supply\"", into: No harm done, why: "The second hits UNIQUE. The ID **is** the key."}
  - {text: "\"Send an SMS\"", into: Needs a key, why: "And even then: the SMS provider has to cooperate too."}
:::

## The second problem: writing in two places

Paid. Now the seat service, the email and accounting are to learn of it, via a message.

:::compare
title: Whatever the order, there's a gap
tabs:
  - label: First database, then message
    text: |
      `COMMIT` … crash … (message never sent)

      Paid, but no seat reserved, no email. Nobody notices, until the customer's standing at the platform.
  - label: First message, then database
    text: |
      Message sent … `ROLLBACK`

      Seat reserved and "Thank you for your payment!", but never paid.
  - label: Outbox
    text: |
      Put the message **into the same database**, in the same transaction, as a row in the table `outbox`. A small worker picks it up and sends it. Both or neither.
:::

:::slides
title: The outbox
nodes:
  s: service 0,1.4 Pay
  d: db 4.8,0 payment
  o: doc 4.8,2.8 outbox
  w: worker 9.6,2.8 Sender
  q: stream 14,2.8 Kafka
frames:
  - title: "One transaction, two rows"
    text: "`INSERT payment`, `INSERT outbox`, `COMMIT`. If it crashes, neither is there."
    links: ["s ~> d", "s ~> o"]
    hot: [d, o]
  - title: "Send"
    text: "The worker reads open rows, sends them, and ticks them off."
    links: ["s -> d", "s -> o", "o ~> w", "w ~> q"]
    hot: [w]
  - title: "Crash after sending, before ticking off"
    text: "After the restart it sends the same one **again**. A message can thus arrive twice, but never be lost."
    links: ["o ~> w: again", "w ~> q: twice"]
    hot: [q]
:::

It's like the outgoing post tray in an office: whoever signs the contract puts the letter in the tray, in the same movement. Somebody comes and takes the post away. When exactly doesn't matter.

:::note
kind: insight
title: "At least once"
text: "\"Exactly once\" over the network doesn't exist, there you choose between \"perhaps never\" and \"perhaps twice\". Twice is the better choice, **if the recipient can cope with it**: remember the message ID in a table, in the same transaction as the effect. Known? Skip it. That's the same key as above, only on the other side. *At least once + idempotent = effectively once.*"
:::

:::order
prompt: "Build the payment operation"
items:
  - "The app creates the key and sends it along"
  - "Transaction: insert the key"
  - "Insert payment and outbox row"
  - "Save the answer with the key, COMMIT"
  - "The worker sends the message"
  - "Recipients check whether they know the message ID"
why: "At every point the power may go, and after the restart it's either not begun or gets finished. Go through it line by line, it's worth it."
:::

:::video
youtube_id: 5YLpjPmsPCA
title: "What is the Transactional Outbox Pattern? | Designing Event-Driven Microservices"
channel: Confluent
minutes: 6
why: "The problem of writing twice and the solution, briefly and drawn well."
:::

:::think
prompt: |
  The payment itself is with a foreign provider, via HTTP. So: `INSERT key` → call the provider → `INSERT payment`. You can't hold a transaction open during the call, nor can the provider be "rolled back". What do you do so that a crash after the call isn't a disaster?
answer: |
  Write down **what you're about to do** before you do it.

  1. Transaction 1: `payment` with status **PENDING** and a number of its own (`pay_812`). COMMIT.
  2. Call the provider, **with `pay_812` as their idempotency key**. (All the major ones support this.)
  3. Transaction 2: status **PAID** or **DECLINED**, plus an outbox row. COMMIT.

  Now go through where it can crash:

  - Before 2: PENDING in the table, nothing paid.
  - After 2: PENDING in the table, but paid!
  - In step 2, timeout: we don't know.

  All three look the same: **PENDING for longer than a minute.** For that a small job runs that asks the provider: "What about `pay_812`?" Or it simply sends the same call again, with the same key. That's harmless, that's exactly what it's for.

  And what does the user see in the meantime? Not "error" but the truth: "Your payment is being checked. You'll get an email." And the button is no longer there.

  In addition every night a comparison: list from the provider against your own table. Whatever's only on one side is reported. That sounds old-fashioned, and it's what every bank does. All the clever patterns reduce the number of cases. The comparison finds those that nobody thought of.
:::
