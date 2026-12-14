### What this is about
A **sealed** interface lists every type allowed to implement it, so the compiler can check you handled them all. Payment states fit this well, and payment messages often arrive twice.

### What you need to know
- `switch (state) { case Pending p -> ... }` matches on type.
- With a sealed type and all cases listed, no `default` is needed.
- **Record patterns** such as `case Circle(var r)` take a record apart.
- **Idempotent**: handling an event again changes nothing.

### What you'll do
Run the first cell for a sealed hierarchy. Then do the task.

## Task 1
Write `static Payment apply(Payment state, String event)` in `Payments`. Events are `"ok:<receipt>"` or `"no:<reason>"`.
- From `Pending`, `ok:` gives `Charged(receipt)` and `no:` gives `Rejected(reason)`.
- `Charged` and `Rejected` never change.
- Any other event text throws `IllegalArgumentException`.
