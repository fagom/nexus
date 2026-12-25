---
title: SQL around the globe
level: staff
minutes: 16
summary: One database on three continents that behaves like a single one. For a long time that was considered impossible. How Spanner does it, and what you pay for it.
outcomes:
  - Explain why each area is a small group with its own leader
  - Describe what the waiting before the confirmation is good for
  - Judge when you need it, and when a normal database is enough
key_points:
  - The data is divided into areas, and each area is a small group that agrees using Paxos or Raft.
  - A transaction over several areas asks all the leaders. As these are groups, one crash doesn't block anything.
  - A clock that knows its own error, plus a short wait, gives an order that's valid worldwide.
  - How fast it is depends on where the leaders are and on how many areas a write touches.
references:
  - {kind: paper, title: "Spanner: Google's globally-distributed database", url: "https://research.google/pubs/spanner-googles-globally-distributed-database-2/", source: Google, minutes: 50, why: "The original paper from 2012. Section 3 on TrueTime is the most interesting."}
  - {kind: docs, title: TrueTime and external consistency, url: "https://cloud.google.com/spanner/docs/true-time-external-consistency", source: Google Cloud, minutes: 12, why: "The same thing, briefly and without formulas."}
  - {kind: docs, title: CockroachDB architecture, url: "https://www.cockroachlabs.com/docs/stable/architecture/overview", source: Cockroach Labs, minutes: 15, why: "A related system without special clocks. The comparison shows which part of it is really essential."}
interview:
  - q: What does commit wait buy you?
    level: staff
    a: The guarantee that the timestamps correspond to real order. If transaction 1 is finished before transaction 2 begins, no matter where in the world, then 1 has the smaller timestamp. For that, Spanner takes a time that's certain not to lie in the past and waits until it's certain to be over everywhere, before it confirms. That makes snapshots possible that need no locks. You read as of a point in time, and see everything that was finished by then, and nothing else.
  - q: When would you advise against it?
    level: staff
    a: If a single region is enough, because then I pay for something I don't use. If data naturally belongs to one place, a home region per customer with an ordinary database is simpler and faster. And when a lot is written in one place, such as one counter, since every write needs an agreement between regions. It pays off if data really is shared worldwide and has to be right, such as accounts, stock or a directory of all customers.
---
Three scribes in three cities keep the same book. Every one of them may write in it. And at any time, everyone should see **exactly the same**, as though there were only one.

For decades, the answer was: *"That's not possible. Choose: either distributed or correct."*

Then in 2012 Google published a paper about a database called **Spanner**, and it did it after all. It didn't defeat physics. It negotiated very cleverly with it.

## Many small committees

A single committee for all the world's data would be hopelessly overburdened. So the data is cut up by key into thousands of areas. For each area there's a **small group** of, say, five copies in different regions, with a leader. A write is valid as soon as the majority has it (you know this from the lesson on consensus).

:::slides
title: A transfer around the globe
nodes:
  c: client 0,1.5 Mia
  a: region 4.6,0 Area A | leader in Frankfurt
  b: region 4.6,3 Area B | leader in Virginia
  x: db 10.6,0 Copies of A
  y: db 10.6,3 Copies of B
frames:
  - title: "Two areas are affected"
    text: Mia's account is in area A, and the shop's in area B. Both must change, or neither.
    links: ["c ~> a: −40", "c ~> b: +40"]
  - title: "Prepare"
    text: "Both leaders set locks and have it confirmed by their majorities: \"I could do that.\""
    links: ["a ~> x", "b ~> y"]
  - title: "Decide"
    text: One of them takes charge, chooses a timestamp, and has the decision confirmed by its majority. From now on it's certain.
    links: ["a ~> x: decided", "a ~> b: valid"]
  - title: "And if one crashes?"
    text: "In the old procedure, everybody waited for the one that crashed. Here each participant is itself a **group**. Another takes over and knows where things stood."
    links: ["x -> a: new leader", "a ~> b"]
    hot: [a]
:::

That's the first trick. Two-phase commit had a bad reputation because a single crash stopped everything. If the participants are groups that don't die, the problem's gone.

## A clock that admits its error

The second trick is the famous one. You want everybody to be able to say: *"Show me the state of the world at 12:00:00.000."* For that, every transaction needs a timestamp that's true worldwide. But you know: **clocks lie.**

Google's answer isn't a perfect clock but an **honest** one. In each data centre there are GPS receivers and atomic clocks. If you ask for the time, you don't get a number but an interval: *"It's now certainly between 12:00:00.001 and 12:00:00.007."*

And then comes a move of disarming simplicity: **wait.**

:::order
prompt: "How does a transaction get its timestamp?"
items:
  - "Ask for the time, and get an interval"
  - "Take the later end as the timestamp"
  - "Wait until even the earliest possible time is after it"
  - "Only then confirm to Mia"
why: "If Mia has the confirmation, then the timestamp is in the past everywhere in the world. Every transaction that begins afterwards gets a greater one, no matter on which continent. The waiting takes about as long as the clocks are uncertain, a few milliseconds."
:::

:::quiz
questions:
  - q: "The GPS receivers fail, and the uncertainty rises from 5 to 50 milliseconds. What happens?"
    options: ["Writing becomes slower, because the wait is longer, but it stays correct", "The data becomes wrong", "Nothing", "The database stops for good"]
    answer: 1
    why: "That's the beauty of honest uncertainty. If it's bigger, you wait longer. Correctness doesn't depend on the clock being good, only on it telling the truth about how bad it is."
:::

What have you gained? **Reading without locks.** A report over all accounts chooses a point in time and reads the state at that moment, consistent worldwide, without disturbing any writer. And for reading "as of ten seconds ago", the nearest copy is enough, with no detour to the leader.

CockroachDB manages without atomic clocks. It uses hybrid clocks, and when two events lie too close together to be told apart, a transaction repeats itself. A little less strict and usable on any computer.

## What it costs

There's no trick for the speed of light.

:::compare
title: How long does a write take?
tabs:
  - label: Copies in one region
    text: |
      Majority across three zones. **A few milliseconds.** Survives the failure of a zone.
  - label: Copies on one continent
    text: |
      Majority across, say, Frankfurt, Ireland and Stockholm. **20 to 40 ms.** Survives the failure of a region.
  - label: Copies worldwide
    text: |
      Majority across oceans. **100 ms and more**, per agreement. And if a transaction touches several areas, there are several.
:::

So the **placement** decides nearly everything. If the leader of Mia's data sits in Frankfurt and she lives in Berlin, it's quick. If it sits in Virginia, every write is slow. Good systems allow you to determine per row or per table where the leader and the copies live.

:::sort
prompt: Is it worth it here?
buckets: [Yes worth it, Not worth it]
items:
  - {text: "A directory of all user names that must be unique worldwide", into: Yes worth it, why: "Really shared, has to be right, and is rarely written."}
  - {text: "Orders of customers who live on one continent", into: Not worth it, why: "A home region with an ordinary database."}
  - {text: "A like counter", into: Not worth it, why: "It may be inaccurate, and every write would need an agreement."}
  - {text: "Accounts of a bank with customers all over the world", into: Yes worth it, why: "Correctness across areas is the core of the product."}
:::

:::cards
title: Pitfalls that people only notice later
items:
  - {front: "IDs that count upwards", back: "All new rows land in the same area, so with the same leader. Random IDs distribute the load."}
  - {front: "A transaction over 50 rows", back: "Perhaps 50 areas, and the slowest decides. Keep together what belongs together, for example orders under their customer."}
  - {front: "Asking the database ten times, one after another", back: "In your own data centre 10 ms, and here perhaps half a second. Combine questions."}
  - {front: "Transactions that fail and have to be repeated", back: "Normal in such systems. The program must be able to do it, or errors will reach the user."}
:::

:::note
kind: insight
title: Did it beat CAP?
text: "No, and Google says so itself. If a region's cut off from the majority, it can't write there. Spanner is a CP system. In practice that hardly ever happens, because Google runs its own cables between its data centres. The trick is partly mathematics and partly **very good plumbing**."
:::

:::think
prompt: |
  A start-up with customers in Germany and the USA wants to begin with a worldwide SQL database "so that we never have to migrate". 200 orders a day so far. What do you advise?
answer: |
  The wish behind it is understandable. A migration under pressure is awful. But the price is being paid daily: higher costs, slower writes, peculiarities when programming (repeating transactions, choosing keys carefully) and fewer people who know about it. In return for a problem that might come in three years' time.

  200 orders a day fit a thousand times over into one ordinary Postgres. American customers feel the distance when *loading* the page, and a CDN takes care of that. When placing the order, 100 ms more don't matter.

  What does keep the door open, at no cost: put the **customer ID** on every table, and never link data of two customers. Then you can later move customers individually to a second region. Use random IDs instead of consecutive ones. And stick to ordinary SQL, because several worldwide databases speak the Postgres dialect. That makes a later switch a project of weeks and not of years.

  One question could tip the balance: does the data of German customers have to stay in the EU? If so, that's a decision for today. But the answer is then two separate databases and not one that spans both.
:::
