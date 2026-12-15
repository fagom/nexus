### What this is about
JPA loads related objects lazily. Loop over authors and touch their books, and you run one query per author: the **N+1 problem**, fast in tests and slow in production.

### What you need to know
- `@Query` takes JPQL, which refers to entities and fields rather than tables.
- `left join a.books b` keeps authors with no books.
- `count(b.id)` with `group by` counts per author.
- `concat(a.name, ':', count(b.id))` builds the line in the query.

### What you'll do
Read the entities and the current `report()`, then do the task.

## Task 1
Change `Library.report()` to return the same `"author:count"` lines, sorted by author name, using **one** query. Authors with no books appear with 0.

**Check expects** at most one SQL statement.
