### What this is about
Two transfers in opposite directions each lock one account and wait for the other: **deadlock**. The cure is for everyone to take locks in the same order.

### What you need to know
- `synchronized (obj) { ... }` holds that object's lock.
- Deadlock needs a cycle of threads waiting on each other.
- Order locks by something unique, here `Account.id`.
- Check the balance **while holding** the locks.

### What you'll do
Run the first cell for an atomic maximum. Then do the task.

## Task 1
Fix `static void transfer(Account from, Account to, long cents)` in `Bank`.
- Move the money as one step.
- With too little money throw `IllegalStateException` and change nothing.
- Never deadlock, whatever the direction of concurrent transfers.
