### What this is about
A consumer reads a log and **commits** how far it got. One message that always fails (a **poison** message) must not block everything behind it.

### What you need to know
- The committed **offset** is the index of the next message to process.
- Move it only after a message is finished.
- After enough failures, put the message on a **dead-letter** list and continue.
- A shutdown is not a failure of the message.

### What you'll do
Run the first cell to see keys map to partitions. Then do the task.

## Task 1
Write `static int run(log, committed, handler, dead, maxAttempts)` in `Consumer`.
- Process from index `committed`, trying each message up to `maxAttempts` times.
- If all fail, add it to `dead` and move on.
- If the handler throws `Shutdown`, stop at once, not counting that message.
- **Return** the new offset.
