### What this is about
**Encapsulation** means an object guarantees its own rules, so no caller can put it in a bad state. A bank account is the classic case: no negative amounts, no overdraft, no edited history.

### What you need to know
- `private` fields can only be changed through your methods.
- `static` belongs to the class; other fields belong to each object.
- Check everything **before** changing anything.
- `List.copyOf(list)` returns a copy that cannot be modified.

### What you'll do
Run the first cell to see static and instance fields. Then do the task.

## Task 1
Write class `Account` with:
- `deposit(long)` and `withdraw(long)`: a zero or negative amount throws `IllegalArgumentException`
- withdrawing more than the balance throws `IllegalStateException`
- `long balance()`
- `List<String> history()`: entries such as `+50` and `-20`, successful operations only, that the caller cannot change

A failed operation changes nothing.
