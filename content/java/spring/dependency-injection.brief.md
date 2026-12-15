### What this is about
With **dependency injection** a class is handed what it needs instead of creating it, and Spring does the wiring. When two objects fit one need, you must say which to use.

### What you need to know
- `@Component` makes a class a **bean** Spring manages.
- A single constructor is injected automatically.
- With two candidates, `@Primary` marks the default.
- Asking for `List<Notifier>` injects every implementation.

### What you'll do
Run the first cell to see a small container wired by hand. Then do the task.

## Task 1
- Keep `Alerts` depending on the `Notifier` interface, and make `EmailNotifier` the default.
- Make `Audit` receive **every** notifier: `channels()` returns their names, sorted.

**Check expects** `send("disk full")` to return `"email:disk full"`.
