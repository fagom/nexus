## The persistence context

Within a transaction, loaded entities are cached and watched. Changing a field is enough; Hibernate issues the `UPDATE` at flush. Repositories (`JpaRepository`) generate queries from method names or `@Query`.

## Associations

`@ManyToOne` and `@OneToMany` model relations. Make them lazy and fetch explicitly: `join fetch`, `@EntityGraph`, or query a projection record with only the columns the screen needs.

## Decisions and trade-offs

- **JPA or SQL?** JPA saves code for create, read, update, delete and rich domain models. Reporting and bulk work are clearer and faster in SQL. Mixing both is normal.
- **Cascades** are convenient and can delete far more than intended.

## How it fails

- N+1 queries that are fine with 10 rows and time out with 10,000.
- Loading a whole collection to count it.
- Using entities as API responses, triggering lazy loads during serialisation.
- Generated ids in `equals` and `hashCode`.

## In production

Log SQL in development and count queries in tests for important paths. Review query plans for new queries. Keep `open-in-view` off so lazy loading cannot leak into the web layer.
