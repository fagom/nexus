---
title: Talking to the database
level: intermediate
minutes: 12
summary: Go people like to write their SQL themselves. With pgx, a pool of the right size and generated code by sqlc, that's safe and pleasant.
outcomes:
  - Query and change data with pgx
  - Run a transaction so that it's always finished properly
  - Set the pool's size and find leaks in it
key_points:
  - Values always go in as parameters, never into the text.
  - defer tx.Rollback right after Begin. After a Commit it does nothing.
  - The pool is created once and shared by all.
  - sqlc turns your SQL into typed Go functions.
references:
  - {kind: docs, title: Accessing relational databases, url: "https://go.dev/doc/database/", source: The Go team, minutes: 3, why: "The entrance to all the official pages about it."}
  - {kind: docs, title: Managing connections, url: "https://go.dev/doc/database/manage-connections", source: The Go team, minutes: 4, why: "What the pool's settings mean."}
  - {kind: code, title: pgx, url: "https://github.com/jackc/pgx", source: Jack Christensen, minutes: 30, why: "The driver for Postgres. The README shows the most important parts."}
  - {kind: docs, title: sqlc, url: "https://docs.sqlc.dev/en/latest/", source: sqlc, why: "Set up in ten minutes, and used for years."}
interview:
  - q: ORM, query builder or plain SQL in Go. What do you choose?
    level: intermediate
    a: Usually sqlc with pgx. I write SQL, and it generates typed functions and checks the queries against the schema at build time. For filters that are put together at run time a query builder helps. An ORM such as GORM is quick at first, but hides which queries run, and I want to see exactly that when it's slow.
  - q: Your service hangs and no longer answers. The pool shows all connections in use. What could it be?
    level: advanced
    a: Either connections aren't returned, for instance because rows weren't closed or a transaction was never finished in an error case. Or a request holds one and needs a second one, and when all do that, everyone waits for everyone. I look at the goroutine profile to see where they're waiting for a connection, and at idle in transaction in Postgres.
---
A library with ten library cards that everybody shares. Take one, borrow a book, put the card back. If somebody keeps theirs in their pocket, there are only nine. After ten people like that nobody can borrow anything, though the shelves are full.

Those are database connections. In Go, the **pool** looks after the cards.

## Connecting

There's a general interface, `database/sql`, and for Postgres there's `pgx`. If you only use Postgres, take pgx directly. It's faster and knows all of Postgres' types.

```go
pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
if err != nil {
	return fmt.Errorf("connect to database: %w", err)
}
defer pool.Close()
if err := pool.Ping(ctx); err != nil { ... }      // New alone doesn't connect yet
```

**Once** in `main`, then hand it on. Never per request.

## Querying

```go
func (s *Store) Tea(ctx context.Context, id string) (Tea, error) {
	rows, _ := s.pool.Query(ctx,
		`SELECT id, name, price FROM teas WHERE id = $1`, id)
	tea, err := pgx.CollectExactlyOneRow(rows, pgx.RowToStructByName[Tea])
	if errors.Is(err, pgx.ErrNoRows) {
		return Tea{}, fmt.Errorf("tea %s: %w", id, ErrNotFound)
	}
	return tea, err
}
```

`$1` is a placeholder. The value travels **separately** from the SQL text, and so it can never become part of the command. `fmt.Sprintf("... WHERE id = '%s'", id)` is the open door for SQL injection.

`CollectRows` and `CollectExactlyOneRow` also close `rows`. If you work through it by hand, you need `defer rows.Close()`, and after the loop `rows.Err()`. Without it, an interrupted connection looks like "that was all of it".

## Transactions

```go
func (s *Store) PlaceOrder(ctx context.Context, o Order) error {
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return err
	}
	defer tx.Rollback(ctx)          // after Commit it does nothing

	tag, err := tx.Exec(ctx,
		`UPDATE teas SET stock = stock - $1 WHERE id = $2 AND stock >= $1`, o.Qty, o.TeaID)
	if err != nil {
		return fmt.Errorf("take from stock: %w", err)
	}
	if tag.RowsAffected() == 0 {
		return ErrSoldOut
	}
	if _, err := tx.Exec(ctx, `INSERT INTO orders ...`); err != nil {
		return fmt.Errorf("save order: %w", err)
	}
	return tx.Commit(ctx)
}
```

:::slides
title: Why defer Rollback always fits
nodes:
  b: service 0,1.6 Begin
  u: worker 4.6,1.6 UPDATE, INSERT
  c: db 9.6,0 Commit
  r: doc 9.6,3.2 Rollback
frames:
  - title: All goes well
    text: "Commit finishes the transaction. Then the defer runs Rollback, sees that it's over, and does nothing."
    links: ["b ~> u", "u ~> c"]
    hot: [c]
  - title: Sold out
    text: "return ErrSoldOut. The defer rolls back, and returns the connection to the pool."
    links: ["b -> u", "u ~> r: return"]
    hot: [r]
  - title: A panic, or a new return in two years
    text: "The defer runs in that case too. That's why it stands directly under Begin, and not in each error case separately."
    links: ["u ..> r: panic"]
    hot: [r]
:::

Within the transaction, use **`tx`** everywhere. If you accidentally write `s.pool.Exec`, that runs beside it, on a second connection, and isn't rolled back with it.

If several functions are to share one transaction, let them accept something small: `type DBTX interface { Exec(...); Query(...) }`. The pool fits, and so does `tx`.

## sqlc: SQL in, Go out

```sql
-- name: ListCheapTeas :many
SELECT id, name, price FROM teas WHERE price < $1 ORDER BY price;
```

`sqlc generate` makes of it:

```go
func (q *Queries) ListCheapTeas(ctx context.Context, price int32) ([]ListCheapTeasRow, error)
```

It knows your schema. A typo in a column name is noticed **when generating**, and not at night. And in the review, everyone sees the genuine SQL.

:::compare
tabs:
  - label: sqlc with pgx
    text: |
      You write SQL and get safe types.

      Difficult with filters that are only put together at run time.
  - label: pgx by hand
    text: |
      No tool, full control. More typing, and mistakes only show at run time.
  - label: Query builder
    text: |
      `squirrel` or `bob`, for search forms with ten optional filters.
  - label: ORM
    text: |
      GORM or ent. Quick to begin with. You have to learn what it does secretly, above all the N+1 problem.
:::

## The size of the pool

`pgxpool` by default takes 4 connections, or as many as there are cores if that's more. You can set it with `pool_max_conns` in the address.

Calculate from the other end: Postgres allows 100, say, and leave 20 for administration. With 8 copies of your service, that's 10 each. More connections don't make the database any faster, just fuller.

:::note
kind: warning
title: Holding one and waiting for the second
text: |
  A request opens a transaction (connection 1), and in it calls a function that takes a second one from the pool. With 10 connections and 10 such requests at the same time, each holds one and waits for another. **Nobody** gets any further. It only happens under load, and so not in your tests. Never take a second one while you're holding one.
:::

`pool.Stat()` belongs in the metrics: how many are in use, and above all, how long people wait for one (`AcquireDuration`). And set a limit in the database itself as a safety net: `statement_timeout` and `idle_in_transaction_session_timeout`.

:::quiz
questions:
  - q: "What does tx.Rollback do after a successful Commit?"
    options: ["It undoes everything", "It causes a panic", "Nothing, the transaction's finished", "It opens a new one"]
    answer: 3
    why: It returns ErrTxClosed, which you can ignore in the defer.
  - q: "Within a transaction someone writes s.pool.Exec instead of tx.Exec. What happens?"
    options: ["The compiler complains", "It runs outside the transaction and stays, even if that's rolled back", "It works just the same", "It's faster"]
    answer: 2
    why: The pool hands out another connection. It may also be missing when it gets tight.
  - q: "How large should the pool be?"
    options: ["Such that all copies together stay below the database's limit", "As large as possible", "One per goroutine", "Always 100"]
    answer: 1
    why: Requests wait better in your pool than as a crowd in the database.
:::

:::video
youtube_id: hquJPAztawI
title: "PostgreSQL with Go Tutorial for Beginners: pgx, Connection Pools, and sqlc"
channel: Elite Dev News
minutes: 16
why: "Pool, pgx and sqlc one after another, to write along with."
:::

:::think
prompt: |
  `UPDATE teas SET stock = stock - 1 WHERE id = $1 AND stock > 0`, followed by a check on `RowsAffected`. A colleague would rather first read with SELECT, check in Go and then write, "because it's easier to read". What do you say?
answer: |
  Between their SELECT and UPDATE another request can sell the last tin. Both see `stock = 1`, both write 0, and two customers have ordered. A Go mutex doesn't help, because the service runs in eight copies. In the one-line version, the **database** checks and changes in one step, on the locked row, and the second gets 0 rows back. If the check in Go is really needed because it's complicated, then `SELECT ... FOR UPDATE` in the same transaction: that locks the row until the commit. For readability, a function `TakeFromStock` with a sentence of comment does more than an additional query.
:::
