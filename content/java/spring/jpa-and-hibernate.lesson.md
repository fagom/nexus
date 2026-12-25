---
title: The warehouse clerk with the catalogue
level: advanced
minutes: 12
summary: "You ask the clerk for an order, and they bring it. For the items they go again. And again. JPA is a helpful clerk who does a lot without being asked. Whoever knows what gets on with it. Whoever doesn't gets 101 queries for one page."
outcomes:
  - Explain the persistence context
  - Recognise and repair N+1
  - Map relations sensibly
  - Decide when plain SQL is better
key_points:
  - Within a transaction, each row is one object, and changes are saved by themselves.
  - Relations always lazy. Fetch deliberately what you need.
  - N+1 is the most common reason for slow pages.
  - For reading, records instead of entities.
  - Look at the SQL. Always.
references:
  - {kind: article, title: "N+1 query problem with JPA and Hibernate", url: "https://vladmihalcea.com/n-plus-1-query-problem/", source: Vlad Mihalcea, minutes: 12, why: "From the best-known expert, with all the variants and an automatic check."}
  - {kind: article, title: "The Open Session In View Anti-Pattern", url: "https://vladmihalcea.com/the-open-session-in-view-anti-pattern/", source: Vlad Mihalcea, minutes: 10, why: "Why you switch off a default setting of Spring Boot."}
  - {kind: docs, title: "Defining Query Methods", url: "https://docs.spring.io/spring-data/jpa/reference/jpa/query-methods.html", source: Spring Data, minutes: 20, why: "Queries from method names, @Query, projections."}
interview:
  - q: What's the N+1 problem, and what do you do about it?
    level: intermediate
    a: "One query loads N orders, and then for each its customer is loaded separately when it's accessed. With 100 orders that's 101 queries. I fetch what I need in one go, with JOIN FETCH or an EntityGraph, or for lists straight into a record. For several collections, batch fetching, so that there's no cross product. And in tests I count the queries, so that it doesn't come back."
  - q: What does open-in-view do, and why switch it off?
    level: advanced
    a: "It keeps the session open until the answer's been written. That's convenient, lazy relations still work when serialising. But it hides N+1, queries run in the JSON writer, and depending on what happened before the connection's held during that time. With it off I get a LazyInitializationException, and that's a good sign, I have to say in the service what I need."
---
A large warehouse, with a clerk and a catalogue. You say: "Order 7, please." They fetch it and put it on your table. You scribble on it: "status: paid". You needn't say anything more: **at closing time, the clerk notices themselves** what has changed, and puts it back in the right place.

That's JPA (with Hibernate as the best-known implementation). The table's called the **persistence context**.

```text
@Entity
class Order {
    @Id @GeneratedValue Long id;
    @Enumerated(EnumType.STRING) Status status;
    @ManyToOne(fetch = FetchType.LAZY) Customer customer;
    @OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
    List<Item> items = new ArrayList<>();
}

@Transactional
void pay(long id) {
    Order o = orders.findById(id).orElseThrow();
    o.status = Status.PAID;
}                        // no save()! At the commit Hibernate compares and sends the UPDATE
```

## What the clerk does without being asked

:::cards
title: What the clerk does by themselves
items:
  - {front: "Everything only once", back: "Ask twice for order 7 in the same transaction: the same object, one query."}
  - {front: "Notice changes", back: "At the commit they compare all objects on the table with how they were (*dirty checking*)."}
  - {front: "Fetch later", back: "`o.items` is only a slip at first. Fetched at the first access (*lazy*)."}
  - {front: "Collect", back: "Writes go to the database together, shortly before the commit or before a query (*flush*)."}
:::

## A hundred trips to the cellar

You want to show 100 orders with the customer's name:

:::slides
title: N+1
nodes:
  c: service 0,1.4 Code
  o: db 6,0 orders
  k: db 6,2.8 customers
frames:
  - title: "1 query"
    text: "`SELECT * FROM orders LIMIT 100`. Fine."
    links: ["c ~> o: 1 ×"]
    hot: [o]
  - title: "+ 100 more"
    text: "`o.customer.name` in the loop. For each, the clerk walks to the cellar: `SELECT * FROM customers WHERE id = ?`"
    links: ["c -> o", "c ~> k: 100 ×"]
    hot: [k]
  - title: "Together"
    text: "`SELECT o FROM Order o JOIN FETCH o.customer`. One trip, everything's there."
    links: ["c ~> o: 1 × with JOIN", "o <-> k"]
    hot: [c]
:::

:::bars
title: "100 orders with names, 1 ms per trip"
unit: ms
caption: "Only the travelling time, calculated. In the test with three orders, it's 4 against 1 and nobody notices."
items:
  - {label: "N+1: 101 queries", value: 101}
  - {label: "JOIN FETCH: 1 query", value: 1}
:::

There isn't one line that looks suspicious. `o.customer.name` could be a normal field. **That's why you've got to look at the SQL**: `logging.level.org.hibernate.SQL=debug` during development.

:::quiz
questions:
  - q: "You set the relation to `EAGER`, so that everything's always there. Good idea?"
    options: ["Yes, solves N+1", "Yes, for small tables", "No: now it's loaded always, also where nobody needs it, and with queries of your own it still causes N+1", "Only with a cache"]
    answer: 3
    why: "Watch out: `@ManyToOne` and `@OneToOne` are EAGER by default. Set them to LAZY, and fetch deliberately per use."
  - q: "`JOIN FETCH` on items (10 each) and on payments (5 each) at the same time. How many rows come per order?"
    options: ["50: every item with every payment", "15", "10", "1"]
    answer: 1
    why: "The cross product. (With two `List`s, Hibernate throws a MultipleBagFetchException.) Fetch one with a join, the other in batches: `hibernate.default_batch_fetch_size=50`."
:::

## Reading needs no clerk

For a list on a screen you don't want to change anything. So why put 100 entities with 30 columns on the table, and watch them?

```text
record OrderRow(Long id, String customer, long total) {}

@Query("""
    select new shop.OrderRow(o.id, c.name, o.total)
    from Order o join o.customer c
    where o.status = :status order by o.id desc""")
List<OrderRow> rows(Status status, Limit limit);
```

One query, three columns, no lazy surprise, and the record can go straight into the answer.

:::sort
prompt: "Entity, record or plain SQL?"
buckets: [Entity, Record, Plain SQL]
items:
  - {text: "Change an order and its items", into: Entity, why: "That's where JPA is strong."}
  - {text: "A list with 5 columns", into: Record, why: "Only fetch what's shown."}
  - {text: "Turnover per month with a comparison to last year", into: Plain SQL, why: "Window functions. SQL is made for that."}
  - {text: "Set 2 million rows to \"archived\"", into: Plain SQL, why: "One UPDATE, instead of loading 2 million objects."}
:::

:::note
kind: warning
title: Switch this off
text: "`spring.jpa.open-in-view=false`. Spring Boot switches it on by default (and warns when starting). The session then stays open until the JSON is written, and lazy queries run where nobody expects them. When it's off, you get a `LazyInitializationException`. Annoying, but honest: it tells you that you haven't said what you need."
:::

:::compare
title: More places people trip over
tabs:
  - label: equals and hashCode
    text: |
      Not over all fields, and no Lombok `@Data` on entities: it loads lazy relations, or goes round in circles. Compare by ID, with a fixed `hashCode`.
  - label: ddl-auto
    text: |
      `spring.jpa.hibernate.ddl-auto=update` in production: Hibernate changes your tables as it thinks fit. **Never.** `validate`, and changes through Flyway.
  - label: Large imports
    text: |
      The table gets full: 100,000 objects under observation. `flush()` and `clear()` every 1,000, or JdbcClient straight away. And `IDENTITY` as the ID strategy prevents batching when inserting, `SEQUENCE` doesn't.
:::

:::order
prompt: "A page with JPA is slow"
items:
  - "Switch on the SQL log and load the page once"
  - "Count: how many queries are there?"
  - "Many equal ones? N+1: JOIN FETCH or a record"
  - "Few, but slow? `EXPLAIN ANALYZE`, index"
  - "A test that counts the queries"
why: "Without counting, you're optimising an index for a query that runs 101 times."
:::

:::video
youtube_id: zwF5ADW6eKs
title: "Hibernate N+1 Problem & Its Solution | JavaTechie"
channel: Java Techie
minutes: 15
why: "Shows the 101 queries in the log, and how they disappear."
:::

:::think
prompt: |
  The team argues: "JPA only causes trouble, let's do everything in plain SQL" against "SQL in the code is from yesterday". You're to decide for a new project with 40 tables, many forms and five large reports. What do you say?
answer: |
  That both are right, about different halves.

  **Forms** (load, change, save, with sub-items and version numbers): JPA saves a great deal here. Finding out what has changed, inserting new items, deleting removed ones, all that by hand is monotonous and error-prone.

  **Reports and lists**: here JPA gets in the way. You want to say exactly which columns, which sum, which index.

  My proposal: **both, with a clear border.** Writing via entities, reading via records with `JdbcClient` or `@Query`. They share the same connection and the same transaction. (Only remember: if you've changed entities, `flush` before a plain SQL query.)

  And four rules that prevent 90% of the trouble:

  1. All relations LAZY.
  2. `open-in-view=false`.
  3. Entities never leave the service, to the outside only records.
  4. For the ten most important pages, a test that counts queries.

  The real question isn't "which tool" but "does somebody in the team know SQL?". JPA doesn't replace this knowledge, it presupposes it. If nobody can read an `EXPLAIN`, then start there. That'll still be useful when the next tool's in fashion.
:::
