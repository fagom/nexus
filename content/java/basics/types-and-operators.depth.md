## Going deeper

`int` arithmetic wraps silently on overflow; `Math.addExact` and `multiplyExact` throw instead. Integer division truncates towards zero, and `%` takes the sign of the dividend, so use `Math.floorMod` for bucketing. `double` cannot represent most decimals, so money belongs in `long` minor units or `BigDecimal`, constructed from strings, compared with `compareTo` because `equals` also compares scale. `var` infers a static type at compile time; it does not make Java dynamic. Autoboxing creates wrapper objects: `Integer` values from -128 to 127 are cached, so `==` appears to work on small numbers and fails on large ones. Unboxing a `null` throws `NullPointerException` on a line with no visible method call.

## Harder questions, answered

**Why can a `long` counter still be wrong?** Overflow is not the only issue: unsynchronised updates from several threads lose increments.

**When does the compiler widen silently and lose data?** `long` to `double` compiles without a cast and cannot hold every `long` exactly, which corrupts large identifiers.
