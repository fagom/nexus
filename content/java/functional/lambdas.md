## Lambdas

`x -> x * 2` implements whichever single-method interface the context expects. `String::length`, `Math::max` and `ArrayList::new` are method references. Functional interfaces compose: `f.andThen(g)`, `p.negate()`, `a.thenComparing(b)`.

Unlike an anonymous class, a lambda has no `this` of its own and creates no extra class file per use.

## Capture

A lambda may use local variables that are never reassigned. This avoids confusion about lifetime and threads. It does not make the referenced object immutable or thread-safe.

## Decisions and trade-offs

- **Lambda or named method?** More than a few lines deserves a name, which also gives a useful stack trace and a unit to test.
- **Custom interface or `Function`?** A named interface (`PriceRule`) documents intent and can carry default methods.
- **Checked exceptions** do not fit the standard interfaces. Handle them inside, or define an interface that declares them.

## How it fails

- A lambda that mutates a shared list from a parallel context loses updates.
- A long-lived callback keeps everything it captured reachable, a quiet memory leak.
- Deeply chained lambdas produce stack traces that are hard to read.

## In production

Higher-order functions are how cross-cutting policy is written: `retry(() -> client.call(), 3)` or `timed("db.query", supplier)`. Keep such helpers few and well tested, since every call path goes through them, and give them names that show up clearly in profiles.
