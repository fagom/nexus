## Going deeper

Checked exceptions must be declared or handled; unchecked ones signal programming errors or conditions the caller cannot sensibly recover from. `try`-with-resources closes in reverse order and attaches failures from `close` as suppressed exceptions, so the original is not lost. Returning from `finally` discards an exception silently. Creating an exception captures the stack, which is costly if used for ordinary control flow. Catching `Throwable` also catches `OutOfMemoryError`, after which the program's state cannot be trusted.

## Harder questions, answered

**How should layers translate exceptions?** Wrap the low-level cause in one that means something to the caller, always passing the cause to the constructor.

**What about `InterruptedException`?** Either propagate it or restore the flag with `Thread.currentThread().interrupt()`. Logging and carrying on breaks cancellation and shutdown.
