## Going deeper

A thread moves between new, runnable, blocked (waiting for a monitor), waiting, timed waiting and terminated. A Java "runnable" thread may in fact be waiting inside a native I/O call, so a dump needs the stack as well as the state. Daemon threads do not keep the JVM alive and are stopped without running `finally` blocks at exit. `Thread.stop` is unsupported because it released locks with invariants half updated, which is why cancellation is cooperative. Blocking classic socket reads do not respond to interrupt on platform threads; closing the socket or a read timeout does.

## Harder questions, answered

**How would you stop a thread stuck in a library that ignores interrupts?** Close the resource it waits on, use the library's timeout, or isolate it in a process you can kill.

**Why is `ThreadLocal` risky with pools?** The value outlives the task, leaking data into the next request and keeping objects alive. Remove it in `finally`, or use scoped values where your Java version has them.
