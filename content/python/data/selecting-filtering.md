## Masks

A mask is a boolean Series. Use `~` to negate and `.isin`, `.between`, `.str.contains` for common tests.

## query

`df.query("price > 10 and qty < 5")` reads well for longer conditions.
