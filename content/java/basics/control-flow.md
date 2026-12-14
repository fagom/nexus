## Branches and loops

`if`, `for`, `while` and `do` behave as in most C-family languages. The for-each loop walks arrays and any `Iterable`. `break` and `continue` work inside loops; labelled breaks exist but usually mean the loop belongs in its own method.

## Switch today

The arrow form has no fall-through and can produce a value:

```java
int days = switch (month) {
    case FEB -> 28;
    case APR, JUN, SEP, NOV -> 30;
    default -> 31;
};
```

Since Java 21 a case can match a type and bind it, with a guard: `case Circle c when c.radius() > 10 -> ...`. `yield` returns a value from a block case.

## Decisions and trade-offs

- **switch or polymorphism?** A switch keeps one operation over all types in one place; a method on each type keeps one type's behaviour together. Choose by which changes more often: operations or types.
- **default or exhaustive?** `default` hides new cases. For your own enums, omit it. For values from another system, keep it and log the unknown value.
- **Tables over chains:** a map from key to handler is easier to extend than a long `if`/`else if`.

## How it fails

- Deep nesting hides the one path that forgets to set a result.
- A retry loop with no limit or delay turns one failure into a flood.
- Off-by-one errors at boundaries: write tests for empty, one and many.
- A `default` that silently does nothing turns a new message type into lost data.

## In production

Every loop that depends on outside input needs a bound: maximum attempts, maximum pages, maximum batch size. Long loops in request threads should check for interruption or a deadline. When an unknown value arrives from another service, count it in a metric; a rising count is an early warning that the two sides have drifted apart.
