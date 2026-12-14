## 1
That one line gives you a constructor, accessors `cents()` and `currency()`, and `equals`, `hashCode` and `toString` based on both fields. The fields are final, so it is safe to share between threads and to use as a key. It is shallow: a record holding a list can still have the list changed.

## 2
Write `record Email(String value) { Email { if (!value.contains("@")) throw new IllegalArgumentException(); } }`. The compact form has no parameter list and runs before the fields are assigned, so you can also normalise, `value = value.toLowerCase()`. Every `Email` in the program is then known to be valid, and nothing downstream re-checks.

## 3
`enum Plan { FREE(100), PRO(10_000); final int limit; ... }` keeps data next to the name, so no scattered `switch` is needed to find the limit. There is exactly one instance per constant, compared safely with `==`. Store `name()` in databases, never `ordinal()`, which changes when constants are reordered.
