## Going deeper

A sampling profiler shows where CPU time goes; wall-clock profiling also shows waiting, which dominates most services. A flame graph's width is time, not order. Flight Recorder can run continuously with a ring buffer, so the minutes before an incident are available. For memory, allocation profiling finds what creates garbage and dumps find what retains it.

## Harder questions, answered

**The service is slow and every metric looks normal.** Trace one slow request across services; the time is often in a dependency, a queue before your code, or a lock that averages hide.

**How do you find which thread uses the CPU on Linux?** Take the thread id from `top -H`, convert it to hexadecimal and match the `nid` in a thread dump.
