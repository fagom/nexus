## 1
`def fetch(url: str, *, timeout: float = 5.0) -> bytes:` tells the caller almost everything. The `*` forces `timeout` to be named, so no one passes a bare 30 by mistake. Defaults are evaluated once, at definition, so never use a mutable one.

## 2
`sorted(users, key=lambda u: (u.team, -u.score))` passes behaviour in. A dictionary `{"add": add, "sub": sub}` replaces a chain of `if` statements. Because functions are ordinary objects, you can store, pass and return them, which is what decorators are built on.

## 3
`def make_counter(): n = 0; def inc(): nonlocal n; n += 1; return n` gives a function with private state. A trap: lambdas created in a loop all see the loop variable's final value. Capture it with a default argument, `lambda x, i=i: x + i`.
