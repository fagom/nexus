## Going deeper

A sealed interface lists its permitted implementations, giving a closed set of alternatives. With records and pattern switches this expresses results such as `Success | Failure | Pending` without status codes or casts, and nested record patterns take data apart: `case Failure(var code, var msg) when code >= 500`. The compiler checks exhaustiveness, so adding a variant produces errors everywhere it must be handled.

## Harder questions, answered

**Sealed types or polymorphism?** Sealed types when operations grow and variants are stable; virtual methods when variants grow and operations are stable.

**Is a sealed type safe in a public library?** Adding a variant breaks every exhaustive switch in client code, so treat the list as part of the API. Across separately compiled artefacts an unexpected variant raises an error at run time.

## A worked example

```java
sealed interface Payment permits Card, Upi, Cash {}
record Card(String last4, boolean international) implements Payment {}
record Upi(String handle) implements Payment {}
record Cash() implements Payment {}

static int feePercent(Payment p) {
    return switch (p) {
        case Card c when c.international() -> 3;
        case Card c -> 2;
        case Upi u -> 0;
        case Cash c -> 0;
    };
}
```

The guarded case comes first. Removing the plain `Card` case is a compile error, because domestic cards would be unhandled. Each variant carries exactly the data that makes sense for it, so a cash payment cannot have a card number.

## Common mistakes

- Adding `default` and losing the exhaustiveness check.
- Forgetting that a `null` selector still throws unless you write `case null`.
- Putting a broad pattern before a narrow one.
- Sealing a type that other teams are meant to extend.

## What interviewers probe

The design question underneath is which is likely to grow: the set of types or the set of operations. With many operations over a fixed set of types, sealed types and switches keep each operation in one readable place. With many new types and few operations, an ordinary interface with a method on each type is better, because adding a type does not touch existing code. Saying which you expect, and why, is the substance of the answer.

## Check yourself

**Where may the permitted subtypes live?** In the same module as the sealed type, or in the same package if there are no modules. If they are all in the same source file, the `permits` clause can be left out.

**What must a permitted class declare?** Whether it is `final`, `sealed` in turn, or `non-sealed`, which reopens that branch to anyone. Records are final already.

**Why is this useful for results of an operation?** The caller is forced to deal with failure, because there is no way to read the success value without first matching the success case.

## Before you move on

Model a payment result with success, declined and network failure, each carrying its own data, and write one switch that turns it into an HTTP status. Add a fourth case and follow the compiler's complaints. Then say how this differs from throwing exceptions: the outcomes are part of the return type, so a caller cannot forget one.

Use exceptions for what the caller cannot reasonably handle.

## In one minute

Seal a fixed set of cases, switch without a default and let the compiler find what you missed.
