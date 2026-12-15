## Going deeper

A sampling profiler shows where CPU time goes; wall-clock profiling also shows waiting, which dominates most services. A flame graph's width is time, not order. Flight Recorder can run continuously with a ring buffer, so the minutes before an incident are available. For memory, allocation profiling finds what creates garbage and dumps find what retains it.

## Harder questions, answered

**The service is slow and every metric looks normal.** Trace one slow request across services; the time is often in a dependency, a queue before your code, or a lock that averages hide.

**How do you find which thread uses the CPU on Linux?** Take the thread id from `top -H`, convert it to hexadecimal and match the `nid` in a thread dump.

## A worked example

The 99th percentile rose from 80 ms to 900 ms, but CPU is low. Low CPU with high latency means threads are waiting. A thread dump shows 180 request threads parked in the connection pool's `getConnection`. The pool has 10 connections. The database shows one query now taking 700 ms: a release added a filter on a column with no index.

The fix is the index, not a bigger pool. A bigger pool would have sent more slow queries to an already busy database.

```
jcmd <pid> JFR.start duration=60s filename=rec.jfr settings=profile
jcmd <pid> Thread.print > dump1.txt
top -H -p <pid>     # which thread uses CPU; match its id in hex to nid=
```

## Common mistakes

- Restarting first and losing the evidence. Take a dump, then restart.
- Reading averages, which hide the tail.
- Optimising code that a profile shows is not hot.
- Sharing heap dumps freely; they contain user data and secrets.
- Declaring success because the graph improved after traffic dropped.

## What interviewers probe

This is usually a scenario: the service is slow, what do you do? Narrate an order. Confirm the symptom and its start time, check what changed, separate the layers (is time spent on CPU, waiting on a lock, on I/O, or in garbage collection), gather one piece of evidence for each hypothesis, mitigate, then fix the cause and add an alert that would have caught it. Interviewers want to see that you form hypotheses and test them rather than list tools.

## Check yourself

**High CPU, how do you find the code?** A sampling profile: Flight Recorder or async-profiler produce a flame graph where width shows time. Or take thread dumps and look for the same runnable frames each time.

**What should be in place before the incident?** Request rate, error rate and latency percentiles per endpoint, GC and pool metrics, structured logs with a request ID, and a written way to take dumps in production.

## Practice

Build a service with three deliberate faults: a slow loop, a lock held during a sleep and a list that only grows. Find each with a tool, not by reading the code: a flame graph or repeated thread dumps for the first two, a heap histogram from `jcmd <pid> GC.class_histogram` for the third.

Write down what you saw and how it pointed to the cause. That story, told in two minutes, is an excellent answer to the question about the hardest problem you have debugged, provided it is told as practice and not as production experience.

## In one minute

Confirm the symptom and when it began, check what changed, decide whether time goes to CPU, waiting or collection, gather evidence with the matching tool, mitigate first, then fix one thing and measure again. Capture a dump before restarting, or the evidence is gone, and write down what you learned.

Then add the missing alert.

Record the finding in a short note.
