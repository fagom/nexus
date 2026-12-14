### What this is about
Code that reads the real time can only be tested by waiting. Pass in a `Clock` and a test can jump ten minutes instantly. You build expiring tokens that way.

### What you need to know
- `clock.instant()` is "now"; never call `Instant.now()` directly.
- `instant.plus(duration)` and `isBefore`.
- `UUID.randomUUID()` gives a unique token.
- `Optional.empty()` says "no user" without `null`.

### What you'll do
Run the first cell to see a fixed clock. Then do the task.

## Task 1
Write `Tokens(Clock clock, Duration ttl)` with:
- `String issue(String user)`: a new, unique token
- `Optional<String> userFor(String token)`: the user while the token is valid. At exactly `ttl` after issue it has expired. Remove expired tokens.
- `int size()`: tokens currently stored
