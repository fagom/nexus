## Going deeper

JUnit creates a new instance of the test class for each method, so fields do not leak between tests. `@ParameterizedTest` runs one behaviour over many inputs. `assertThrows` returns the exception for further checks. AssertJ gives readable chains and better failure messages. Inject `Clock` so time-dependent code is testable, and use `@TempDir` for files. Tests must not depend on execution order.

## Harder questions, answered

**How do you test asynchronous code?** Wait on a condition with a timeout, or inject an executor that runs inline. A fixed `sleep` is either flaky or slow.

**What makes a good failure message?** It says what was expected, what happened and which case, so the fault is clear without a debugger.
