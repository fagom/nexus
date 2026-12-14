## Decisions and trade-offs

- **Physical timestamps** are readable and unreliable for ordering; **logical clocks** order causally and say nothing about wall time; hybrid clocks give both approximately.
- **A single sequencer** gives a total order and limits throughput.
- **Order only what needs it,** usually per key.

## How it fails

Last-writer-wins discards a newer write because one server's clock is ahead. A lease expires early or late. A time step backwards produces negative durations. Logs from two machines appear to show an effect before its cause. A long pause lets a process act on information that is no longer true.

## In production

Run time synchronisation and alert on offset. Use a monotonic clock for durations and timeouts. Include sequence numbers or versions on records that can be updated concurrently. Never rely on clocks alone for mutual exclusion; use fencing tokens.
