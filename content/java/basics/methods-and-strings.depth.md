## Going deeper

Java passes everything by value; for objects the value is the reference. A method can mutate the object the caller sees and cannot make the caller's variable point elsewhere. Overloads are chosen at compile time from the declared types, while overrides are chosen at run time from the actual object, a distinction behind many surprises. Varargs create an array on each call. Return an empty collection, never `null`, and use `Optional` as a return type for "may be absent", not for fields or parameters.

## Harder questions, answered

**Why did the `Object` overload run for a `String`?** The variable's declared type was `Object`, and overloading ignores the run-time type.

**Should a method validate its arguments?** Public ones should, early, with `Objects.requireNonNull` and clear messages, so the failure points at the caller's mistake and not at code several frames deeper.
