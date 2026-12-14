## Tools

- `jcmd <pid> Thread.print` — thread dump.
- `jcmd <pid> GC.heap_info`, `GC.class_histogram` — memory summary.
- `jcmd <pid> JFR.start duration=60s filename=rec.jfr` — sampled CPU, allocation, locks and I/O; open it in JDK Mission Control.
- async-profiler — flame graphs including native frames.

## Method

Start from saturation: CPU, memory, threads, connections, disk, network. Find the saturated or waiting resource, then look at the code using it. Change one thing and compare.

## Decisions and trade-offs

Sampling profilers have low overhead and miss rare events; instrumentation sees everything and distorts timing. Continuous profiling costs a little all the time and saves hours when something happens.

## How it fails

- Restarting destroys the evidence. Capture dumps first.
- A single thread dump shows a moment; take three a few seconds apart.
- Averages hide the slow tail that users feel.

## In production

Make diagnostics available before you need them: `jcmd` in the image, permission to run it, a place to put large files, and a runbook. Heap dumps contain secrets and personal data, so restrict and delete them.
