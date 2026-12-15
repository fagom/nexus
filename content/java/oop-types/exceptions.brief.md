### What this is about
Failures happen part way. Resources must still be closed, and whoever handles the error needs to know how far you got and why it failed.

### What you need to know
- `try (source; sink) { ... }` closes both however the block ends, in reverse order.
- Throwing a new exception with the old one as **cause** keeps the history.
- `AutoCloseable` is what try-with-resources needs.

### What you'll do
Run the first cell and note the closing order. Then do the task.

## Task 1
Fix `Copier.copy(source, sink)`, which returns the number of records written.
- Read until `source.next()` returns `null`, writing each record.
- Close both on success and on failure.
- Wrap a `RuntimeException` from reading or writing in `CopyFailed`, with a message containing how many records were written and the original as cause.
