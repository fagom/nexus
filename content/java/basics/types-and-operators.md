## Two kinds of variable

A primitive variable holds its value. A reference variable holds the location of an object, or `null`. `var` infers the type of a local from its initialiser; the type is still fixed at compile time.

| Type | Size | Typical use |
|---|---|---|
| `int` | 32 bits | counts, indexes (about ±2.1 billion) |
| `long` | 64 bits | ids, timestamps, money in minor units |
| `double` | 64-bit float | measurements, ratios, scores |
| `boolean` | | flags |

## Operators and conversions

Integer division truncates: `7 / 2` is `3`. `%` keeps the sign of the left side, so `-7 % 3` is `-1`; use `Math.floorMod` for a bucket index. Widening (`int` to `long`) is automatic. Narrowing needs a cast and can drop bits. `a * b` with two ints is an int even when assigned to a long, so convert first: `(long) a * b`.

## Boxing

Collections hold objects, so `int` is boxed into `Integer`. Boxing allocates, can produce `NullPointerException` on unboxing a null, and makes `==` compare identity. In hot loops prefer primitive arrays and streams such as `IntStream`.

## Decisions and trade-offs

- **Money:** store minor units in a `long` (cents) or use `BigDecimal` with an explicit scale and rounding mode. `long` is fast and simple; `BigDecimal` handles many currencies and intermediate precision.
- **Identifiers:** `long` or UUID. Sequential numbers are compact and index well but reveal volume and need coordination; random UUIDs need neither but index worse.
- **null or a value?** A primitive cannot be missing. If "unknown" is a real state, say so in the type rather than with a magic number like `-1`.

## How it fails

Overflow is the classic production bug: a byte counter in an `int` wraps after 2 GB, `(low + high) / 2` goes negative on large arrays, and a duration in milliseconds overflows after about 25 days. Use `long` for anything that grows, `Math.addExact` where wrong answers are worse than errors, and `Duration` instead of raw numbers.

Floating-point sums depend on the order of addition, so totals computed in parallel can differ in the last digits.

## In production

Validate numeric input at the boundary, including upper limits. Put units in names (`timeoutMillis`, `sizeBytes`) or better, in types. When serialising large ids to JSON for browsers, send them as strings: JavaScript numbers lose precision above 2^53.
