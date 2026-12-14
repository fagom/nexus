## 1
Empty containers, `0`, `""` and `None` count as false, so `if items:` means “if there is anything”. When zero is a valid value, test `if count is not None:`. The expression form fits a simple choice; nesting it quickly becomes hard to read.

## 2
Use `for i, name in enumerate(names)` when you need the position and `for a, b in zip(xs, ys)` to walk two together. `zip` stops at the shorter one unless you pass `strict=True`. Do not add or remove items from a list while looping over it.

## 3
The case matches a dictionary whose `type` is `"click"` and that has an `x`; extra keys are ignored. Add guards with `if`, and finish with `case _:` for anything else. A bare name in a case captures rather than compares, a common surprise.
