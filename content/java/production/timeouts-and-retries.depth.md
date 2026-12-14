## Going deeper

Separate connect, per-attempt and overall deadlines. A read timeout that restarts on each byte received does not bound a slow trickling response. DNS resolution and waiting for a pooled connection also take time and need limits. Honour `Retry-After`. Retrying on a new instance helps when one is sick, and not when the dependency as a whole is overloaded, which is what the budget is for.

## Harder questions, answered

**The dependency's p99 is 800 ms and your caller allows 1 s. What do you do?** One attempt fits; a retry does not. Improve the dependency, hedge an idempotent read, or make the work asynchronous.

**How do you test this?** Inject delay and errors in a test server, and assert on attempts made and total time.
