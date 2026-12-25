---
title: Sagas and the outbox
level: advanced
minutes: 16
summary: A trip consists of a flight, a hotel and a payment, in three different systems. What happens if the hotel is fully booked and the flight has already been paid for?
outcomes:
  - Break a process down into steps that can be undone
  - Reliably save something and tell others about it
  - Choose between a conductor and free events
key_points:
  - There's no simple transaction across several services. So you undo things instead of preventing them.
  - Do the steps that can't be undone last.
  - "Never save and send separately. Write the message into the same transaction, that's the outbox."
  - Every step can come twice and has to put up with it.
references:
  - {kind: article, title: "Pattern: saga", url: "https://microservices.io/patterns/data/saga.html", source: microservices.io, minutes: 8, why: "Both forms with sketches, brief and to the point."}
  - {kind: article, title: Reliable microservices data exchange with the outbox pattern, url: "https://debezium.io/blog/2019/02/19/reliable-microservices-data-exchange-with-the-outbox-pattern/", source: Debezium, minutes: 20, why: "The outbox with real tables and the log of the database as the messenger."}
  - {kind: paper, title: Sagas, url: "https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf", source: Garcia-Molina and Salem, minutes: 30, why: "The original from 1987. It was about long transactions in a single database, and it fits today's problem amazingly well."}
interview:
  - q: How do you keep an order, a payment and the stock consistent if they're in three services?
    level: advanced
    a: With a saga. First the stock is reserved, then the payment is authorised, then the order is confirmed. Each step is a local transaction and has a counter-step, such as releasing the reservation. If something fails, the counter-steps of what's been done are carried out. In between there are visible intermediate states such as "being processed", so I plan them as real states. Every step is idempotent, because it may be repeated, and the progress is stored, so that a crash in the middle can be continued.
  - q: What problem does the outbox solve?
    level: advanced
    a: The double write. If a service saves an order and then sends an event, it can crash in between. The order exists and nobody finds out. The other way round, the event may be out and the order missing. With the outbox, I write the event as a row into a table in the same transaction. Either both exist or neither. A separate process reads the table and sends, and repeats if in doubt. So events arrive at least once, and the receivers have to recognise duplicates.
---
You're planning a trip. Flight booked, paid for. Now the hotel: fully booked.

You can't undo the past. But you can **cancel the flight**. It isn't as if nothing had happened: there was a booking, there was a cancellation, perhaps a fee. But the matter is settled.

It's exactly like this when a process runs across several systems.

## Why there's no simple way

Within *one* database, a transaction takes care of everything: all or nothing. But the airline, the hotel and the bank have three databases, and nobody can draw a bracket around all three.

There's a procedure that tries, called **two-phase commit**. First, everyone is asked "could you?", and they hold everything for you. Then comes "do it!". If whoever is asking fails in between, everybody waits, with their hands on the goods. For services that belong to different teams or even companies, nobody wants that.

## The saga: forwards or orderly retreat

A **saga** is a sequence of small steps. Each is complete in itself, and each has a counter-step.

:::slides
title: An order in three steps
nodes:
  o: agent 0,1.5 Orders | conducts
  s: service 7.6,0 Warehouse
  p: service 7.6,1.5 Payment
  d: service 7.6,3 Delivery
frames:
  - title: "Step 1: reserve"
    text: The warehouse sets one pair of shoes aside for Mia. Not sold yet, just reserved.
    links: ["o ~> s: reserve"]
  - title: "Step 2: pay"
    text: The amount is authorised on the card.
    links: ["o ~> p: authorise 80 euros"]
  - title: "Step 3 fails"
    text: Nothing can be delivered to this address. What now?
    links: ["d -> o: not possible"]
    hot: [d]
  - title: "Retreat, in reverse order"
    text: "Release the authorisation, clear the reservation. Mia gets a message. In the end everything's in order again, but **not as though nothing had happened**: there was a trace, and that's a good thing."
    links: ["o ~> p: release", "o ~> s: clear"]
:::

The order isn't accidental. **What can hardly be undone goes at the end.** A reservation is cleared in a second. A parcel that's on its way can't be called back, and neither can an email.

:::order
prompt: "A saga for a concert ticket. In which order?"
items:
  - Reserve the seat for ten minutes
  - Authorise the amount on the card
  - Issue the ticket
  - Actually charge the amount
  - Send the email with the ticket
why: "First what's easy to undo. The email comes last, because no counter-step in the world fetches it back out of a mailbox. (Charging before issuing would be possible too, since money can be refunded, but it's a nuisance for the customer.)"
:::

:::quiz
questions:
  - q: "What happens if the *counter-step* fails, for example because the payment service is down?"
    options: ["The saga gives up", "The customer has to do it", "It's ignored", "It's repeated until it works, and if it never does, a person is informed"]
    answer: 4
    why: "Counter-steps mustn't fail for technical reasons. That's why they have to be repeatable without doing harm, and the progress has to be stored."
  - q: "While the saga is running, somebody looks at the stock. What do they see?"
    options: ["An intermediate state: reserved but not sold", "The state before", "The state afterwards", "Nothing"]
    answer: 1
    why: "That's the price. A saga has no isolation, everybody can see the intermediate states. So give them proper names, such as \"reserved\", instead of concealing them."
:::

## Who leads?

:::compare
title: Conductor or dance?
tabs:
  - label: Conductor
    text: |
      One service knows all the steps and gives the orders (**orchestration**).

      You can read in one place what happens, and see where a process is stuck. But this service must know everyone.
  - label: Dance
    text: |
      Everybody reacts to events: *paid* → the warehouse packs → *packed* → delivery picks it up (**choreography**).

      Loosely connected, nobody at the centre. But nowhere does it say what the whole looks like. With seven services, it's a puzzle.
:::

A rule of thumb: for two or three steps that hardly ever change, a dance is fine. For everything involving money and counter-steps, take a conductor. There are finished tools for it, such as **Temporal** or AWS Step Functions. They save every step, wait for days if necessary, and continue after a crash exactly where they were.

## The gap between saving and telling

Look closely at one single step. The service does two things: it **saves** the order and **sends** a message. Two systems. And in between, the power can go out.

:::slides
title: Two writes, one gap
nodes:
  s: service 0,1.5 Orders
  d: db 5.4,0 Database
  k: stream 10.8,1.5 Events
  w: worker 5.4,3 Messenger
frames:
  - title: "Save, then send"
    text: The order is saved. Then the service crashes. The warehouse never finds out about it. Mia waits for her shoes for ever.
    links: ["s ~> d: order 7", "s ..> k: never sent"]
    hot: [s]
  - title: "Send, then save"
    text: The other way round is no better. The warehouse packs an order that doesn't exist.
    links: ["s ~> k: order 7", "s ..> d: never saved"]
    hot: [s]
  - title: "The outbox"
    text: "The message is written into a table, in the **same transaction** as the order. Both or neither."
    links: ["s ~> d: order + message"]
  - title: "The messenger"
    text: A separate process reads the table and sends it. If it crashes, it reads again. Then the message may come twice, but it's never lost.
    links: ["w -> d: read", "w ~> k: send"]
:::

In code, it's surprisingly unspectacular:

```sql
BEGIN;
INSERT INTO orders (id, customer, total) VALUES (7, 'mia', 80);
INSERT INTO outbox (id, topic, payload) VALUES (gen_random_uuid(), 'order.placed', '{"id": 7}');
COMMIT;
```

The messenger can ask the table every second. Or it reads the log of the database, which contains every change anyway. This is called **change data capture**, and Debezium is the best-known tool for it.

:::sort
prompt: Does this have the double-write problem?
buckets: ["Yes", "No"]
items:
  - {text: "Save to the database, then publish to Kafka", into: "Yes", why: "The classic. The outbox helps."}
  - {text: "Two tables in the same database", into: "No", why: "A normal transaction is enough."}
  - {text: "Save to the database, then update the search index", into: "Yes", why: "If the second step fails, the search shows something old for ever."}
  - {text: "Save to the database, then send an email", into: "Yes", why: "Put the email into the outbox as well."}
:::

On the receiving side is its counterpart, the **inbox**: the receiver notes the ID of every message processed, in the same transaction as its result. If it comes again, it's skipped.

:::note
kind: tip
title: The best saga is none
text: "Before you build one, ask whether these steps really have to be in different services. If order and stock are always changed together, perhaps they belong in one database. An ordinary transaction is a hundred times simpler than the most beautiful saga."
:::

:::think
prompt: |
  A courier app: "accept order" sets the status in the database and then informs the restaurant over the network. Every week, there are a few orders that the restaurant never got, and a few that it got twice. Explain both, and fix them.
answer: |
  **Never got:** the status was saved, but the call failed or the service crashed before it. Nobody tried again. **Got twice:** the call worked, but the answer was lost. The service, or the impatient courier, sent it again.

  **The repair:** on accepting, write the status and a row "inform the restaurant about order 7" into the database, in one transaction. A messenger works through these rows, repeats failed ones with growing pauses, and only ticks them off when the restaurant has confirmed. That gets rid of the "never".

  For the "twice", each message carries the order number as a fixed ID, and the restaurant's system ignores any ID that it already knows. The tablet in the kitchen shows an order once, however often it arrives.

  What's still missing is the human case: the tablet has been off for ten minutes. If there's no confirmation after two minutes, someone should ring them. A saga needs an end even if the technology has done everything right.
:::
