## 1
`sealed` lists every permitted subtype, so no one else can add one. `Success` and `Failure` are usually records carrying their own data: a value in one case, a reason in the other. Compared with one class that has a status field and several nullable fields, impossible combinations can no longer be constructed at all.

## 2
The pattern replaces an `instanceof` check, a cast and an accessor call. Patterns can nest, `case Success(Order(var id, var total))`, and take a guard, `when total > 1000`. Order matters: put the guarded, more specific case first, or the compiler rejects the later one as unreachable.

## 3
Add `record Pending() implements Result` and each switch over `Result` without a `default` becomes a compile error. The compiler gives you the list of places to change. This is the main benefit over open inheritance when you have a fixed set of cases and many operations that must handle all of them.
