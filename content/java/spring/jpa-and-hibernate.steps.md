## 1
`@Entity` maps a class to a table, `@Id` marks the key and `@OneToMany` the relations. A Spring Data interface then gives `findById` and derived queries such as `findByStatus` without an implementation. The mapping is not the schema's owner: manage migrations with Flyway or Liquibase.

## 2
A loaded entity is tracked. Calling `order.setStatus(PAID)` inside a transaction issues an `UPDATE` at commit, with no `save` call. This surprises people who change an object only for display. For read-only screens, select into a record so nothing is tracked.

## 3
Loading 50 orders and then calling `order.getLines()` in a loop runs 1 + 50 queries, the N+1 problem. Fetch what you need with `join fetch` or an entity graph. Turn on SQL logging in development and count statements per request.
