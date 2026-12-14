## Going deeper

`int` arithmetic wraps silently on overflow; `Math.addExact` and `multiplyExact` throw instead. Integer division truncates towards zero, and `%` takes the sign of the dividend, so use `Math.floorMod` for bucketing. `double` cannot represent most decimals, so money belongs in `long` minor units or `BigDecimal`, constructed from strings, compared with `compareTo` because `equals` also compares scale. `var` infers a static type at compile time; it does not make Java dynamic. Autoboxing creates wrapper objects: `Integer` values from -128 to 127 are cached, so `==` appears to work on small numbers and fails on large ones. Unboxing a `null` throws `NullPointerException` on a line with no visible method call.

## Harder questions, answered

**Why can a `long` counter still be wrong?** Overflow is not the only issue: unsynchronised updates from several threads lose increments.

**When does the compiler widen silently and lose data?** `long` to `double` compiles without a cast and cannot hold every `long` exactly, which corrupts large identifiers.

## A worked example

```java
Integer a = 127, b = 127, c = 128, d = 128;
a == b      // true
c == d      // false
c.equals(d) // true
```

Boxed values from -128 to 127 are cached and shared, so identity happens to match; larger ones are separate objects. The same code appears to work with small test data and fails in production. Always compare boxed values with `equals`.

A second trap: `long ms = 30 * 24 * 60 * 60 * 1000;` multiplies `int` values, overflows, and only then widens to `long`, giving a negative number. Write `30L * 24 * ...` so the arithmetic is done in `long`.

## Common mistakes

- Unboxing a `null` `Integer`, for example the result of `map.get` for a missing key, throws `NullPointerException`. Use `getOrDefault`.
- Using `double` or `float` for money.
- Assuming `%` is never negative: `-7 % 3` is `-1`. Use `Math.floorMod` for bucket indexes.
- Casting a large `long` to `int`, which silently drops the high bits. `Math.toIntExact` throws instead.
- Confusing `&&`, which skips the right side, with `&`, which evaluates both.

## What interviewers probe

Expect primitive versus reference, stack versus heap, what `final` means for a reference (the variable cannot be reassigned, the object can still change), and overflow in a binary search. Mentioning overflow before being asked, when you compute a midpoint or a running sum, is a cheap way to show care.
