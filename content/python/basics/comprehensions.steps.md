## 1
It reads as: a new list holding `price * 1.2` for each price. Three inputs give three outputs in the same order, and the original list is unchanged. It is shorter than creating an empty list and appending, and the variable `price` does not leak outside.

## 2
The condition after the loop filters before the expression is evaluated, so `[10, 12, 8, 15]` gives `[12, 15]`. To choose between two values instead of dropping items, put `a if cond else b` before the `for`. Beyond two clauses, a plain loop is usually clearer.

## 3
`{p.id: p for p in products}` builds a lookup table in one line. Parentheses give a generator, which produces items only as they are consumed: `sum(x * x for x in range(10**7))` needs almost no memory. A generator can be used only once.
