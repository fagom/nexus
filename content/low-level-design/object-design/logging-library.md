## Requirements

Named loggers with levels; structured fields; several destinations with their own thresholds and formats; safe from many threads; and a promise about cost and failure.

## The pipeline

1. The **logger** checks the level. If disabled, return immediately.
2. It builds an immutable **record**: time, level, logger name, message, fields, and context such as a request id.
3. **Filters** may drop or enrich it.
4. A **handler or sink** formats and writes it.

Separating these lets one record go to the console as text and to a collector as JSON.

## Configuration and hierarchy

Loggers named `app.db.pool` inherit level and sinks from `app.db` and `app` unless overridden. This lets an operator turn on debug output for one subsystem. Make configuration changeable at run time and read it cheaply; an atomic pointer to an immutable configuration object avoids locking on every call.

## Cost when disabled

Debug calls are left in hot paths. The level check must come before string formatting and before computing expensive arguments. Offer lazy values (a lambda or a supplier), and in an interview point out that formatting a message eagerly with an f-string pays the price even when nothing is logged.

## Asynchronous writing

The calling thread puts the record on a bounded queue; a single consumer batches and writes. This keeps a slow disk or network from adding latency to requests and prevents interleaved lines. The queue must be bounded, or a stalled sink turns into an out-of-memory crash.

When it is full you choose:

| Policy | Effect | Suits |
|---|---|---|
| Block | The application slows | Audit trails |
| Drop newest | Recent events lost | General diagnostics |
| Drop oldest | History lost, latest kept | Crash investigation |
| Drop by level | Debug first, errors last | Most services |

Always count drops and report the count, so silence is not mistaken for calm.

## Failure and shutdown

A sink error must not propagate into business code. Fall back to standard error, rate-limit that fallback, and keep a counter. On shutdown, stop accepting, drain with a deadline, then close files. On a crash the queue is lost, which is a reason to flush error-level records synchronously.

## Files and security

Rotate by size or time and delete old files, or the disk fills. In containers, writing to standard output and letting the platform ship logs is usually better than managing files. Strip credentials and personal data before the record is queued, and escape newlines in user input so that nobody can forge log lines.
