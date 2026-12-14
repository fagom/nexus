## Null and Optional

`null` says nothing about intent. `Optional<T>` as a return type makes absence explicit. Use `map`, `flatMap`, `filter`, `orElseGet` (computed only when empty) and `orElseThrow`.

`orElse(expensive())` evaluates its argument even when a value is present; `orElseGet(() -> expensive())` does not.

## Designing methods

Prefer specific types to strings and booleans: `send(Priority.HIGH)` reads better than `send(true)`. Return the same shape on every path. Name what can go wrong and decide whether it is a result or an exception. Make the common case the short one.

## Decisions and trade-offs

- **Fail fast or be lenient?** Reject bad input loudly at your boundary. Lenient parsing spreads bad data into storage.
- **Stability:** every public method is a promise. Expose less.
- **Builders** help with many optional settings, at the cost of errors found at run time rather than compile time.

## How it fails

- A method that returns `null` for both "not found" and "lookup failed" makes outages look like empty results.
- `Optional` fields break serialisation and add allocation.
- Boolean parameters get swapped without any compiler complaint.

## In production

The difference between "absent" and "unknown because the dependency failed" matters: treating a timeout as "user has no permissions" or "no fraud signal" turns an outage into a wrong decision. Return distinct results, and choose per call whether to fail open or closed.
