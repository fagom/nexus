## Going deeper

Modern JVMs name the variable that was null in the exception message. `Optional` communicates absence in a return type and offers `map`, `filter` and `orElseThrow`. `orElse(expensive())` evaluates its argument even when a value is present; `orElseGet` does not. Calling `get()` without checking only moves the exception. Annotations such as JSpecify's `@Nullable` let tools check nulls before run time, and recent Spring releases use them.

## Harder questions, answered

**Why not `Optional` fields?** It adds an object, is not serialisable and still allows the field itself to be null.

**Where should nulls be rejected?** At the boundaries: constructors, request parsing and database mapping. Inside, assume values are present and you need far fewer checks.
