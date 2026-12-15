## Going deeper

Modern JVMs name the variable that was null in the exception message. `Optional` communicates absence in a return type and offers `map`, `filter` and `orElseThrow`. `orElse(expensive())` evaluates its argument even when a value is present; `orElseGet` does not. Calling `get()` without checking only moves the exception. Annotations such as JSpecify's `@Nullable` let tools check nulls before run time, and recent Spring releases use them.

## Harder questions, answered

**Why not `Optional` fields?** It adds an object, is not serialisable and still allows the field itself to be null.

**Where should nulls be rejected?** At the boundaries: constructors, request parsing and database mapping. Inside, assume values are present and you need far fewer checks.

## A worked example

```java
Optional<User> find(String email) { ... }

String greeting = repo.find(email)
        .filter(User::isActive)
        .map(u -> "Welcome back, " + u.name())
        .orElse("Welcome");

User required = repo.find(email)
        .orElseThrow(() -> new UnknownUser(email));
```

The first use treats absence as normal, the second as an error, and the difference is visible at the call. Neither calls `get()`, and neither checks for null.

## Common mistakes

- `if (opt.isPresent()) opt.get()`, which is the null check again with more words.
- `orElse(createUser())`, which creates a user every time.
- Returning `null` from a method declared to return `Optional`.
- `Optional<List<T>>`, where an empty list already says it.
- Serialising classes with Optional fields, which the type was not designed for.
- Calling `Optional.of(x)` when x may be null. Use `ofNullable`.

## What interviewers probe

This leads into API design. A good interface makes correct use easy and wrong use hard: types that cannot hold invalid values, parameters that cannot be swapped by mistake (an `OrderId` rather than a second `String`), and a clear decision for absence, failure and emptiness. Explain how you would evolve an API without breaking callers, by adding new methods before deprecating old ones. Be ready to say why you validate at boundaries and trust inside them.

## Check yourself

**Three parameters of type `String` in a row: what is the risk?** Arguments passed in the wrong order still compile. Small record types for each concept turn that into a compile error.

## Practice

Take a method that returns `null` in two different situations, not found and not permitted, and redesign it so callers can tell them apart: an `Optional` for absence and an exception, or a sealed result type, for refusal.

Then look at a method with a boolean parameter, such as `send(message, true)`. The call site says nothing. Replace it with an enum or two methods. Do the same for a long list of same-typed arguments by introducing a record.

When discussing design, mention what is hard to change later: return types, exception types and the meaning of empty. Adding a method is easy; taking one away means a deprecation period and finding every caller. Keep the public surface as small as the callers actually need, and write one example call for each public method before implementing it.

## In one minute

Use `Optional` as a return type where absence is normal, transform inside it rather than unwrapping, throw where absence is an error and keep nulls out of collections. Design types so that invalid values and swapped arguments cannot compile, and validate at the boundary once. These habits remove whole classes of defects before any test runs.

## One more question

**Should a getter return `Optional`?** Yes, when the value may genuinely be absent and callers need to know it.
