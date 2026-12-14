## 1
A method returning `User` may or may not return null, and the signature does not say. `Optional<User>` forces the caller to decide what to do when there is none. Use it for return values. As a field or parameter it adds an object and a third state, a null Optional, without much benefit.

## 2
`findUser(id).map(User::address).map(Address::city).orElse("unknown")` replaces three null checks. Each step is skipped once the box is empty. `flatMap` is for a function that already returns an Optional. Avoid `get()`; `orElseThrow` states the intent. `orElse` evaluates its argument even when unused, unlike `orElseGet`.

## 3
Check at the edge: an HTTP handler or a public constructor rejects a null name with a clear message, `Objects.requireNonNull(name, "name")`. Inside the boundary, code assumes validity and stays clean. Return an empty list rather than null, so callers can loop without checking.
