## 1
### You have run out of the easy answers

Your orders database has had a good life, and each time it struggled there was a standard fix.

- Slow queries? You added **indexes**.
- Too many reads? You added **read replicas** and a **cache**.
- Still too slow? You bought a **bigger machine**. Then a bigger one.

Today it holds 12 TB and takes 40,000 writes a second at peak, on nearly the largest machine your provider sells. Go down the list again and notice that none of it helps.

### Why each fix has stopped working

**Replicas do not reduce writes.** Every replica applies every write. With five replicas, you have six machines each doing 40,000 writes a second. You multiplied the work.

**A cache does not reduce writes either.** A new order has to be stored. There is nothing to serve from memory.

**Indexes make writes slower**, since each one must be updated on every insert.

**A bigger machine does not exist**, or costs several times more for a little more headroom.

And the size itself has started to hurt, in ways that do not show up on a latency graph:

| Operation | At 500 GB | At 12 TB |
|---|---|---|
| Restore from backup | about an hour | **most of a day** |
| Build a new replica | about an hour | most of a day |
| Add an index to the biggest table | minutes | many hours |

Read the first row as a business statement: **if this database is lost, the company is closed until tomorrow.**

### The idea

If one machine cannot hold all the orders or take all the writes, **give each machine only some of the orders.**

A hospital that outgrows one records office does not hire a clerk who files faster. It opens four offices: surnames A to F here, G to L there, and so on. Each office has a quarter of the paper and a quarter of the visitors.

For a database, this is called **sharding**, and each piece is a **shard**.

### Replication and sharding are different things

These get mixed up constantly, so fix the difference now.

```
Replication: every machine has everything
  [ A B C D ]   [ A B C D ]   [ A B C D ]

Sharding: every machine has a part
  [ A ]   [ B ]   [ C ]   [ D ]
```

- **Replication** is for surviving failures and serving more reads.
- **Sharding** is for more writes and more data than one machine can manage.

Real systems use both: the data is split into shards, and **each shard has its own replicas.**

### Do not do this early

Sharding is one of the most expensive decisions in this course. After it, some queries need several machines, some transactions stop working, and every migration happens N times. A team that shards at 200 GB has taken on years of complexity to solve a problem it does not have.

So the order in an interview, and in life, is: indexes, caching, replicas, a bigger machine, moving unrelated tables elsewhere, archiving old rows. **Then shard**, and say what number forced it.

### Reading the diagram

One order service and one database, with writes going into it. At the top: 12 TB, 40,000 writes a second, **1 shard**, and "hottest" at 100. Hottest is the share of traffic on the busiest shard, in percent. With one shard it is all of it. Watch that number through the lesson.

### What an interviewer will push on

*"The database is slow. Would you shard it?"* The trap is saying yes. Ask what is slow. If it is reads, replicas or a cache. If it is one query, probably an index. Shard when **write throughput or data size** exceeds what one primary can do, and say the number.

> **New words**
> - **Shard:** one of several databases that each hold a distinct part of the data.
> - **Sharding (horizontal partitioning):** splitting the rows of a dataset across several machines.
> - **Primary:** the database server that accepts the writes.

### Check yourself

**1. A 300 GB database is at 90% CPU, almost all from reads. Shard or not?**
Not yet. Add an index where needed, a cache or read replicas. The problem is reads and the data fits easily on one machine.

**2. What is the difference between a replica and a shard?**
A replica holds a copy of the same data. A shard holds a different part of the data.

## 2
### Four databases, one question

We take four database servers and decide that each order will live on **exactly one** of them. That immediately creates the question the whole design hangs on. When a request arrives, **which of the four do we talk to?**

It must be answerable quickly, without asking all four, and it must give the same answer every time. An order written to shard 2 and looked for on shard 3 might as well not exist.

### A function of the row

The answer is to compute the location from something in the row itself. That something is called the **shard key**. A simple version:

```python
def shard_for(customer_id):
    return hash(customer_id) % 4
```

`hash` turns the id into a large, well-scrambled number. `% 4` takes the remainder after dividing by 4, which is always 0, 1, 2 or 3. (In real code use a stable hash function. Python's built-in one changes between runs for strings.)

### Follow two requests

**Priya, customer 7, places an order.**

1. The request reaches the order service.
2. The router computes `hash(7) % 4` and gets 2.
3. The insert goes to **shard 2**. The other three never hear about it.

**A week later she opens "My orders".**

1. The router computes `hash(7) % 4`. It gets 2, because the same input always gives the same output.
2. One query to **shard 2** returns everything.

Nobody stored "Priya is on shard 2" anywhere. It is recomputed each time.

### Where the router lives

The piece that does this computation can be in one of three places:

| Where | How | Trade-off |
|---|---|---|
| In your application | A library in each service | No extra hop. Every service must use the same logic |
| A proxy | A process in front of the shards, such as Vitess for MySQL | Apps stay unaware. One more component to run |
| In the database | The database shards itself, as in DynamoDB or CockroachDB | Least work for you. You still choose the key |

### What it bought

| | One database | Four shards |
|---|---|---|
| Data per machine | 12 TB | about 3 TB |
| Writes per machine | 40,000/s | about 10,000/s |
| Restore one machine | most of a day | a few hours |
| One machine fails | Everyone is down | **About a quarter of customers are affected** |

The last row is an underrated benefit. It is called reducing the **blast radius**.

### What it took away

Be just as clear about this, because it is what an interviewer wants to hear.

- **Queries across customers got hard.** "Revenue today" must ask all four shards and add up the answers.
- **Joins across shards are gone**, in the ordinary sense.
- **Transactions across shards are gone**, in the ordinary sense. `BEGIN ... COMMIT` works inside one database. If one operation must change shard 1 and shard 3 together, you now need a more complicated protocol.
- **Unique constraints are per shard.** Two shards will each happily create order number 5513, so ids must be generated in a way that is unique globally.
- **Schema changes happen four times**, and can succeed on three and fail on one.

None of these is fatal. All of them are work you did not have yesterday.

### Reading the diagram

The order service now talks to a router, and the router to four shards. At the top: still 12 TB and 40,000 writes a second in total, because sharding does not reduce the work, it divides it. **Hottest has fallen from 100 to 26**, close to the ideal 25.

### What an interviewer will push on

*"Where do you keep the small tables, like the list of countries or product categories?"* A good answer: **copy them to every shard.** They are tiny, change rarely, and having them locally means queries on a shard can still join against them. These are often called reference tables.

> **New words**
> - **Shard key:** the value used to decide which shard a row belongs on.
> - **Router:** the component that maps a shard key to a shard.
> - **Modulo (`%`):** the remainder after division, used to map a number into a fixed number of buckets.
> - **Blast radius:** how much of the system is affected when one part fails.

### Check yourself

**1. With 4 shards and 40,000 evenly spread writes a second, how many does each shard take?**
About 10,000.

**2. After sharding, a monthly report that was one SQL query is now slow and awkward. Why?**
It needs data from every shard, so it must query all of them and combine the results. Reports like this often move to a separate analytics store.

## 3
### The most important decision in the lesson

We said "compute the shard from something in the row". **Which something?** An order row has several candidates: its own id, the customer, the date, the country. They produce completely different systems, and changing your mind later means moving every row you have.

### Try the first idea: shard by order id

It sounds natural. It is the primary key, and it spreads perfectly evenly. Now serve the most common screen in the app, "My orders", for Priya, who has 12 orders:

```
order 5513  → shard 1
order 6021  → shard 4
order 6890  → shard 2
order 7755  → shard 3
...
```

Her orders are sprinkled over all four shards. And the router cannot help, because **we know her customer id and not her order ids.** So the app must:

1. Send the query to shard 1, shard 2, shard 3 and shard 4
2. Wait for all four, which means waiting for **the slowest**
3. Merge the results and sort them by date

This is called **scatter-gather**. Every page view costs four queries. At 40 shards it costs forty. **Adding shards makes this query more expensive**, which is the opposite of scaling.

### Now shard by customer id

All of Priya's orders are on shard 2, because they all have `customer_id = 7`.

1. Router: customer 7 is on shard 2
2. One query to shard 2. Done

One machine, whether there are 4 shards or 400. And as a bonus, a transaction that touches several of her orders works normally, because they are all in one database.

### The rule

> **Choose the key that keeps your most frequent query on one shard.**

The procedure that follows from it takes a minute:

1. List the top queries and roughly how often each runs.
2. For each candidate key, mark which queries touch one shard and which touch all.
3. Pick the key that keeps the big ones on one shard.
4. **Say out loud which query you have just made expensive.**

### Do it for this system

| Query | How often | Key = order id | Key = customer id | Key = date |
|---|---|---|---|---|
| A customer's orders | 80% of traffic | All shards | **One shard** | All shards |
| One order by id | 15% | **One shard** | All, unless we know the customer | All shards |
| Orders today, for ops | 1% | All shards | All shards | **One shard** |

Customer id wins clearly. And the table tells you what to fix next: "one order by id" is 15% of traffic and would scatter.

### Fixing the runner-up

A neat trick: **put the shard inside the id.** When creating an order, make its id carry the partition of its customer:

```
order id:  0042-8a91f3c2
           ^^^^
           partition 42, taken from the customer
```

Now a lookup by order id reads the prefix and goes to one shard too. The alternative is a small lookup table from order id to customer id, which costs an extra read.

### What a good key looks like

- **Present in the frequent queries.** Otherwise you scatter.
- **Many distinct values.** `country` has about 200, and one of them might be half your business. You could never use more than 200 shards.
- **Evenly used.** No single value should own a large share of the traffic.
- **Unchanging.** If the key can change, a row has to move house when it does. A customer's id is fixed. Their city is not.

Date deserves a special warning. It looks tidy, and then **every order placed today goes to the same shard.** You have four machines and one of them does all the writing.

### In other products

It helps to see that the same reasoning gives different keys:

- **A chat app:** by conversation id, because you read "the messages in this conversation".
- **A B2B tool:** by company id, because nearly every query is within one company.
- **A ride-hailing app's live driver locations:** by geographic cell, because you ask "who is near here?".

### Reading the diagram

The router is now labelled "by customer_id", and a request lights up **one** arrow, to shard 2, marked "1 shard". That single arrow is what a good shard key buys you.

### What an interviewer will push on

*"You sharded by customer. Now sellers on the marketplace want to see all orders for their products."* That query crosses every shard. The standard answer: keep a **second copy organised for that query**, a seller-orders store keyed by seller id, updated asynchronously from the stream of new orders. One dataset, two layouts, one per access pattern.

> **New words**
> - **Scatter-gather:** sending a query to every shard and merging the answers.
> - **Cardinality:** the number of distinct values a column can take.
> - **Access pattern:** how data is typically read or written: by what key, how often.

### Check yourself

**1. A messaging app's main screen loads the last 50 messages in one chat. Shard by message id, sender id or chat id?**
Chat id. It puts all the messages for that screen on one shard.

**2. Why is `country` usually a poor shard key?**
Few distinct values and very uneven ones. One large country can overload its shard, and you cannot split beyond the number of countries.

## 4
### Two ways to draw the lines

We know the key. There is still a choice in how key values are assigned to shards, and it changes what the system is good at.

### Way 1: by range

Give each shard a contiguous run of values, like volumes of an encyclopaedia.

```
shard 1   customers A – F
shard 2   customers G – L
shard 3   customers M – R
shard 4   customers S – Z
```

**What it is great at:** range queries. "All customers from Ha to He" is entirely on shard 2, in order.

**What goes wrong:** look at what happens with a key that increases, such as time.

```
shard 1   Jan – Mar     idle
shard 2   Apr – Jun     idle
shard 3   Jul – Sep     idle
shard 4   Oct – Dec     ALL of today's writes
```

Every new row has today's date, so **every write goes to the last shard.** You paid for four machines and are using one. The same happens with auto-incrementing ids. This is the classic range-partitioning failure.

### Way 2: by hash

Run the key through a hash function first, and assign by the result.

```
hash("priya") → 9,114,220  → shard 1
hash("priyb") →   402,871  → shard 4
hash("priyc") → 6,630,019  → shard 3
```

Look at those three names. They are neighbours alphabetically and landed on three different shards. That is the point of a hash: **similar inputs give unrelated outputs.**

**What it is great at:** even spread. New customers, sequential ids, popular letters of the alphabet: none of it matters.

**What goes wrong:** the order is destroyed. "All customers from Ha to He" now has to ask every shard, because Ha and He could be anywhere.

### Side by side

| | Range | Hash |
|---|---|---|
| Get one key | One shard | One shard |
| Get keys between X and Y | **One or few shards** | All shards |
| Writes with an increasing key | **All on one shard** | Spread evenly |
| Balance by default | Depends on the data | Good |
| Used by | HBase, Bigtable | Cassandra, DynamoDB |

### You usually want both, on different columns

Look again at the actual query: *Priya's orders, newest first.* It has two parts:

- **Which customer?** An exact match. Hashing is perfect for it.
- **Newest first.** An ordering. That needs sorted data.

So do both. **Hash the first part to choose the shard, and keep rows sorted by the second part inside the shard.**

```
shard = hash(customer_id)          which machine

on that machine, sorted by created_at:
  customer 7   2026-12-17 19:04   order 9981
  customer 7   2026-12-09 11:30   order 9412
  customer 7   2026-11-28 08:15   order 8876
```

The query goes to one shard, and on that shard it reads the first 20 rows in order. Spread across machines by hash, sorted within a machine by time. This two-part key is one of the most reusable ideas in system design: it is what DynamoDB calls a partition key and a sort key, and what Cassandra calls a partition key and clustering columns.

### A warning about `% N`

We wrote `hash(key) % 4`. Ask what happens when we add a fifth shard and it becomes `% 5`:

```
hash = 9,114,220     % 4 = 0      % 5 = 0   stays
hash =   402,871     % 4 = 3      % 5 = 1   moves
hash = 6,630,019     % 4 = 3      % 5 = 4   moves
```

About **80% of all keys change shard.** On 12 TB, that means moving nearly 10 TB while serving traffic. So production systems do not use a raw modulo on the machine count. They use consistent hashing, the next lesson, or a fixed number of logical partitions, which is step 6.

### Reading the diagram

The two schemes side by side: range by `created_at` piling onto shard 4, and hash by `customer_id` spreading over shards 1 to 4. At the top, hottest is 26, what the hash scheme gives you.

### What an interviewer will push on

*"Your time-series database is range-partitioned by timestamp and one node is at 100%."* Name the cause, sequential keys all landing in the newest range, and give a fix that preserves the main query: partition by a hash of the device or series id, and sort by time within it.

> **New words**
> - **Range partitioning:** assigning contiguous ranges of key values to each shard.
> - **Hash partitioning:** assigning keys to shards by the value of a hash of the key.
> - **Sort key (clustering key):** the column that orders rows within a shard or partition.

### Check yourself

**1. You range-shard a table by auto-incrementing id across 8 shards. How many shards take the inserts?**
One: the shard holding the highest range.

**2. Which scheme makes "all orders for customer 7, newest first" efficient?**
Hash on `customer_id` to pick the shard, with rows sorted by `created_at` inside it.

## 5
### Everything was done correctly

You chose customer id as the key. You hashed it. You tested it and the four shards came out at 26, 25, 25 and 24%. It was a textbook result, and it ran beautifully for eight months.

Then sales signed a wholesale company that resells your products. They place **30% of all orders**, through your API, under one customer id.

### Follow what happens

`hash(wholesale_id)` gives some value, and that value belongs to shard 3. All of this customer's orders therefore go to shard 3. That is not a bug. **It is the rule we designed, working as intended.**

| | Before | After |
|---|---|---|
| Shard 1 | 26% | about 18% |
| Shard 2 | 25% | about 17% |
| **Shard 3** | 25% | **about 48%, and rising at their peak** |
| Shard 4 | 24% | about 17% |

When the wholesaler runs their morning import, nearly everything arriving is theirs and the hottest reading hits **95**. Shard 3's CPU saturates. Its queries queue.

### The part that gets you in trouble

Shard 3 is not only the wholesaler's shard. **It also holds a quarter of your ordinary customers.** They did nothing unusual and their checkout now takes eight seconds, because of a company they have never heard of. This is called a **noisy neighbour**.

And look at the dashboards you were probably watching. **Average CPU across the four shards: 45%.** Everything looks healthy. The average is hiding a machine on fire. Always graph the *maximum* shard alongside the average.

### "Add more shards"

It is the natural reaction, so follow it through. Go from 4 shards to 16.

Every other customer spreads out nicely over 16 machines. The wholesaler's id still hashes to **one value**, which lives on **one shard**. That shard still takes 30% of all orders.

This is the central insight of the step: **sharding divides keys between machines. It cannot divide a single key.** When the load is concentrated in one key, adding shards does nothing for it.

### Where hot keys come from

Real traffic is almost never evenly spread across keys, and it pays to have a few examples ready:

- **A very large customer** in a B2B product
- **A celebrity** with 100 million followers, in a social app keyed by user
- **A viral post**, in a system keyed by post
- **A flash sale**, in an inventory keyed by product: everyone wants the same row in the same minute
- **A default value.** Guest checkouts all recorded as `customer_id = 0`. This one is embarrassingly common

### Three different problems that look alike

Before fixing it, work out which one you have, because the remedies differ.

| Symptom | Example | Direction of the fix |
|---|---|---|
| One key, **too many reads** | A viral post being viewed | Cache it. Copies solve read problems |
| One key, **too many writes** | The wholesaler's orders | Split the key into several |
| One key, **too many writes to one value** | A like counter | Split the counter and sum the parts |

A cache is a great answer to the first and no answer at all to the second. Saying this distinction aloud is a strong move in an interview.

### Reading the diagram

Same four shards, same router, and now the arrow to shard 3 carries almost everything. At the top, **hottest has gone from 26 to 95** while the number of shards, the data and the total writes have not changed at all.

### What an interviewer will push on

*"How would you have found this before the customers told you?"* Per-shard dashboards with an alert on the ratio between the hottest and the median shard, and a periodic report of the top keys by traffic. And for a signing of that size, a capacity conversation *before* the contract starts.

> **New words**
> - **Hot key:** a single key that receives a disproportionate share of traffic.
> - **Hot spot:** a shard or node overloaded because of uneven load.
> - **Noisy neighbour:** a tenant whose load degrades service for others sharing the same resources.
> - **Skew:** an uneven distribution of data or traffic.

### Check yourself

**1. One product in a flash sale takes 60% of all inventory writes. Does going from 8 shards to 32 help?**
No. It is one key, and it still lives on one shard.

**2. Average shard CPU is 40% and customers report timeouts. What graph do you want next?**
CPU and latency per shard, or the maximum across shards. An average hides one saturated shard.

## 6
### Three tools, for three versions of the problem

Shard 3 is on fire because of one customer. There is no single magic fix. There are three standard techniques, and a mature system uses all of them.

### Tool 1: split the hot key

If one key is too big for one shard, **make it several keys.** For the wholesaler, append a small number to the key:

```python
def shard_key(customer_id, order_id):
    if customer_id in HOT:
        bucket = stable_hash(order_id) % 8
        return f"{customer_id}#{bucket}"
    return str(customer_id)
```

Their orders are now stored under `W#0`, `W#1`, ... `W#7`. Those are eight different keys, so they hash to different places. **Their 30% becomes eight slices of about 4%.**

The price is on reads. "All of the wholesaler's orders" now means querying all eight and merging. That is a deliberate trade: scatter-gather for the one customer who needs it, and one-shard reads for the millions who do not.

### Tool 2: give them their own machines

Sometimes the honest answer is that this customer is so large they are their own workload. Move them onto **dedicated shards.**

- They get the capacity they need
- Their import job can no longer slow down anyone else
- You can price it, maintain it and scale it separately

B2B companies do this routinely with their largest accounts. It does require that the router can say "this particular key goes there", which leads to the third tool.

### Tool 3: put a map between keys and machines

This is the most important of the three, and it is best set up on day one. The mistake in our original design was computing the **machine** directly from the key. Add a level of indirection:

1. Hash the key into one of **1,024 logical partitions**. This number never changes.
2. Keep a small **map** saying which machine currently holds which partitions.

```
partition = hash(key) % 1024        fixed for ever

map:  p0   – p255   → host A
      p256 – p511   → host B
      p512 – p767   → host C
      p768 – p1023  → host D
```

To add a machine, **you move some whole partitions to it and edit the map.** No key changes partition. Compare:

| Growing from 4 machines to 5 | Data that moves |
|---|---|
| `hash % number_of_machines` | about 80% |
| 1,024 partitions and a map | **about 20%**, the minimum needed |

It is like packing for a house move in labelled boxes. Reassigning a box to another van is easy. Re-deciding which box every fork goes in is not.

### How a partition moves while customers are using it

"Move some partitions" hides real work, and interviewers like to open it up. You cannot stop taking orders for six hours. The sequence is:

1. **Copy** partition 300 from host B to host E in the background.
2. **Catch up**: keep applying the changes that happened on B during the copy, by following its change log.
3. **Verify** that row counts and checksums match.
4. **Cut over**: pause writes to that one partition for a second or two, apply the last changes, point the map at E.
5. **Keep the old copy** for a while, so you can point the map back if something is wrong.

Only one partition is affected at a time, and only for seconds.

### Put it together

The finished design in the diagram:

- 1,024 logical partitions
- Ordinary customers spread over hosts A to D
- The wholesaler's key split, and placed on two dedicated hosts, E and F
- Hottest host: **35%**, down from 95

### How to say all this in an interview

> "I'd shard by customer id, since the main query is a customer's orders, hashed into 1,024 logical partitions with a map to physical hosts so we can rebalance without rehashing. Orders are sorted by time within a partition. The cost is that cross-customer queries scatter, so reporting goes to a separate store. The main risk is a very large tenant, which I'd detect with per-partition metrics and handle by splitting that key or moving them to dedicated hosts."

That is about thirty seconds, and it contains the key, the reason, the mechanism, the cost and the risk. That five-part shape is what a senior answer sounds like.

### Reading the diagram

The router holds a partition map. Below it are six hosts: A to D each owning 256 partitions, and E and F holding the split-up large tenant. At the top: still 12 TB and 40,000 writes, now on 6 shards, with the hottest at 35.

### What an interviewer will push on

*"An operation must debit customer A on one shard and credit customer B on another. What do you do?"* You no longer have an ordinary transaction. Options, roughly in order of preference: redesign so both rows share a shard if that is natural, use a **saga** with a compensating action if the second step fails, or use two-phase commit and accept that it is slow and can block. Then mention idempotency, because each step may be retried.

> **New words**
> - **Logical partition:** one of a fixed, large number of buckets that keys are hashed into, independent of how many machines exist.
> - **Partition map:** the lookup from logical partition to the machine that currently holds it.
> - **Rebalancing:** moving partitions between machines to even out data or load.
> - **Cut-over:** the moment traffic switches from the old location to the new one.

### Check yourself

**1. Why create 1,024 partitions when you only have 4 machines?**
So that growing later means moving whole partitions to new machines and updating a map, without changing which partition any key belongs to.

**2. You split a hot customer's key into 8 buckets. What got worse?**
Reading all of that customer's data, which now requires querying eight keys and merging the results.

**3. Name the steps to move a partition without downtime.**
Copy it, catch up from the change log, verify, cut over with a very short pause, and keep the old copy until you trust the new one.
