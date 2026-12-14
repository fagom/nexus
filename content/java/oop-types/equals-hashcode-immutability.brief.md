### What this is about
A `HashMap` finds a key by its `hashCode`, then confirms with `equals`. Get the pair wrong, or change a key after storing it, and the entry seems to vanish.

### What you need to know
- Equal objects **must** have equal hash codes.
- Key fields should be `final`.
- If equality ignores case, store the lower-cased form, using `Locale.ROOT`.
- `Objects.hash(a, b, c)` and `Objects.requireNonNull(x)`.

### What you'll do
Run the first cell and see a set lose an element. Then do the task.

## Task 1
Complete `final class Key(tenant, resource, locale)`.
- Equal when `tenant` matches **exactly** and `resource` and `locale` match ignoring case.
- Works as a `HashMap` key.
- A `null` argument throws `NullPointerException`.
