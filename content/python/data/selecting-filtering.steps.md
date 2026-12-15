## 1
Single brackets give one column as a Series with its index; a list inside brackets gives a smaller DataFrame, even with one name. Methods differ between the two, which explains many confusing errors. A missing name raises `KeyError`, often caused by a stray space in a header.

## 2
`loc` selects by label and condition, `iloc` by position. Combine conditions with `&`, `|` and `~`, each in parentheses: `(df.price > 10) & (df.qty > 0)`. Using `and` raises an error about ambiguous truth values, because there is one answer per row.

## 3
`df.loc[df.qty < 0, "qty"] = 0` updates the frame itself. Writing `df[df.qty < 0]["qty"] = 0` changes a temporary copy and leaves the original alone, which pandas warns about. When you want an independent subset to edit, call `.copy()`.
