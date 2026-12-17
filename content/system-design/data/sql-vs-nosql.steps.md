## 1
### Start with a spreadsheet

You are building an online store, and on day one you keep orders in a spreadsheet. One row per order:

| Order | Customer | Email | Product | Price |
|---|---|---|---|---|
| 1001 | Priya | priya@old.example | Headphones | 4,000 |
| 1002 | Priya | priya@old.example | Charger | 900 |
| 1003 | Priya | priya@old.example | Phone case | 500 |

Then Priya changes her email address. **You now have to find and edit every row she appears in.** Miss one and your data says she has two email addresses, and nothing can tell you which is true.

### The relational idea

A relational database fixes this by **storing each fact once, in its own table, and pointing at it.**

```
customers                orders
id | name  | email       id   | customer_id | total
7  | Priya | priya@new   1001 | 7           | 4000
                         1002 | 7           |  900
                         1003 | 7           |  500
```

Her email is now in one place. Each order just says `customer_id = 7`. Changing the email is one edit, and it is impossible for the orders to disagree about it.

### Putting it back together: the join

The obvious worry is that the data is now in pieces. SQL, the language these databases speak, reassembles it on request:

```sql
SELECT o.id, o.total, c.email
FROM orders o
JOIN customers c ON c.id = o.customer_id
WHERE c.name = 'Priya';
```

In English: take each order, find the customer row whose id matches, and show them together. This is a **join**, and it is the superpower of the model. You can ask questions nobody planned for when the tables were designed: *which customers who bought headphones last March have not ordered since?* is one query.

### The other superpower: transactions

Placing an order is several changes:

1. Reduce headphone stock from 1 to 0
2. Create the order
3. Record the payment

Suppose the server crashes between 1 and 2. **The stock is gone and there is no order.** You have lost a pair of headphones into thin air.

A transaction makes the three changes into one:

```sql
BEGIN;
UPDATE products SET stock = stock - 1 WHERE id = 42;
INSERT INTO orders (customer_id, total) VALUES (7, 4000);
INSERT INTO payments (order_id, amount) VALUES (1004, 4000);
COMMIT;
```

Either all three happen or none do. A crash halfway through undoes the first part. For anything involving money, seats or stock, this is hard to live without.

### And a schema

You declare in advance that `total` is a number and that every order must belong to a customer that exists. The database **refuses** to store an order for customer 99999 if there is no such person. That feels like friction on day one. In year five, it is the reason your data is still trustworthy.

### Reading the diagram

Three tables, customers, orders and order lines, joined by one-to-many links: one customer has many orders, one order has many lines. That shape, things that own lists of other things, describes a huge proportion of business software, and relational databases were built for it.

### What an interviewer will push on

*"Why not store the customer's name and email directly on each order? It would save a join."* Sometimes you should, deliberately: an invoice must show the address **as it was when the order was placed**. But for facts that should change everywhere at once, copying them means updating many rows and risking disagreement. Knowing both halves of that answer is the point.

> **New words**
> - **Relational database:** a database that stores data in tables of rows and columns, linked by keys. Postgres and MySQL are examples.
> - **Schema:** the declared structure of the data: which tables exist, which columns, of what types.
> - **Foreign key:** a column that points at a row in another table, such as `customer_id`.
> - **Join:** combining rows from two tables where their keys match.
> - **Transaction:** a group of changes that either all take effect or none do.
> - **SQL:** the query language of relational databases.

### Check yourself

**1. A customer's phone number appears in 40 rows of one big table, and support says it is different in three of them. What design problem is this?**
The same fact is stored many times. It belongs once, in a customers table, with the other rows pointing to it.

**2. A bank transfer subtracts from one account and adds to another. What feature do you need, and why?**
A transaction. A failure between the two steps must not leave money subtracted and not added.

## 2
### The wrong way to choose a database

The wrong way is by reputation. "Mongo is flexible." "Cassandra scales." "Postgres is boring." None of those sentences is about your application, so none of them can tell you what to use.

The right way takes five minutes and is completely mechanical: **write down how the data will be read and written, then see what fits.** These are called *access patterns*.

### The five questions

**1. What do I look things up by?**
By a single id, always? By several different fields? By whatever an analyst thinks of on Tuesday? If it is always one key, many databases will do. If it is "anything", you want SQL.

**2. Do I need to combine things?**
Does a screen need the order *and* the customer *and* the products? That is a join. Some databases do it for you and some make you do it by hand in application code.

**3. What must change together?**
List the operations where a half-finished result would be a disaster. Stock and order. Debit and credit. If that list is long, you want strong transactions.

**4. How many writes per second, and how many reads?**
One well-run relational primary handles thousands to tens of thousands of writes a second. If you need 500, this question is over. If you need 500,000, it dominates everything else.

**5. How stale may a read be?**
A bank balance: not at all. A count of likes: nobody cares if it is five seconds behind. Allowing staleness opens up replicas, caches and databases that trade consistency for scale.

### Do it for the store

| Question | Orders and payments |
|---|---|
| Look up by? | Order id, customer, date, status, product... |
| Combine? | Constantly: orders with customers and items |
| Change together? | Yes: stock, order, payment |
| Volume? | 2,000 writes a second at peak |
| Staleness allowed? | None, where money is involved |

Read down the right-hand column and the answer has chosen itself: **many ways to query, joins, transactions, modest write volume, no staleness.** That is a description of a relational database. You did not need an opinion.

### Now do it for something else

Take a feature that stores a user's "recently viewed" list:

| Question | Recently viewed |
|---|---|
| Look up by? | User id. Only ever user id. |
| Combine? | No |
| Change together? | Nothing |
| Volume? | 50,000 writes a second |
| Staleness allowed? | Plenty. A missing item is harmless. |

Completely different column, completely different answer. A key-value store would be excellent here.

Notice what just happened: **the same company, the same product, two features, two right answers.** "Which database for an e-commerce site?" is not really a question. "Which database for this access pattern?" is.

### Write the queries down, literally

A technique that works very well in an interview: before naming any technology, write the top three queries on the board.

```
1. place order         (write, transactional)
2. orders for user X   (read, newest first)
3. order by id         (read, point lookup)
```

Now every choice you make can point at a line. "I'll index on user id and created-at because of query 2." That is what reasoning from requirements looks like.

### Reading the diagram

It is just the list of questions. Treat it as a checklist you run before drawing any database cylinder on a whiteboard.

### What an interviewer will push on

*"What would make you change your choice later?"* Name the measurable trigger: "If event writes grew past what one primary can absorb, I'd move that table out to a store partitioned by user. Orders would stay where they are, because they need transactions."

> **New words**
> - **Access pattern:** how an application reads and writes a piece of data: by what key, how often, and combined with what.
> - **Point lookup:** fetching one record by its key.
> - **Ad-hoc query:** a question that was not planned for when the system was designed.
> - **Consistency:** whether readers see the latest written value.

### Check yourself

**1. A feature stores feature flags read by user id millions of times a minute, written rarely, never joined. Does it need a relational database?**
Not particularly. It is a point lookup by key, so a key-value store or even a cache backed by any database fits.

**2. What is the first thing to write down before choosing a database?**
The main queries: what is read and written, by what key, how often.

## 3
### Then marketing asks for something

The store has run happily on Postgres for three years. Then a new requirement arrives: **record every click.** Every product viewed, every scroll past a banner, every item added and removed, to power recommendations.

Work out the volume. Two million people browsing at peak, each producing an event every 10 seconds: **200,000 events a second.** The orders system does 2,000 writes a second. This is a hundred times more.

### Run the five questions again

| Question | Click events |
|---|---|
| Look up by? | User id, newest first: "the last 100 things this user did" |
| Combine? | Never |
| Change together? | Nothing. Each event stands alone |
| Volume? | **200,000 writes a second** |
| Staleness allowed? | Seconds are fine. Losing a few events is annoying, not serious |

Compare it with the orders column from the previous step. **Every single answer is the opposite.**

### What happens if you just put it in Postgres anyway

It is the natural first move, so follow it through.

- **The primary saturates.** A single relational primary takes all writes. Well past tens of thousands a second it starts to struggle, and we want 200,000.
- **Each insert does work you do not need.** It is written to a log, placed in a table, added to every index, and tracked for transactional guarantees that nobody asked for on a scroll event.
- **The table grows without mercy.** 200,000 a second is about 17 billion rows a day. Indexes stop fitting in memory and get slower. Maintenance jobs run for hours.
- **And here is the real damage: orders slow down.** The click events share a disk, a CPU, a cache and a connection limit with checkout. **On your busiest day, the least important feature takes down the most important one.**

That last point is the one to say in an interview. The problem is not only "it won't scale". It is that two workloads with opposite needs are sharing one fate.

### "Can't we fix it without a new database?"

You should ask, because a new database is a large commitment. Cheaper moves, in order:

1. **Do you need all of it?** Sampling 5% of scroll events might serve the recommendation model just as well. 200,000 becomes 10,000 and the problem is gone.
2. **Batch the writes.** Collect events for a second and insert them in bulk. This multiplies what one database can take.
3. **Partition the table by day**, so that old data can be dropped cheaply.
4. **Put it in a separate Postgres**, so at least checkout is isolated.

If the company really needs all 200,000 a second, queryable per user within seconds, those run out, and it is time for a store built for this.

### What "built for this" means

A database designed for this workload makes a trade you can now predict:

- It splits data across many machines **by user id**, so 20 machines each take 10,000 writes a second.
- It writes by **appending**, which is far cheaper than updating in place.
- In exchange, it gives up joins, gives up multi-row transactions, and answers essentially one kind of question quickly: "rows for this user, in time order."

We do not need the things it gives up. That is precisely why it is a good trade **for this data.**

### Reading the diagram

A tracker on the left firing events at the same Postgres that runs the store. At the top, writes have gone from 2,000 to 200,000, joins says no, and the model is a question mark.

### What an interviewer will push on

*"Why not move everything to the new database, so you only run one?"* Because orders need transactions and flexible queries, which are exactly what the new store gives up. Running two databases has a real operational cost, and it is cheaper than rebuilding transactions by hand in application code.

> **New words**
> - **Primary:** the database server that accepts writes.
> - **Partition:** split data into parts, by some key or by time, stored or managed separately.
> - **Sampling:** recording only a fraction of events.
> - **Workload:** the kind and volume of reads and writes a system has to serve.

### Check yourself

**1. An events table in the main database causes checkout to slow down every evening. Name the underlying problem in one sentence.**
Two workloads with very different needs share the same resources, so load from one hurts the other.

**2. Give one thing to try before introducing a new database for high-volume events.**
Any of: sample the events, batch the inserts, or move them to a separate instance of the database you already run.

## 4
### "NoSQL" is four different things

The word only says what these databases are *not*. It lumps together systems that have almost nothing in common. There are four families worth knowing, and the best way to learn them is **the question each one answers instantly.**

### 1. Key-value: "what is stored under this key?"

It is a dictionary, running on many machines.

```
session:x7k2   →  {"user": 7, "expires": "18:30"}
cart:7         →  [42, 108]
```

You give a key, you get the value, in about a millisecond, and it scales out easily because each key can live on any machine. What you cannot do is ask "which carts contain product 42?" without reading every cart.

**Examples:** Redis, DynamoDB. **Good for:** sessions, carts, caches, feature flags.

### 2. Document: "give me this whole thing"

The value is a JSON document, and the database understands its contents.

```json
{
  "id": "p42",
  "name": "Headphones",
  "specs": { "wireless": true, "battery_hours": 30 },
  "images": ["front.jpg", "side.jpg"]
}
```

It shines when you read and write one object **as a unit** and different objects have different fields: headphones have battery hours, a shirt has a size. It gets awkward when documents need to reference each other heavily, because then you are doing joins by hand.

**Examples:** MongoDB, Couchbase. **Good for:** product catalogues, content, user profiles.

### 3. Wide-column: "give me the latest rows for this key"

This is the one that fits our click events, so it is worth a careful look. A table has two parts to its key:

- a **partition key**, which decides *which machine* the data lives on
- a **clustering key**, which decides *the order it is stored in* on that machine

```
partition: user_42          (lives on node 7)
  2026-12-17 19:04:11  viewed   headphones
  2026-12-17 19:03:58  added    charger
  2026-12-17 19:03:40  viewed   charger
  ...

partition: user_43          (lives on node 2)
  2026-12-17 19:04:09  viewed   shoes
```

Now look at our query: *the last 100 events for user 42.* Go to node 7, open partition `user_42`, read the first 100 rows. **One machine, one sequential read, however many billions of events exist in total.** The data is physically laid out as the answer.

The flip side: "how many people viewed headphones today?" would mean visiting every partition on every machine. You design these tables backwards, from the query.

**Examples:** Cassandra, ScyllaDB, Bigtable. **Good for:** events, messages, time series.

### 4. Graph: "what is connected to this?"

Nodes and the relationships between them are the primary data.

```
(Priya) -[follows]-> (Rahul) -[follows]-> (Aisha)
```

"Who do the people I follow follow?" is a short query here and a painful pile of self-joins in SQL, and it gets worse with each extra hop.

**Examples:** Neo4j, Neptune. **Good for:** fraud rings, recommendations by connection, permissions with nested groups.

### All four on one page

| Family | Instant at | Painful at | Choose it when |
|---|---|---|---|
| Key-value | Get by key | Anything else | You always know the key |
| Document | Read a whole object | Cross-object queries | Objects are self-contained and varied |
| Wide-column | Recent rows for a key, huge write rates | Queries across keys | Massive writes with a natural partition |
| Graph | Following relationships | Bulk scans and aggregates | The connections *are* the question |

### Reading the diagram

The store has split. Orders stay in Postgres. The tracker now writes 200,000 events a second into Cassandra, partitioned by `user_id`, and you can see one partition drawn out: `user_42` and its events. Checkout no longer shares anything with click tracking.

### What an interviewer will push on

*"You chose user id as the partition key. What can go wrong?"* One user can be enormous: a bot, or an account shared by a call centre, producing millions of events into a single partition on a single machine. This is a **hot partition**. The usual fix is to add a time bucket to the key, `user_42#2026-12-17`, so the data spreads out.

> **New words**
> - **NoSQL:** a loose label for databases that do not use the relational model.
> - **Partition key:** the part of a key that decides which machine stores a row.
> - **Clustering key:** the part of a key that decides the order of rows within a partition.
> - **Hot partition:** a partition receiving far more traffic than the others, overloading the machine that holds it.

### Check yourself

**1. Which family for "the last 50 messages in chat room 9", at very high write volume?**
Wide-column: partition by room id, cluster by time.

**2. You store carts in a key-value store keyed by user. Product wants "email everyone with headphones in their cart". Why is that awkward?**
The store can find a cart by user and cannot search inside values efficiently. You would scan every cart, or maintain a second index by product.

## 5
### The answer to give by default

If you are starting something new and have no unusual numbers: **use Postgres.**

That is not timidity, and it is worth being able to defend it with specifics.

- **It does far more than people assume.** JSON columns for document-like data. Full-text search that is good enough for years. Partitioned tables. Geographic queries. Vector search with an extension.
- **It scales further than people assume.** A large machine with read replicas serves companies with millions of users.
- **It keeps your options open.** You do not know yet what questions you will want to ask of your data. SQL will answer questions you have not thought of. A store designed around one query will not.
- **Migrating outward is easier than migrating back.** Moving one hot table out to a specialised store later is a well-trodden project. Discovering in year two that you need transactions, in a database that has none, is much worse.

### The same "document" need, in Postgres

To make the first point concrete, here are products with different fields per category, without adding a second database:

```sql
CREATE TABLE products (
  id    bigint PRIMARY KEY,
  name  text   NOT NULL,
  specs jsonb  NOT NULL
);

SELECT name FROM products
WHERE specs->>'wireless' = 'true';
```

### When to add something else

The test has two parts, and both should be true:

1. **A specific workload is measurably struggling**, or will by a date you can calculate.
2. **You can name the property you are buying and the property you are paying with.**

The second part is the discipline. Say it as a sentence:

> "I'm moving click events to Cassandra. **I'm buying** horizontal write scaling, because we need 200k writes a second. **I'm giving up** joins and transactions, which this data never uses."

If you cannot finish both halves of that sentence, you are not ready to add the database.

### The cost people leave out

A second database is not one more box on a diagram. It is:

- another system to back up, monitor, upgrade and secure
- another thing that can page you at 3 am
- expertise the team needs to have or hire
- and hardest of all, **data that now lives in two places and must be kept in step.** If creating an order should also record an event, and one write succeeds while the other fails, you have a consistency problem that did not exist before. There are good patterns for this, such as the outbox, which has its own lesson.

### Weak answers and strong answers

| Weak | Why it is weak | Strong |
|---|---|---|
| "NoSQL, because it scales" | Scales what, at what cost? | "Orders in Postgres. We do 2k writes/s and need transactions." |
| "Mongo, it's flexible" | Flexibility is not a requirement | "Postgres with a JSONB column, since only the specs vary." |
| "Cassandra for everything" | Throws away joins and transactions for no reason | "Cassandra for events only, partitioned by user and day." |

The pattern in the right-hand column: **a choice, the number or requirement behind it, and a boundary.** That is what is being assessed.

### Reading the diagram

The finished backend: one service, two stores, each arrow labelled with *why*. Transactions go to Postgres. High-rate appends go to Cassandra. If you draw two databases in an interview, label the arrows like this.

### What an interviewer will push on

*"A startup CTO tells you they've chosen five different databases for their MVP, one per microservice. React."* Be constructive and specific: with a small team and unknown product direction, the operational load and the cross-database consistency problems will cost more than any of the five gains. Suggest one Postgres with separate schemas, and identify the signal that would justify splitting one out.

> **New words**
> - **JSONB:** a Postgres column type that stores JSON in a form that can be queried and indexed.
> - **Read replica:** a copy of the database that serves reads.
> - **Outbox pattern:** writing an event into the same database transaction as the data change, and publishing it afterwards, so the two cannot disagree.

### Check yourself

**1. A new internal tool will have 500 users and complex reporting. Which database, and what is your one-sentence justification?**
Postgres. Volume is tiny and reporting means unpredictable queries with joins, which is what SQL is for.

**2. Complete the sentence for moving sessions from Postgres to Redis: "I'm buying ___ and giving up ___."**
Buying very fast lookups by key with built-in expiry, and relief for the primary. Giving up durability guarantees as strong as Postgres's and the ability to query sessions with SQL.

**3. What new class of bug appears the day you have two databases?**
A change that should happen in both can succeed in one and fail in the other, leaving them inconsistent.
