## Going deeper

Switch expressions return a value, need no `break` and must be exhaustive. Over an `enum` or a sealed hierarchy the compiler then tells you when a new case is missing, which is better than a `default` that hides it. Pattern matching binds variables: `if (o instanceof String s && !s.isEmpty())`. The enhanced `for` uses an iterator, and modifying the collection inside it usually throws `ConcurrentModificationException`; use `removeIf` or an explicit iterator. Labelled `break` exits nested loops, and a small method with `return` is often clearer.

## Harder questions, answered

**Why avoid `default` on an enum switch?** It turns a compile error for a new constant into silent behaviour at run time.

**What happens when the switched value is `null`?** It throws `NullPointerException` unless the switch has an explicit `case null`, available in recent Java.

## A worked example

A shipping fee with a fixed set of zones reads well as a switch expression with guard clauses before it:

```java
static int fee(Zone zone, int grams) {
    if (grams <= 0) throw new IllegalArgumentException("weight must be positive");
    int base = switch (zone) {
        case LOCAL -> 40;
        case NATIONAL -> 90;
        case ABROAD -> {
            int customs = 200;
            yield 450 + customs;
        }
    };
    return grams > 2000 ? base * 2 : base;
}
```

There is no `default`, so adding a fourth zone stops the build here. The weight rule sits outside the switch because it applies to every zone, and writing it once keeps the two concerns apart.

## Common mistakes

- Old-style `case X:` without `break` falls through into the next branch.
- Switching on a `null` reference throws `NullPointerException` unless there is a `case null`.
- Changing a list inside a for-each loop over it throws `ConcurrentModificationException`. Use `removeIf` or an explicit iterator.
- An off-by-one in the loop bound, `i <= a.length`.
- Deeply nested ternaries, which save lines and cost understanding.

## What interviewers probe

Interviewers watch how you structure conditions more than whether you know the syntax. They look for early returns, loop bounds you can justify, and handling of empty input before the main logic. A common follow-up is to replace a long `if` chain on a type code with an enum or sealed type, and to say what that buys: the compiler then checks that every case is handled.

## Check yourself

**Why does a switch over an enum without `default` help during a refactor?** The compiler lists every switch that does not handle the new constant, so you cannot forget one. With `default` the code still builds and quietly does the generic thing.

**What is wrong with `while (i != n) i += 2;`?** If `n - i` is odd, the condition is never false and the loop runs until the integer wraps. Prefer `<`, which stops even when a step overshoots.

## Before you move on

Rewrite one nested condition with guard clauses and compare the two.
