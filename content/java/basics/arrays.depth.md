## Going deeper

Arrays have fixed length and are covariant: a `String[]` can be assigned to `Object[]`, and storing an `Integer` then fails at run time. `Arrays.equals` and `Arrays.hashCode` compare contents, while the array's own methods compare identity. Strings are immutable, so concatenating in a loop copies repeatedly; use `StringBuilder`. A `char` is a UTF-16 code unit, so an emoji takes two and `length()` is not the number of visible characters. Use `codePoints()` for that, and `toLowerCase(Locale.ROOT)` for machine identifiers, because some locales change the letter `i`.

## Harder questions, answered

**Why compare strings with `equals`?** `==` compares references; literals are interned and happen to match, while strings built at run time do not.

**Is it safe to keep secrets in a `String`?** It cannot be erased and may appear in heap dumps. A `char[]` or `byte[]` can be cleared, which narrows the window without closing it.
