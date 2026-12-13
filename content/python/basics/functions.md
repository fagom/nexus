## Arguments

Positional, keyword, default and variable arguments. Make options keyword-only with `def f(a, *, timeout=5)` so call sites stay readable.

## First-class functions

A function can be passed, stored and returned. `key=` arguments, callbacks and decorators all rest on this.

## Closures

An inner function captures names, not values, so it sees later changes. Use `nonlocal` to rebind an outer name.
