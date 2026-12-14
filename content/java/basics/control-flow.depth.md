## Going deeper

Switch expressions return a value, need no `break` and must be exhaustive. Over an `enum` or a sealed hierarchy the compiler then tells you when a new case is missing, which is better than a `default` that hides it. Pattern matching binds variables: `if (o instanceof String s && !s.isEmpty())`. The enhanced `for` uses an iterator, and modifying the collection inside it usually throws `ConcurrentModificationException`; use `removeIf` or an explicit iterator. Labelled `break` exits nested loops, and a small method with `return` is often clearer.

## Harder questions, answered

**Why avoid `default` on an enum switch?** It turns a compile error for a new constant into silent behaviour at run time.

**What happens when the switched value is `null`?** It throws `NullPointerException` unless the switch has an explicit `case null`, available in recent Java.
