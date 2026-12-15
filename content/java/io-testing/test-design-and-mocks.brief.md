### What this is about
The happy path is easy to test; the money is lost on the failures. A payment that times out may or may not have happened, and your code must not guess.

### What you need to know
- A **mock** stands in for a dependency; `verify` checks what was called, `inOrder` checks the order.
- `when(...).thenReturn(...)` and `doThrow(...).when(...)` script it.
- Record success only **after** it happens.
- A timeout is an **unknown** outcome, not a failure.

### What you'll do
Run the first cell to see a mock verified. Then do the task.

## Task 1
Fix `pay(orderId, cents)` in `Checkout`:
| case | do | return |
|---|---|---|
| already paid | don't call the gateway | `"already-paid"` |
| charge succeeds | then `markPaid` | `"paid"` |
| `Timeout` | don't mark | `"unknown"` |
| `Declined` | don't mark | `"declined"` |
