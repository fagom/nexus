## Going deeper

Java passes everything by value; for objects the value is the reference. A method can mutate the object the caller sees and cannot make the caller's variable point elsewhere. Overloads are chosen at compile time from the declared types, while overrides are chosen at run time from the actual object, a distinction behind many surprises. Varargs create an array on each call. Return an empty collection, never `null`, and use `Optional` as a return type for "may be absent", not for fields or parameters.

## Harder questions, answered

**Why did the `Object` overload run for a `String`?** The variable's declared type was `Object`, and overloading ignores the run-time type.

**Should a method validate its arguments?** Public ones should, early, with `Objects.requireNonNull` and clear messages, so the failure points at the caller's mistake and not at code several frames deeper.

## A worked example

Building a comma-separated line shows the cost of immutability:

```java
var sb = new StringBuilder();
for (String name : names) {
    if (!sb.isEmpty()) sb.append(", ");
    sb.append(name);
}
return sb.toString();
```

With `+=` on a `String`, each pass copies everything written so far. For 10,000 names of ten characters that is around 500 million characters copied, against about 100,000 with a builder. In this case `String.join(", ", names)` says the same in one line and is the better choice.

## Common mistakes

- `if (role == "admin")` compares references. It may work in a test, where literals are shared, and fail with a value read from the network. Write `"admin".equals(role)`, which is also safe when `role` is null.
- Ignoring the return value of `trim`, `replace` or `toUpperCase`.
- `split(".")` splits on every character, because the argument is a regular expression.
- Upper-casing without a locale: in Turkish, `i` does not become `I`. Use `Locale.ROOT` for identifiers.
- Treating `length()` as a count of visible characters. An emoji takes two `char` values.

## What interviewers probe

The favourites are pass-by-value versus pass-by-reference, the string pool, and why `String` is immutable. Mention thread safety, safe use as a map key with a cached hash code, and security, since a file path cannot change after it has been checked. For method design, be ready to explain overloading versus overriding: overloads are chosen at compile time by declared types, overrides at run time by the actual object.

## Check yourself

**Does `final` on a parameter stop the method changing a list?** No. It stops the parameter being reassigned inside the method. The list it refers to can still be modified, which is why read-only views or copies are used to protect data.

**How many strings does `"a" + b + "c"` create?** Normally one result; the compiler arranges a single concatenation for one expression. The cost problem appears with repeated concatenation across loop iterations.

**What does `equals` return for `"Java"` and `"java"`?** False. Use `equalsIgnoreCase` when case should not matter.

## In one minute

Values are copied, including references. Strings never change.
