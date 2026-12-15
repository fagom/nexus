## 1
`x -> x * 2` has no name and no type of its own; the target type gives it both. It can be stored, passed or returned. It may read local variables only if they are effectively final. Unlike an anonymous class, `this` inside a lambda still refers to the enclosing object.

## 2
`Function` turns a T into an R, `Predicate` answers yes or no, `Supplier` produces and `Consumer` accepts. Using them means your method composes with streams, `andThen` and `negate`. There are primitive versions such as `IntPredicate` that avoid boxing. Define your own only when a name adds real meaning or checked exceptions are needed.

## 3
`log.debug(() -> expensiveDump(state))` builds the message only if debug is enabled. The same idea gives `orElseGet`, lazy initialisation and retry helpers that call the supplier again. Passing the value instead of the supplier would do the work every time, even when nobody uses the result.
