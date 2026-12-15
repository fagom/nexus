## 1
The list is created in memory and `x` is a label pointing at it. Names have no type of their own: `x` can be bound to a list now and an integer later. Type hints document what you intend, but Python does not enforce them at run time, so `x: int = "a"` still runs.

## 2
After `y = x`, `y.append(3)` makes `x` print `[1, 2, 3]`, because there is one list with two names. Use `x.copy()` or `list(x)` for a separate list, noting that nested lists are still shared. `x is y` checks identity, `x == y` checks equal contents.

## 3
`name.upper()` returns a new string and leaves `name` alone, so assign the result. This is why a mutable default, `def f(items=[])`, surprises people: the one list is created when the function is defined and keeps its contents across calls. Use `None` and create it inside.
