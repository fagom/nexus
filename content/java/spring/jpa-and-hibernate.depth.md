## Going deeper

Entities pass through transient, managed, detached and removed states; only managed ones are tracked. Flush happens before commit and before queries that could be affected, so an error can surface on an unrelated line. Bulk `@Modifying` queries bypass the persistence context and leave stale objects unless it is cleared. `@Version` adds optimistic locking. Join fetching two collections at once multiplies rows, and paginating a collection fetch may be done in memory.

## Harder questions, answered

**How do you insert a hundred thousand rows?** JDBC batching with periodic flush and clear, or plain SQL; identity-generated keys prevent Hibernate from batching inserts.

**Entity or projection for reads?** Projections for screens: fewer columns, no tracking and no lazy surprises.

## A worked example

```java
public interface OrderRepository extends JpaRepository<Order, Long> {
    @Query("select distinct o from Order o join fetch o.lines where o.customerId = :id")
    List<Order> withLines(long id);

    @Query("select new com.shop.OrderRow(o.id, o.status, o.totalCents) " +
           "from Order o where o.customerId = :id")
    List<OrderRow> rows(long id, Pageable page);
}
```

The first loads orders and lines in one statement, for code that will change them. The second returns plain records for a list screen: three columns, paged, and nothing tracked. Avoid combining a collection `join fetch` with paging, since Hibernate would then page in memory.

## Common mistakes

- Leaving the persistence context open during rendering, which hides N+1 queries until production.
- `FetchType.EAGER` on relations, loading half the database for one row.
- `equals` based on a generated ID that is null before saving.
- Loading thousands of entities for a bulk change instead of one update statement.
- Letting Hibernate create or alter the production schema.

## What interviewers probe

Explain the persistence context as a first-level cache and unit of work: one object per row, dirty checking at flush. Then `LazyInitializationException`, which means a lazy relation was touched after the session closed, and why the fix is to fetch what you need, not to hold the session open. The design question is when to use JPA at all. It suits writing aggregates with rules; for reports and hot read paths, plain SQL is clearer and predictable. Saying you would use both is a good answer.

## Check yourself

**How does optimistic locking work here?** An `@Version` field is included in the update's condition. If someone else changed the row, no rows match and an exception is thrown, so you reload and retry or report a conflict.

## Practice

Turn on SQL logging and load fifty orders with their lines, counting the statements. Fix it with `join fetch`, then with a batch size setting, then with a projection, and compare what each sends to the database.

Change a field of a loaded entity inside a transaction without saving and watch the update appear. Then make the same change outside one and watch nothing happen. These two observations explain most surprises with the persistence context.

Finally, write the report query you would need for a sales dashboard in plain SQL and compare it with the mapped version. Knowing when to step outside the mapper is part of using it well, and interviewers usually ask where that line is.

## In one minute

The persistence context tracks loaded entities and writes their changes at commit. Relations should be lazy and fetched deliberately, or one screen runs dozens of queries. Use entities to change data under business rules, and projections or plain SQL for reading lists and reports. Log the statements while developing, so surprises appear early.

## One more question

**When do you flush manually?** Rarely: when later SQL in the same transaction must see the changes, or in a large batch together with clearing the context to keep memory flat.
