### What this is about
Java's number types have fixed sizes and surprising rules: integers wrap around, division drops the remainder and decimals are inexact. That matters when the numbers are money.

### What you need to know
- `int` is 32-bit and `long` 64-bit; overflow wraps silently.
- `7 / 2` is 3; `%` gives the remainder.
- Never use `double` for money: count cents in a `long`.
- `==` on `Integer` objects compares identity; use `equals`.

### What you'll do
Run the first cell and explain each line. Then do the task.

## Task 1
Write `static long[] split(long cents, int people)` in class `Money`.
- The shares add up exactly to `cents`.
- They differ by at most one cent, larger ones first.
- Zero or fewer people, or a negative amount, throws `IllegalArgumentException`.

**Example:** 100 among 3 is `[34, 33, 33]`.
