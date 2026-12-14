## 1
A `BankAccount` keeps `balance` private and offers `deposit` and `withdraw`. Because callers cannot assign the field, the rule “balance never goes negative” lives in one method and cannot be bypassed. If the field were public, every caller would have to remember the rule, and one day one of them would not.

## 2
If `new Account(-50)` succeeds, every method afterwards has to cope with an impossible state. Throw `IllegalArgumentException` in the constructor instead, so an invalid object never exists. Assign fields `final` where they do not change. Also avoid passing `this` to other code before construction has finished, since it would see half-set fields.

## 3
Every public method is a promise someone may depend on. Start private and widen only when a caller needs it. Returning the internal `List` itself lets callers add to it behind your back; return `List.copyOf(items)` instead. You can then swap the list for a map later without breaking anyone.
