### What this is about
A transfer is two updates. If the second fails after the first, money disappears. A **transaction** makes both happen or neither.

### What you need to know
- `@Transactional` commits on return and rolls back on a runtime exception.
- `update()` returns the number of rows changed.
- Put the check **in** the statement, `where id = ? and cents >= ?`, so concurrent calls cannot overdraw.
- Reading the balance first and then updating is a race.

### What you'll do
Run the first cell to see `JdbcClient` against an in-memory database. Then do the task.

## Task 1
Fix `move(from, to, cents)` in `Transfers`.
- Both updates succeed or neither does.
- Too little money, or an account that does not exist, throws `IllegalStateException`.
- It stays correct under concurrent calls.
