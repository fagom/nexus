## Names, not boxes

Python variables are labels on objects. Assignment attaches a label; it never copies. That single rule explains most surprises with lists passed to functions.

## Types

The type belongs to the object, not the name. `int` has unlimited size, `float` is a 64-bit binary number (so `0.1 + 0.2` is not exactly `0.3`), `str` is immutable Unicode text, and `None` means "no value".

## Truthiness

Empty containers, zero and `None` are false in a condition. Say `if x is None` when you mean "missing", because `0` and `""` may be valid values.
