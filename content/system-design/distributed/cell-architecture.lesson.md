---
title: Cells
level: staff
minutes: 13
summary: Instead of one big system, twenty small ones that know nothing of each other. When something breaks, it breaks for 5% and not for everybody.
outcomes:
  - Explain what the blast radius is and how cells limit it
  - Name the parts that aren't in any cell, and why they have to be so simple
  - Weigh up the benefits against the costs
key_points:
  - A cell is a complete copy of the system for some of the customers, with its own data.
  - Cells share nothing. As soon as they share something, that's the new weak point.
  - The router in front is the only common part, so it has to be as simple as possible.
  - New versions go to one cell first. That's often the greatest benefit in everyday life.
references:
  - {kind: docs, title: Reducing the scope of impact with cell-based architecture, url: "https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html", source: AWS, minutes: 60, why: "The most thorough guide, including the questions of size, routing and migration."}
  - {kind: article, title: "Slack's migration to a cellular architecture", url: "https://slack.engineering/slacks-migration-to-a-cellular-architecture/", source: Slack, minutes: 15, why: "A related variant. Each zone becomes a cell that can be drained within minutes."}
  - {kind: article, title: Workload isolation using shuffle-sharding, url: "https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/", source: Amazon Builders' Library, minutes: 15, why: "A clever trick with combinations. One bad customer then hits hardly anybody else."}
interview:
  - q: How is that different from sharding?
    level: staff
    a: With sharding, I split the data, but the application servers, caches, queues and deployment are usually shared by everybody. A faulty version or an exhausted connection pool then hits all the customers. A cell contains everything, from the entrance to the database, for a fixed set of customers. So it also isolates errors in code, configuration and load, and not just a broken database. In return, I operate everything many times over.
  - q: How large should a cell be?
    level: staff
    a: Small enough for its failure to be bearable and for me to be able to test it at full load, and large enough for the largest customer and for the fixed costs per cell to be acceptable. I set a hard maximum, find it out with a load test and never exceed it. If more customers come, I add cells rather than making them larger. So I always know how a cell behaves at its limit, because I've seen it.
---
Old ships had one large hull. A hole, and they sank.

Then partitions were put in. A hole, and one compartment fills up. The ship limps into the harbour.

Most large systems are built like the old ships. They have hundreds of servers, but **one** shared database cluster, **one** configuration, **one** deployment. One hole, and everybody's wet.

## The whole system, only smaller

The extent of the damage has a name, the **blast radius**. The question isn't only "how often does something break?" but "**how many** does it affect when it does?"

With a **cell architecture**, you build the complete system several times. Each cell has its own servers, its own database and its own queue, and serves a fixed part of the customers.

:::slides
title: From one ship to twenty compartments
nodes:
  k: crowd 0,1.5 All customers
  r: gateway 4,1.5 Router
  a: zone 8.8,0 Cell 1
  b: zone 8.8,1.5 Cell 2
  c: zone 8.8,3 Cell 3
frames:
  - title: "Each customer has a cell"
    text: The router looks up which cell the customer belongs to and passes them on. It does nothing else.
    links: ["k ~> r", "r ~> a", "r ~> b", "r ~> c"]
  - title: "A customer goes wild"
    text: Someone in cell 2 triggers a query that paralyses the database. Cell 2 is down. The others don't notice anything.
    links: ["r ~> a", "r ..> b", "r ~> c"]
    hot: [b]
  - title: "A new version"
    text: It goes to cell 1 first. If there's a bug in it, it hits 5% of customers. After a few hours of calm, the next ones follow.
    links: ["r ~> a: new", "r ~> b: old", "r ~> c: old"]
  - title: "Growth"
    text: Cells don't become larger. You add more. So you always know exactly how much one can bear.
    links: ["r ~> a", "r ~> b", "r ~> c"]
:::

With 20 cells, a failure hits 5% instead of 100%. The system doesn't break any **less often**. In fact *some* cell breaks more often than before. But "5% of customers for ten minutes" is a bad morning, and "everybody for ten minutes" is in the news.

:::quiz
questions:
  - q: "Twenty cells use the same login database. What's the blast radius if it fails?"
    options: ["5%", "50%", "0%", "100%"]
    answer: 4
    why: "Whatever is shared undoes the separation. When reviewing a cell design, look exclusively for shared parts at first."
  - q: "What are cells of no use against?"
    options: ["A query that paralyses a database", "A faulty version, if it's rolled out cell by cell", "A bug that's been dormant in all the cells and is triggered everywhere at midnight on the same day", "A customer with extreme load"]
    answer: 3
    why: "The cells are identical, so they have the same bug. Only differences in time, that is, staggered releases, protect against such things, and even they don't help with a fixed date."
:::

## The part in front

The router is the only thing that all share. So the rule is: **as stupid as possible**. It knows a table (customer → cell) and passes things on. No business logic, no database that it asks for every request. The table is in its memory, and if the source of the table fails, it goes on working with the last one.

:::compare
title: How does the router find the cell?
tabs:
  - label: In the name
    text: |
      `mia-ltd.example.com` leads straight to the right cell by DNS.

      **No router at all.** The most robust way, if customers have names of their own.
  - label: Table
    text: |
      Customer 42 → cell 7. Kept in memory.

      Flexible: large customers can move or get a cell of their own.
  - label: Calculated
    text: |
      A hash of the customer number.

      No table that could be missing. But nobody can be moved individually.
:::

## What fits, what doesn't

:::sort
prompt: Can this be divided well into cells?
buckets: [Good, Difficult]
items:
  - {text: "Accounting software for companies", into: Good, why: "Companies have nothing to do with each other. A perfect cut."}
  - {text: "A social network", into: Difficult, why: "Everybody's connected with everybody. Each page would need data from many cells."}
  - {text: "Shops on a shop platform", into: Good, why: "Each shop is a world of its own."}
  - {text: "One marketplace with a shared search", into: Difficult, why: "The search has to see all the products. Perhaps orders in cells, and the search separately."}
:::

And if it's difficult, there's often a second cut. Slack didn't make each customer's data into cells but the **zones**: each one works by itself as far as possible, so that a disturbed zone can be drained within minutes, no matter exactly what's wrong with it. You don't have to know the cause in order to stop the damage.

## The trick with the combinations

Sometimes a full copy is too expensive. **Shuffle sharding** gets surprisingly far with the same number of machines. Eight servers. Each customer gets **two** of them, in a random combination.

There are 28 possible pairs. If one customer brings down their two servers, only the few customers with *exactly the same pair* are completely down, about 1 in 28. Everybody else still has at least one server that works, and a second attempt is enough.

:::bars
title: How many customers are down completely if one brings down their servers?
unit: "%"
caption: "Eight servers. With 4 fixed pairs, a quarter is hit. With random pairs, it's one in 28."
items:
  - {label: "Everybody uses all of them", value: 100}
  - {label: "4 fixed pairs", value: 25}
  - {label: "Random pairs", value: 3.6}
:::

With more servers it becomes almost magical. With 100 servers and five for each customer, there are more than 75 million combinations.

## What it costs

:::cards
title: The other side
items:
  - {front: "Idle capacity", back: "Every cell needs its own reserve. Twenty small reserves are more than one large one."}
  - {front: "Twenty of everything", back: "Without complete automation it's hopeless. Nobody should ever change a single cell by hand, or they'll drift apart."}
  - {front: "\"How many orders today?\"", back: "Is spread over twenty databases. For that, you need a joint analytics copy."}
  - {front: "A customer has to move", back: "Moving between cells without interruption is a project of its own. Build it early, because you're bound to need it."}
:::

:::note
kind: tip
title: A small beginning
text: "You don't need twenty right away. **Two** already bring most of the benefit in everyday life: one with a few friendly customers, which gets every new version first, and one with all the others. It forces you to find the shared parts, and halves the worst case."
:::

:::think
prompt: |
  A software company with 3,000 business customers has had three complete outages in the past year: a faulty version, a customer with an import of 90 million rows, and an expired certificate. It's considering 30 cells. Which of the three would they have prevented, and what would you do first?
answer: |
  **The faulty version:** limited to one cell, 3% of customers, if it's released step by step. **The import:** likewise, only that cell. But for this a limit per customer would have been enough, and it's far cheaper. **The certificate:** probably not at all. If all the cells use the same one, or one of the same age, all of them expire at once. Automatic renewal and an alarm help there.

  So two of the three have simpler solutions. I'd do these first: a limit on the size of imports, automatic certificates, and releases to 1% of the servers before the rest. That takes weeks and not a year.

  Then the cells, but with two or three instead of 30. The boundary by customer is ideal, since companies have nothing to do with each other. On the way there, one will discover everything that's shared: login, billing, reports. That's the real work. If operating three cells is fully automatic, 30 are only a number. If it isn't, 30 are a catastrophe.
:::
