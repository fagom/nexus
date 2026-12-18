## 1
### Map: classes to tables

Imagine a **warehouse clerk who works from a paper catalogue**. For every product in the catalogue there's a page; for every unit on the shelf there's a row. The clerk could write each stock update by hand, but wouldn't it be easier to have an assistant who looks at the catalogue and says "I'll write the stock-card for you"? **JPA** (Jakarta Persistence) and **Hibernate** are that assistant: you describe how your Java classes correspond to database tables, and it generates the SQL.

The caption: *"Annotations describe entities and relations."* The picture shows one box: `query (10 authors)`.

### The object-relational mismatch

Java speaks in objects, references and collections; databases speak in rows, foreign keys and joins. The translation is awkward:

| Objects | Relational |
|---|---|
| A reference `order.customer` | A foreign key column `customer_id` |
| A `List<Item>` inside `Order` | Rows in `items` pointing back at `orders` |
| Inheritance hierarchies | No inheritance in tables (one table, many tables, or joins) |
| Identity by reference (`==`) | Identity by primary key |
| Navigate the graph freely | Each hop may need another query |

An **ORM** (object-relational mapper) bridges these. JPA is the **standard API**; **Hibernate** is the most widely used implementation; **Spring Data JPA** adds repository interfaces on top.

### Entities

```java
@Entity
@Table(name = "orders")
public class Order {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)       // database assigns the id
    private Long id;

    @Column(nullable = false, length = 20)
    private String reference;

    @Enumerated(EnumType.STRING)                                  // store "PAID", not 1 (ordinals break when reordered)
    @Column(nullable = false)
    private Status status;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)          // many orders → one customer
    @JoinColumn(name = "customer_id")
    private Customer customer;

    @OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<OrderItem> items = new ArrayList<>();

    @Version private long version;                                // optimistic locking (the transactions lesson)

    protected Order() {}                                          // JPA needs a no-arg constructor (can be protected)
    // business methods, getters; no setters that bypass invariants
}
```

Key mapping ideas:

| Concept | Annotation | Notes |
|---|---|---|
| Entity class | `@Entity`, `@Table` | One class ↔ one table |
| Primary key | `@Id`, `@GeneratedValue` | `IDENTITY` (auto-increment; disables insert batching), `SEQUENCE` (preferred on Postgres/Oracle; allows batching), UUIDs (application-generated) |
| Columns | `@Column` | Defaults are fine; set `nullable`, `length`, `unique` to match the schema |
| Relationships | `@ManyToOne`, `@OneToMany`, `@OneToOne`, `@ManyToMany` | The **owning side** has the foreign key; `mappedBy` marks the inverse side |
| Embedded value objects | `@Embeddable` / `@Embedded` | `Money`, `Address` stored as columns of the owner's table |
| Enums | `@Enumerated(STRING)` | Never `ORDINAL` |
| Time | `Instant`, `LocalDate`, `OffsetDateTime` | Not `java.util.Date` |
| Inheritance | `@Inheritance` | `SINGLE_TABLE` is simplest and fastest; use sparingly |

The relational schema is owned by **migrations** (Flyway/Liquibase), not by `spring.jpa.hibernate.ddl-auto=update` in production: auto-DDL can't rename columns, can silently drop nothing but also fix nothing, and makes the schema depend on whoever deployed last. In production use `validate` or `none`.

### Spring Data JPA repositories

```java
interface OrderRepository extends JpaRepository<Order, Long> {
    Optional<Order> findByReference(String reference);                         // derived query
    List<Order> findByStatusAndCreatedAtAfter(Status status, Instant since);
    @Query("select o from Order o where o.customer.id = :cid and o.status = :st")   // JPQL: queries entities, not tables
    List<Order> forCustomer(@Param("cid") long customerId, @Param("st") Status status);
    @Query(value = "select * from orders where reference ilike :p", nativeQuery = true) List<Order> search(String p);
    boolean existsByReference(String reference);
    Page<Order> findByStatus(Status status, Pageable pageable);
}
```

Spring generates the implementation: `save`, `findById`, `findAll`, `delete`, paging and sorting for free, plus derived queries from method names. Convenient, with cost: it's easy to write queries you don't realise are expensive (next steps).

### The entities are not your API

Don't return entities from controllers (the REST lesson): lazy proxies, bidirectional relations (`order.items[0].order.items...` infinite JSON recursion), and every column become API contract. Map to DTO records.

### Equality and hashing for entities

Entities are tricky in `equals`/`hashCode` (the first module's lesson): the id is `null` until saved, and Hibernate proxies subclass your class. A safe default: base equality on a **business key** if you have one (`reference`), or on the id with a constant hash code (`getClass().hashCode()`) so it doesn't change when the id is assigned, and compare with `Hibernate.getClass`/`instanceof` rather than `getClass()` equality. Don't put entities in `HashSet`s before they have ids unless you've handled this.

### Reading the diagram

One box: `query (10 authors)`. **A single, innocent-looking query starts the whole story: it asks the database for ten authors, which is cheap; the next boxes show what happens when each of those authors is then asked for their books.** Say which annotation marks the side of a relationship that owns the foreign key column.

### What an interviewer will push on

*"What is JPA versus Hibernate versus Spring Data JPA?"* "JPA is the specification and API for object-relational mapping; Hibernate is the main implementation; Spring Data JPA adds repository interfaces with derived queries and paging on top of them."

*"Why use `@Enumerated(EnumType.STRING)`?"* "The default ordinal stores the enum's position, so reordering or inserting a constant silently corrupts existing data; strings are stable and readable."

> **New words**
> - **ORM:** object-relational mapping.
> - **JPA / Hibernate:** the persistence standard / its main implementation.
> - **Entity:** a class mapped to a table.
> - **Owning side:** the relationship side holding the foreign key.
> - **JPQL:** the entity-oriented query language of JPA.
> - **Spring Data repository:** an interface whose implementation is generated.
> - **Migration (Flyway/Liquibase):** versioned schema changes.
> - **`@Embeddable`:** a value object stored in the owner's table.

### Check yourself

**1. Which side of `@OneToMany(mappedBy = "order")` holds the foreign key?**
The other side (`OrderItem.order`, the `@ManyToOne`); `mappedBy` marks the inverse side.

**2. Why shouldn't `ddl-auto=update` run in production?**
Schema changes should be reviewed, versioned migrations; auto-update can't safely rename, drop or reshape and makes environments diverge.

## 2
### Track: changes are detected

The caption: *"At flush time Hibernate writes what changed."* The picture adds `books (1 query each)` and `N+1 (11 queries)`: `query → books → N+1`.

### The persistence context

Within a transaction, Hibernate keeps a **persistence context** (the "session", a first-level cache) that tracks every entity it has loaded or saved:

```java
@Transactional
void rename(long id, String newReference) {
    Order o = orders.findById(id).orElseThrow();      // SELECT ... ; Hibernate keeps a snapshot of its state
    o.setReference(newReference);                      // just a Java field change: no save() call
}                                                      // at commit: Hibernate compares state vs snapshot → issues UPDATE orders SET reference=? ...
```

This is **dirty checking**: you modify managed objects and Hibernate works out the `UPDATE`s on **flush** (before commit, or before a query that might be affected). No explicit `save` is needed for entities loaded in the current transaction.

Entity states:

```
new/transient ──persist/save──▶ managed ──commit/flush──▶ row in DB
      detached (loaded in an earlier transaction, no longer tracked) ──merge──▶ managed
      removed ──flush──▶ DELETE
```

Consequences worth knowing:

| Behaviour | Effect |
|---|---|
| **Identity guarantee** | Within one persistence context, loading the same id twice gives the **same object** (`==`) and one SELECT |
| **Write-behind** | Changes are queued and written at flush, in an order Hibernate chooses |
| **Automatic flush before queries** | A JPQL query forces pending changes out first (so queries see your edits) |
| **Dirty checking costs CPU/memory** | Loading 100,000 entities means 100,000 snapshots: for read-only work use `@Transactional(readOnly = true)`, projections or streaming |
| **Detached entities** | After the transaction (e.g. in the controller), changes to a loaded object aren't tracked and lazy fields can't load: `LazyInitializationException` |
| **Batch jobs** | Periodically `flush()` and `clear()` the context to avoid memory blow-up |

```java
for (int i = 0; i < items.size(); i++) {
    em.persist(items.get(i));
    if (i % 50 == 49) { em.flush(); em.clear(); }          // batch size 50: keep the context small
}
```
(with `spring.jpa.properties.hibernate.jdbc.batch_size=50` and `order_inserts=true`; `IDENTITY` ids disable insert batching: prefer `SEQUENCE`).

### Cascades and orphan removal

```java
@OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
private List<OrderItem> items = new ArrayList<>();
```

`cascade` propagates operations from parent to children (save the order, its items are saved); `orphanRemoval` deletes children removed from the collection. Use for true **aggregates** (an order owns its items). Don't cascade `REMOVE` across independent entities (deleting a customer must not silently delete shared data).

Keep both sides of a bidirectional relationship in sync via helper methods:

```java
public void addItem(OrderItem item) { items.add(item); item.setOrder(this); }
```

### Lazy loading and proxies

By default `@ManyToOne` and `@OneToOne` are **EAGER** and collections are **LAZY**. Best practice: make **everything LAZY** (`fetch = LAZY` on `@ManyToOne`) and fetch what you need per use-case. A lazy association holds a **proxy** whose first access triggers a SQL query:

```java
Order o = orders.findById(7L).get();     // SELECT * FROM orders WHERE id = 7
String name = o.getCustomer().getName(); // the customer is a proxy: now SELECT * FROM customers WHERE id = ?   ← hidden query
```

Outside a transaction (after the session is closed) touching a lazy field throws `LazyInitializationException`. The "fix" of **Open Session in View** (Spring Boot enables it by default: `spring.jpa.open-in-view=true`) keeps the session open through view rendering, so lazy loads happen *in the controller/serialisation layer*, hiding queries, holding a database connection for the whole request including slow serialisation. Many teams turn it **off** and fetch explicitly in the service.

### The N+1 problem

The picture's story. A page lists 10 authors and their book titles:

```java
List<Author> authors = authorRepo.findAll();                          // 1 query: SELECT * FROM authors   → 10 rows
for (Author a : authors) {
    System.out.println(a.getName() + ": " + a.getBooks().size());      // each a.getBooks() is lazy → 1 query per author
}
```

SQL issued:

```
SELECT * FROM authors;                              -- 1
SELECT * FROM books WHERE author_id = 1;            -- 2
SELECT * FROM books WHERE author_id = 2;            -- 3
...
SELECT * FROM books WHERE author_id = 10;           -- 11
```

**1 query for the list + N queries for the children = N+1.** With 10 authors that's 11 queries (~11 round trips). With 1,000 authors it's 1,001 queries: at ~1 ms of network round trip each, a full second just in latency, plus load on the database; with a 20-ms cross-region link it's 20 seconds. In development with 5 rows of test data, it's invisible; in production with real volumes it takes the service down.

### Seeing the queries (essential habit)

```yaml
spring.jpa.show-sql: false                       # prefer the logger for formatted output:
logging.level.org.hibernate.SQL: DEBUG
logging.level.org.hibernate.orm.jdbc.bind: TRACE     # bind parameter values
spring.jpa.properties.hibernate.generate_statistics: true     # counts per session
```

Tools: **datasource-proxy / p6spy** (log and count queries), Hibernate statistics, `hypersistence-utils`' `assertSelectCount`, APM database spans. **Write a test asserting the query count** for hot endpoints:

```java
@Test void listingAuthorsUsesAtMostTwoQueries() {
    SQLStatementCountValidator.reset();
    service.authorsWithBooks();
    SQLStatementCountValidator.assertSelectCount(1);          // fails the build if someone reintroduces N+1
}
```

### Reading the diagram

Three boxes: `query (10 authors)`, `books (1 query each)` and `N+1 (11 queries)`. **The first query is the 1; each author then sends the books box its own query: ten more; the third box is the sum, and it grows with the number of authors.** Say how many queries a page of 500 authors produces.

### What an interviewer will push on

*"What is the persistence context and dirty checking?"* "Within a transaction Hibernate tracks the entities it has loaded, keeping a snapshot of each; at flush it compares the current state to the snapshot and issues UPDATEs for changes, so you don't call `save` for managed objects. It also guarantees one instance per id and caches within the session."

*"What is the N+1 problem?"* "One query loads N parents and then lazy access to each parent's association triggers N more queries. It's invisible with small test data and ruinous at scale. I spot it by logging SQL and counting queries, and fix it by fetching what I need in a single query."

> **New words**
> - **Persistence context / session:** Hibernate's per-transaction tracking cache.
> - **Dirty checking:** detecting changed fields by comparing to a snapshot.
> - **Flush:** writing pending changes to the database.
> - **Detached entity:** one no longer tracked by a session.
> - **Lazy proxy:** a placeholder that loads data on first access.
> - **`LazyInitializationException`:** lazy access outside a session.
> - **Open Session in View:** keeping the session open through the web layer.
> - **N+1 queries:** one parent query plus one per child.

### Check yourself

**1. Do you need to call `save()` after changing a field on an entity loaded in the current transaction?**
No: dirty checking writes the change at flush/commit.

**2. How many queries does the N+1 pattern issue for 200 parents?**
201 (one for the parents plus one per parent).

## 3
### Load: lazy costs queries

The caption: *"Convenient access can hide dozens of round trips."* The picture's last box: `join fetch (1 query)`.

### Fix 1: fetch what you need in the query

```java
@Query("select a from Author a join fetch a.books")                       // one SQL join
List<Author> findAllWithBooks();
```

SQL: `SELECT a.*, b.* FROM authors a JOIN books b ON b.author_id = a.id` → **1 query**, all data. Caveats:

- A join fetch of a **collection** multiplies rows (10 authors × 20 books = 200 rows; the author columns repeat): fine for small children, costly for wide ones
- **Pagination breaks:** `join fetch` of a collection with `Pageable` makes Hibernate fetch everything and page *in memory* (warning `HHH000104: firstResult/maxResults specified with collection fetch; applying in memory`). Page the parents first, then fetch children for those ids
- **Fetching two collections at once** (`join fetch a.books join fetch a.awards`) causes a Cartesian product (`MultipleBagFetchException` for `List`s): fetch one collection per query

### Fix 2: entity graphs

```java
@EntityGraph(attributePaths = {"books"})
List<Author> findByCountry(String country);                                // same effect declaratively, per repository method
```

### Fix 3: batch fetching

```yaml
spring.jpa.properties.hibernate.default_batch_fetch_size: 50
```

Instead of one query per author, Hibernate loads the lazy collections of **up to 50 authors at once**: `SELECT * FROM books WHERE author_id IN (?, ?, ..., ?)`. 10 authors → 2 queries; 1,000 → 21. A cheap, global safety net that preserves lazy semantics and pagination. Often the best default setting, in addition to targeted fetches.

### Fix 4: project only what you need (DTO projections)

If the screen needs `author name` and `book count`, loading whole entities (with snapshots, proxies) is wasteful:

```java
record AuthorSummary(String name, long bookCount) {}

@Query("select new com.shop.AuthorSummary(a.name, count(b)) from Author a left join a.books b group by a.id, a.name")
List<AuthorSummary> summaries();                                           // 1 query, no entities, no dirty checking
```

Also interface projections, `Tuple`s, or a plain `JdbcClient` for reporting queries. Rule of thumb: **entities for write models** (load, change, save, with invariants and cascades); **DTO/SQL projections for read models** (lists, reports, search). A read of 100 columns × 10,000 rows into entities costs memory, snapshots and GC; a projection of 3 columns doesn't.

### Fix 5: change the shape

- Replace a `@OneToMany` navigation with a **query** by foreign key when you rarely need the whole collection (`bookRepo.findByAuthorIdIn(ids)`, then group in memory)
- **Denormalise** counters (`author.bookCount`) when read hot and updated rarely
- Use **second-level or application caches** (Caffeine) for read-mostly reference data, carefully (staleness)
- Move heavy, complex reads to **SQL/views** with a read model

### Other ORM performance traps

| Trap | Symptom | Remedy |
|---|---|---|
| **Eager `@ManyToOne` default** | Each entity load drags in joins/queries you don't need | `fetch = LAZY` everywhere, fetch explicitly |
| **`findAll()` on big tables** | OOM / slow | Pagination, streaming, projections |
| **`IDENTITY` ids** | No insert batching | `SEQUENCE` with `allocationSize` |
| **Collections as `List` without `@OrderColumn` and "bag" semantics** | Deleting/adding re-writes all rows | Use `Set` or manage with queries |
| **`@OneToMany` without `mappedBy`** (unidirectional) | Extra join table/updates | Map the owning `@ManyToOne` side |
| **`merge()` on detached graphs** | Extra SELECTs, accidental overwrites | Load, modify, let dirty-check |
| **`save()` in loops without batching** | N round trips | Batch size, flush and clear, or JDBC batch / `saveAll` |
| **Exceptions inside the transaction ignored** | Session in inconsistent state | Let it propagate and roll back |
| **Large `IN (…)` lists** | Plan and parameter limits | Chunk ids (e.g. 500 at a time) |
| **Time zones** | Off-by-hours times | UTC in DB, `Instant`, `hibernate.jdbc.time_zone=UTC` |
| **N+1 hidden in JSON serialisation or `toString()`** | Queries during rendering | DTOs; off Open Session in View |
| **Cartesian products** | Row explosion | One collection per query |

### When not to use an ORM

JPA excels at **transactional CRUD on aggregates**. It is a poor fit for: heavy reporting and analytics (use SQL, views, a warehouse), bulk updates (a single `UPDATE ... WHERE` beats loading entities: `@Modifying @Query`), complex joins and window functions (jOOQ, native SQL, `JdbcClient`), and very high-throughput simple inserts (JDBC batches, `COPY`). Mixing is normal: JPA for aggregates, jOOQ or JDBC for reads and bulk. Know the SQL your code generates: an ORM doesn't remove the need to understand the database, indexes and query plans (`EXPLAIN ANALYZE`).

### Indexes and the plan

N+1 fixed, the remaining query must still be fast: index foreign keys (`CREATE INDEX ON books(author_id)`: Postgres doesn't index FKs automatically), index filtered/sorted columns, check plans on production-sized data, avoid `LIKE '%x'` scans. Hibernate can't invent an index.

### A review checklist for JPA code

1. SQL logged and **counted** in tests for hot paths
2. Associations **LAZY**, with explicit fetches (join fetch / entity graph / batch size / projection)
3. **Open Session in View** off, or understood
4. Pagination on collection queries; page parents first
5. Reads via **projections**, writes via **entities**
6. Transactions short; no remote calls inside
7. `SEQUENCE` ids + batching for bulk inserts
8. Schema owned by migrations; indexes reviewed
9. Entities not exposed through the API
10. Version column or atomic updates for concurrency

### The whole answer, in one minute

> "JPA maps classes to tables, Hibernate implements it and Spring Data JPA generates repositories. Inside a transaction Hibernate's persistence context tracks loaded entities and, at flush, writes whatever changed by dirty checking, so you don't call save on managed objects. Associations should be lazy, which makes them proxies that run a query on first access, and that convenience creates the N+1 problem: one query for the parents and one per parent for the children, invisible with test data and disastrous in production. I log and count SQL in tests, and fix it by fetching what the use-case needs in one query with join fetch or entity graphs, adding a default batch fetch size as a safety net, and using DTO projections for read-heavy screens while keeping entities for writes. I keep Open Session in View off, transactions short, schema in migrations, and use SQL directly for reporting and bulk work."

### Reading the diagram

Four boxes: `query (10 authors)`, `books (1 query each)`, `N+1 (11 queries)` and `join fetch (1 query)`. **The last box replaces the middle two: instead of eleven separate trips, one query carries authors and books together.** Say what batch fetching changes for 10 authors and which fix you'd choose when the page needs only author name and book count.

### What an interviewer will push on

*"How do you fix N+1?"* "Fetch the needed associations in the original query with join fetch or an entity graph, set a default batch fetch size so lazy loads happen in groups, or use a DTO projection when I only need a few columns; and verify with SQL logging and a query-count assertion in tests."

*"When would you avoid JPA?"* "For reporting, bulk updates and complex SQL, where plain SQL, jOOQ or JdbcClient are clearer and faster; JPA fits best for transactional operations on aggregates."

> **New words**
> - **Join fetch:** loading an association in the same SQL query.
> - **Entity graph:** a declarative fetch plan.
> - **Batch fetch size:** loading lazy associations in groups.
> - **Projection:** querying only selected fields into a DTO.
> - **Cartesian product:** rows multiplied by joining several collections.
> - **jOOQ:** a type-safe SQL builder.
> - **Read model / write model:** separate shapes for queries and for changes.
> - **`EXPLAIN ANALYZE`:** shows the real execution plan of a query.

### Check yourself

**1. Why is `join fetch` of a collection combined with paging a problem?**
Hibernate must load everything and apply paging in memory, because paging by rows would cut parents' children apart.

**2. When do you prefer a DTO projection over loading entities?**
For read-only screens needing a few columns, avoiding entity snapshots, proxies and extra memory.
