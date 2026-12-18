## 1
### What a logger does

Think of the diary kept at a hospital reception in Chennai. Every event is written down with a time: "09:12 ambulance arrived", "09:40 visitor complained about the lift". Some entries are routine, some urgent. The diary is useful for two reasons: when something goes wrong, you can read back what happened; and the person writing it must not be so slowed down by the diary that they stop doing their real job.

A **logging library** is the software version. Every program emits little notes about what it is doing, and when a customer complains or a server misbehaves at 3 a.m., those notes are often the only evidence. Designing one is a popular low-level design prompt because the interface is simple and the hard parts are hidden: **speed, safety under load, and not crashing the very program you are observing**. The caption sets the scope: *"Levels, named loggers, several destinations, structured fields, and no surprises under load."*

### What callers want to write

```python
log = get_logger("payments.checkout")

log.info("order placed", order_id=4711, amount=1500)
log.warning("payment slow", ms=2300)
log.error("charge failed", order_id=4711, exc=err)
```

- A **logger** has a **name** (`payments.checkout`), so you can say "show me only the payments module"
- Messages have a **level** that says how important they are
- Extra **structured fields** (`order_id=4711`) travel with the message, so tools can search by them instead of parsing sentences

### Levels

Five levels are standard, from least to most severe:

| Level | Number | Meaning | Example |
|---|---|---|---|
| **DEBUG** | 10 | Detailed internals, for developers | "cache miss for key 42" |
| **INFO** | 20 | Normal important events | "order placed" |
| **WARNING** | 30 | Something odd, but handled | "retrying after timeout" |
| **ERROR** | 40 | An operation failed | "charge failed" |
| **CRITICAL** | 50 | The program may not continue | "database unreachable" |

A logger has a **threshold**. Setting it to INFO means: *emit INFO and above; ignore DEBUG.* In production you typically run at INFO (or WARNING); you turn DEBUG on for one module while investigating a bug.

### Named loggers form a tree

Dots in the name build a hierarchy: `payments.checkout` is a child of `payments`, which is a child of the **root**. A child with no setting of its own **inherits** its parent's level and destinations. So you can write:

```python
set_level("payments", "DEBUG")        # everything under payments logs debug
set_level("payments.checkout", "WARNING")   # except checkout, which is quieter
```

### Requirements, written down

```
API: get_logger(name), log.debug/info/warning/error/critical(message, **fields)
Levels with per-logger thresholds, inherited down the name tree.
Several destinations ("sinks"): console, file (with rotation), network.
Formats: readable text for people, JSON for machines.
Thread safe; lines from different threads must not interleave.
Must not slow the caller much, and must never crash the caller.
Out of scope: log search, dashboards, long-term storage (that's the logging *system*).
```

### The hidden requirement: logging must never hurt the program

A logger runs inside every request. It must be:

- **Cheap when off:** a disabled DEBUG call should cost almost nothing
- **Cheap when on:** it shouldn't make every request wait for a disk or network write
- **Safe:** a full disk, a dead log server or a bad format string should **never** raise an exception into business code

The rest of the lesson is how to deliver those three.

### The pipeline, previewed

```
code ─▶ Logger (level filter) ─▶ record ─▶ queue ─▶ writer ─▶ Formatter ─▶ Sinks (file, network)
```

### Reading the diagram

Two boxes: `code` and `Logger(level filter)`, joined by `app>lg`. **The first thing every call meets is the level filter.** Say what the filter should do with a DEBUG message when the threshold is INFO, and why that should be as cheap as possible.

### What an interviewer will push on

*"Design a logging library."* "I'd define the API as named loggers with levels and structured fields, with the level threshold inherited down a dotted name tree. Then the pipeline: a record is created only if the level is enabled, formatted by a formatter, and written by sinks such as console, file and network. The important extras are asynchronous writing so callers aren't slowed, and a policy for overload and shutdown."

*"Why structured fields instead of putting everything in the message?"* "Tools can filter and aggregate by field, such as every line with order_id 4711, without parsing free text."

> **New words**
> - **Logger:** the object code calls to emit messages.
> - **Level (severity):** how important a message is.
> - **Threshold:** the lowest level a logger will emit.
> - **Structured logging:** attaching key-value fields rather than only text.
> - **Sink (handler, appender):** a destination such as a file or the console.
> - **Root logger:** the top of the name tree.

### Check yourself

**1. What does a logger set to WARNING do with an INFO message?**
Ignores it: only WARNING and above are emitted.

**2. What does a child logger do with a level it hasn't set?**
Inherits it from its parent in the name tree.

## 2
### Records: capture, then format

When the code writes `log.info("order placed", order_id=4711)`, two distinct things must happen: *capture what happened*, and *turn it into text*. The caption: *"The call creates a record of level, time, message and fields. A disabled level returns before any string is built."*

### The record

```python
from dataclasses import dataclass, field
import time, threading

@dataclass(frozen=True)
class Record:
    level: int
    logger: str
    message: str
    fields: dict
    ts: float                    # wall-clock time.time() at creation
    thread: str
    exc_text: str | None = None  # a formatted traceback, if any
```

A record is **plain data**: *what happened, when, and where*. It contains no formatting. Why separate them? Because the same event may need several shapes (text for the console, JSON for the log service), and capturing *once* is cheaper than formatting once per destination. It is also easy to put in a queue (step 5), test, and replay.

### Disabled levels return early

```python
class Logger:
    def __init__(self, name, parent, config):
        self.name, self._parent, self._config = name, parent, config
        self._level = None                      # None = inherit

    def effective_level(self) -> int:
        node = self
        while node._level is None and node._parent is not None:
            node = node._parent
        return node._level if node._level is not None else WARNING

    def is_enabled_for(self, level: int) -> bool:
        return level >= self.effective_level()

    def info(self, message, **fields):
        if self.is_enabled_for(INFO):           # the cheap check comes FIRST
            self._emit(INFO, message, fields)

    def _emit(self, level, message, fields):
        rec = Record(level, self.name, message, fields,
                     time.time(), threading.current_thread().name)
        self._config.dispatch(rec)
```

The `if self.is_enabled_for(...)` line is the callout's point: **a disabled level returns before any string is built.**

### Why "before any string is built" matters

Compare:

```python
log.debug("user " + str(user) + " has cart " + json.dumps(cart))     # BAD
log.debug("user %s has cart %s", user, cart)                         # better
log.debug("cart loaded", user=user.id, items=len(cart))              # best: fields
```

In the **first** form, Python builds the full string, calling `str(user)` and `json.dumps(cart)` (possibly milliseconds of work) **before** `debug` is even entered, and then the logger throws it away because DEBUG is off. Multiply by thousands of calls per second and logging that is *off* still burns CPU. In the **second**, the arguments are passed unformatted; the logger formats only if enabled. In the **third** (structured), only cheap values are passed.

For expensive arguments, offer a lazy form:

```python
if log.is_enabled_for(DEBUG):
    log.debug("state dump", dump=expensive_dump())
# or accept a callable:  log.debug("state dump", dump=lambda: expensive_dump())
```

Python's own `logging` uses `%s` placeholders for the same reason.

### What goes into a record, field by field

| Field | Source | Notes |
|---|---|---|
| `level` | Method called | Numeric, so comparisons are cheap |
| `logger` | The logger's name | Lets sinks filter by module |
| `message` | Argument | A short, constant sentence is better than one with data glued in |
| `fields` | Keyword arguments | Searchable key-values |
| `ts` | `time.time()` | Wall clock, for humans and cross-machine ordering |
| `thread` | Current thread | Helps untangle concurrent requests |
| `exc_text` | Exception info | Traceback captured at the call site |
| (optional) `context` | Request-scoped fields | e.g. `request_id` (below) |

### Context fields: the request id

In a web server, a single request produces dozens of log lines across several functions. To tie them together, attach a **request id** to every record automatically, without passing it through every function:

```python
import contextvars
_ctx = contextvars.ContextVar("log_ctx", default={})

def bind(**kv):                         # called once at the start of a request
    _ctx.set({**_ctx.get(), **kv})

# inside _emit:
fields = {**_ctx.get(), **fields}       # merge ambient context with call-site fields
```

`contextvars` gives each thread (or `asyncio` task) its own copy, so concurrent requests don't mix. Now `grep request_id=abc123` returns the whole story of one request. This one feature is a large part of why structured logging is valuable.

### Exceptions

`log.error("charge failed", exc=err)` should capture the **traceback** as text at the call site (`traceback.format_exception(...)`) into `exc_text`, because by the time a background writer formats it, the exception object may be gone, or reference huge objects, or be mutated. **Capture what you need immediately and make it a plain string.**

### Safe by construction

Building a record must not throw. A field whose value's `__str__` raises, or an object that can't be converted, shouldn't take down the caller. The formatting step (step 4) wraps value conversion in a `try/except` and substitutes `"<unprintable>"`. The rule: **a logging call must never raise into the caller.**

### The `changes` panel

Nothing structural is added in this step, which is why the diagram still shows `code` and `Logger(level filter)`. The work is in the **Record** that flows out of the filter.

### Reading the diagram

The same two boxes as in step 1: `code` and `Logger(level filter)`. **This step is about what happens inside the second box:** check the level, and only then build a record. Say what work the caller avoids by passing fields instead of a pre-built string.

### What an interviewer will push on

*"Why not format the message immediately?"* "Formatting is wasted work if the level is disabled, and the same record may need different formats for different sinks. I capture a plain record first, level, time, logger, message, fields, thread and exception text, and format later."

*"How do you tie together all lines of one request?"* "Request-scoped context stored in a context variable and merged into every record, so a request id appears on each line without being passed through every function."

> **New words**
> - **Record:** the captured data of one log event.
> - **Lazy evaluation:** doing work only if it turns out to be needed.
> - **Context variable:** a variable with a separate value per thread or async task.
> - **Traceback:** the text trail showing where an exception happened.
> - **Request id (correlation id):** an identifier shared by all logs of one request.

### Check yourself

**1. Why is `log.debug("x " + expensive())` wasteful when DEBUG is off?**
The string is built before the call, so the work is done and thrown away.

**2. Why capture the exception as text immediately?**
The writer runs later, and the exception object may be gone or large; text is safe to carry.

## 3
### Sinks: destinations as objects

Where do the records go? The console while developing; a file in production; a log aggregation service across the network. The caption: *"File, console and network implement write(). Adding one is a configuration change."* Each destination is a **sink**, behind one small interface:

```python
class Sink(ABC):
    @abstractmethod
    def write(self, text: str) -> None: ...
    def flush(self) -> None: ...
    def close(self) -> None: ...

class ConsoleSink(Sink):
    def __init__(self, stream=sys.stderr): self._s = stream
    def write(self, text):  self._s.write(text + "\n")
    def flush(self):        self._s.flush()

class FileSink(Sink):
    def __init__(self, path, max_bytes=50_000_000, backups=5):
        self._path, self._max, self._backups = path, max_bytes, backups
        self._f = open(path, "a", encoding="utf-8")
        self._size = os.path.getsize(path)
    def write(self, text):
        data = text + "\n"
        if self._size + len(data.encode()) > self._max:
            self._rotate()
        self._f.write(data)
        self._size += len(data.encode())
    def flush(self): self._f.flush()
    def close(self): self._f.close()

class NetworkSink(Sink):
    def __init__(self, host, port): ...
    def write(self, text): self._send(text.encode())      # batching and retry inside
```

The logger doesn't know which sinks exist: it hands records to a **dispatcher** which fans out to all registered sinks. The picture shows a `writer` box that feeds a `file sink` and a `network sink` (`w>file`, `w>net`); the `changes` line reads `+ Sink interface`.

### Adding a destination is configuration

```python
configure(
    level="INFO",
    sinks=[ConsoleSink(), FileSink("/var/log/app.log"), NetworkSink("logs.internal", 5140)],
)
```

Add Slack alerts for CRITICAL only? Write `SlackSink` and register it with a **level filter** of its own:

```python
configure(sinks=[
    (ConsoleSink(),        {"min_level": DEBUG}),
    (FileSink("app.log"),  {"min_level": INFO}),
    (SlackSink(hook),      {"min_level": CRITICAL}),
])
```

No change to `Logger`, `Record` or any caller: the open/closed principle at work, and the strategy pattern again.

### File rotation

A log file that grows forever fills the disk. **Rotation** starts a new file when the current one is big or old:

```
app.log          ← current
app.log.1        ← previous
app.log.2
...
app.log.5        ← oldest; the next rotation deletes it
```

```python
def _rotate(self):
    self._f.close()
    for i in range(self._backups - 1, 0, -1):
        src = f"{self._path}.{i}"
        if os.path.exists(src):
            os.replace(src, f"{self._path}.{i + 1}")      # shift numbers up
    os.replace(self._path, f"{self._path}.1")
    self._f = open(self._path, "a", encoding="utf-8")
    self._size = 0
```

Rotate by **size** (50 MB) or **time** (daily). Keep a bounded number of backups, and compress old ones. Say it out loud: *"rotation bounds disk use; without it a chatty service fills the volume and takes down the host."*

### Sink failures stay inside the sink

What if the file can't be written (disk full) or the network sink can't connect? **The caller must not see it.** The dispatcher wraps each sink call:

```python
def dispatch(self, text_by_sink):
    for sink, text in text_by_sink:
        try:
            sink.write(text)
        except Exception as e:
            self._sink_errors += 1                    # count it
            self._fallback_stderr(f"log sink {sink!r} failed: {e}")   # last resort, rate-limited
```

One broken sink doesn't stop the others. Also **rate-limit** the fallback message, or a failing sink spams stderr just as badly. And a network sink should have a **timeout** and **bounded retry** so it doesn't wait for a dead server forever.

### Filters

Beyond levels, a sink may want a **filter**: only records from `payments.*`, or only those with `fields["audit"] == True`. A filter is a predicate `Record -> bool`. Keep the idea small: `min_level` plus an optional predicate.

### Sinks and concurrency

Two threads writing to the same file can interleave bytes: "order plac" from one thread, "ERROR charge" from another, giving unreadable lines. Two cures: lock inside each sink's `write`, or (better, step 5) funnel all records through **one writer thread** so only one thread ever touches a sink.

### Standard output as a sink in modern deployments

In containers the usual advice is: **just write to stdout**, one JSON object per line, and let the platform (Docker, Kubernetes, a log agent) collect, rotate and ship it. Then your library needs only a `ConsoleSink`. Mention this: it's often the right answer in cloud deployments, and it removes rotation and network code from the application.

### Reading the diagram

New boxes `writer`, `file sink` and `network sink` appear, with arrows `w>file` and `w>net`. **The writer hands the same text to each sink independently, so one failing does not stop the other.** Say which of the two sinks would use a timeout, and why.

### What an interviewer will push on

*"How do you support several destinations?"* "A Sink interface with write, flush and close. The logger's pipeline fans out to the configured sinks, each with its own minimum level and optional filter. Adding a destination is a new class plus configuration; the logger doesn't change."

*"What if a sink fails?"* "The failure is contained: caught per sink, counted, reported to stderr at a limited rate, and the other sinks continue. Logging must never raise into application code."

> **New words**
> - **Sink (handler):** a destination that writes log text.
> - **Rotation:** starting a new log file when the current one is full or old.
> - **Fan-out:** sending the same item to several receivers.
> - **Filter:** a rule that decides whether a record goes to a sink.
> - **Fallback:** a last-resort path when the normal one fails.

### Check yourself

**1. How do you add a Slack alert for CRITICAL messages only?**
Write a `SlackSink` and register it with `min_level=CRITICAL`; nothing else changes.

**2. Why does logging code catch exceptions from a sink?**
A broken destination must not crash the application or block other sinks.

## 4
### Format: one record, many shapes

The same event, *order 4711 placed for ₹1,500*, is wanted in two forms. A developer reading a terminal wants:

```
2026-12-18 09:12:03 INFO  payments.checkout  order placed  order_id=4711 amount=1500
```

A log search system wants:

```json
{"ts":"2026-12-18T03:42:03.120Z","level":"INFO","logger":"payments.checkout","msg":"order placed","order_id":4711,"amount":1500}
```

The caption: *"Text for people, JSON for machines. Each sink chooses its formatter."* A **Formatter** is a small object that turns a `Record` into a string:

```python
class Formatter(ABC):
    @abstractmethod
    def format(self, rec: Record) -> str: ...

class TextFormatter(Formatter):
    LEVEL = {10: "DEBUG", 20: "INFO ", 30: "WARN ", 40: "ERROR", 50: "CRIT "}
    def format(self, rec):
        when = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(rec.ts))
        kv = " ".join(f"{k}={_safe(v)}" for k, v in rec.fields.items())
        line = f"{when} {self.LEVEL[rec.level]} {rec.logger}  {rec.message}  {kv}".rstrip()
        return line + (("\n" + rec.exc_text) if rec.exc_text else "")

class JsonFormatter(Formatter):
    def format(self, rec):
        obj = {"ts": _iso(rec.ts), "level": LEVEL_NAME[rec.level],
               "logger": rec.logger, "msg": rec.message, **_jsonable(rec.fields)}
        if rec.exc_text:
            obj["exc"] = rec.exc_text
        return json.dumps(obj, separators=(",", ":"), default=str)
```

Each sink holds one formatter: `ConsoleSink(formatter=TextFormatter())`, `FileSink("a.log", formatter=JsonFormatter())`. The picture adds a `Formatter` box between the writer and the sinks (`w>fmt`).

### Why separate format from record and sink

Three independent choices vary:

```
what happened  → Record
what it looks like → Formatter
where it goes  → Sink
```

Any combination works (JSON to a file, text to the console, JSON over the network) because each piece does one job. If the logger formatted text itself, adding JSON would mean editing the logger, every sink would get the same shape, and tests would compare brittle strings.

### JSON details that matter

- **One object per line** (newline-delimited JSON, "NDJSON"): easy to ship and to `grep`; never pretty-print multi-line JSON
- **Escape properly:** quotes, newlines and control characters in messages must be escaped; `json.dumps` does it, hand-built strings don't
- **Stable key names:** `ts`, `level`, `logger`, `msg`; other tools depend on them
- **Timestamps in UTC, ISO-8601** (`2026-12-18T03:42:03.120Z`) for machines; local time is for humans only
- **Don't let fields overwrite core keys:** a user field named `level` shouldn't replace the real one (prefix, or reject)
- **Handle unserialisable values:** `default=str` falls back to `str(value)` instead of raising
- **Bound the size:** truncate huge values (a 5 MB request body) with a marker like `…[truncated 5MB]`

### Worked example

```python
log.info("order placed", order_id=4711, amount=1500)
```

- `TextFormatter` →
  `2026-12-18 09:12:03 INFO  payments.checkout  order placed  order_id=4711 amount=1500`
- `JsonFormatter` →
  `{"ts":"2026-12-18T03:42:03.120Z","level":"INFO","logger":"payments.checkout","msg":"order placed","order_id":4711,"amount":1500}`

(The text uses IST; the JSON uses UTC. 09:12 IST is 03:42 UTC, since IST is UTC+5:30.)

### Formatting cost

Formatting is the expensive part of logging (string building, JSON encoding, timezone conversion). Two consequences:

- **Do it off the caller's thread** (step 5): the caller creates the cheap `Record`; the writer thread formats
- **Cache the timestamp string** for each second: many records share it, so avoid redoing `strftime` for every line

### Redaction belongs here too

Formatting is where a record is turned into outbound text, which makes it a good place for a **redaction** step (step 7): replace the values of fields named `password`, `token`, `card_number` with `"***"` before anything is written.

### Reading the diagram

A `Formatter` box joins, feeding the sinks (`w>fmt`, then `w>file` and `w>net`). **The writer asks the formatter for text, then hands the text to the sink.** Say which of the three, Record, Formatter or Sink, you'd change to add a CSV output.

### What an interviewer will push on

*"How would you support both human-readable and machine-readable logs?"* "A Formatter interface that turns a record into a string: one text implementation and one JSON implementation, one object per line with stable keys and UTC ISO timestamps. Each sink picks its formatter, so the same record can go to the console as text and to the log service as JSON."

*"What goes wrong with hand-built JSON?"* "Unescaped quotes and newlines produce invalid lines, and unserialisable values raise. I'd use a real JSON encoder with a safe fallback and truncate oversized values."

> **New words**
> - **Formatter:** turns a record into text.
> - **NDJSON:** one JSON object per line.
> - **ISO-8601:** the standard date-time text format.
> - **UTC:** the universal time standard, with no daylight saving.
> - **Redaction:** hiding sensitive values.
> - **Truncate:** cut a value to a maximum length.

### Check yourself

**1. Which three things vary independently in the design?**
What happened (record), how it looks (formatter) and where it goes (sink).

**2. Why use UTC in JSON logs?**
Logs from many machines and time zones can be ordered and compared unambiguously.

## 5
### Async: get off the request path

Suppose each `log.info` writes straight to a file. A disk write usually takes microseconds, but sometimes **milliseconds or more** (the disk is busy, a network drive stalls, `fsync` waits). A network sink can take seconds or hang. If the request thread does that write, **every request that logs now waits for the slowest log write**. Logging has become part of your latency. The caption: *"The caller enqueues and returns; one writer drains in batches."*

### The design: a queue and a writer thread

```
request threads ──▶ [ bounded queue ] ──▶ one writer thread ──▶ format ──▶ sinks
   (fast: put)                              (slow work happens here)
```

```python
import queue, threading

class AsyncDispatcher:
    def __init__(self, sinks, capacity=10_000, batch=200, flush_every=0.5):
        self._q: queue.Queue = queue.Queue(maxsize=capacity)
        self._sinks = sinks
        self._batch, self._flush_every = batch, flush_every
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="log-writer", daemon=True)
        self._thread.start()

    def submit(self, rec: Record):
        self._q.put_nowait(rec)                      # step 6 decides what to do when full

    def _run(self):
        while not (self._stop.is_set() and self._q.empty()):
            batch = []
            try:
                batch.append(self._q.get(timeout=self._flush_every))
                while len(batch) < self._batch:
                    batch.append(self._q.get_nowait())       # grab whatever is waiting
            except queue.Empty:
                pass
            if batch:
                self._write_batch(batch)

    def _write_batch(self, batch):
        for sink, fmt in self._sinks:
            try:
                for rec in batch:
                    sink.write(fmt.format(rec))
                sink.flush()                          # flush once per batch, not per line
            except Exception:
                self._count_sink_error(sink)
```

The caller does three cheap things: check the level, build a record (microseconds), `put_nowait` (microseconds), and **returns**. The writer thread does the slow work.

### Why batch

Flushing after every line forces a system call each time. Writing 200 lines and flushing **once** cuts overhead dramatically (often 10x to 100x for file and network sinks), and the network sink can send **one packet** with 200 lines. The trade-off: a line may sit in the queue for up to `flush_every` (say half a second) before it's written, so a crash can lose the last half-second (see step 7).

### One writer keeps lines whole

The callout: *"One writer also keeps lines from interleaving."* With many threads writing directly, even a single `write` call may be split, producing garbled output like `ordeERROR r placed charge failed`. With **one** writer thread, only one thread ever writes to each sink, so each line is written in one piece and **order within the queue is preserved**, no locks inside sinks needed. (This is the same "one owner, send messages" idea as the elevator's control loop.)

### Ordering across threads

The queue preserves the order in which records were *enqueued*, which is the order that matters for diagnosing. Records carry their own timestamp from creation, so even if the writer is behind, the `ts` is the event's time, not the write time.

### What this costs

- **Memory:** up to `capacity` records waiting (10,000 × maybe 500 bytes = 5 MB; bound it)
- **Delay:** lines appear slightly later than the event
- **Crash risk:** records still in the queue are lost if the process dies hard (kill -9, power cut)
- **Complexity:** a thread to manage, start-up and shutdown order (step 7)

For most services the trade is clearly worth it. For a **critical audit log** that must not lose a line, write **synchronously** (and accept the latency), or use a durable local file with `fsync` before acknowledging. Offering both modes (`async=True/False`) is a good design: *the right choice depends on the log's purpose.*

### Python's version of this idea

Python's `logging` has `QueueHandler` (puts records on a queue) and `QueueListener` (a thread draining it): exactly this design. Mention that real libraries (Log4j2's async loggers with the LMAX Disruptor ring buffer, Go's zap, Rust's tracing appenders) do the same, with lock-free ring buffers for speed.

### Multi-process note

If you run 8 worker processes (a typical Python web server), each has **its own** writer, and 8 processes appending to one file can interleave. Options: each process writes its own file, or send to a **single logging process** (via a socket or `QueueListener` over a multiprocessing queue), or write to stdout and let the platform collect.

### Reading the diagram

A `bounded queue` box appears between the logger and the writer (`lg>q`, then `q>w`). **The logger only ever talks to the queue; the writer is a separate stage.** Say which of the two arrows is a fast operation executed on the caller's thread.

### What an interviewer will push on

*"How do you stop logging from slowing requests?"* "The caller builds a cheap record and puts it on a bounded queue, then returns. A single writer thread takes batches, formats them and writes to the sinks, flushing once per batch. A single writer also keeps lines from interleaving."

*"What does async logging cost?"* "A small delay, memory for the queue, and the risk of losing queued records on a hard crash. For an audit log that can't lose lines I'd write synchronously, or offer it as a mode."

> **New words**
> - **Asynchronous (async) logging:** records are written by another thread, not the caller.
> - **Bounded queue:** a queue with a maximum size.
> - **Batching:** handling many items per operation.
> - **Flush:** force buffered data out to its destination.
> - **Ring buffer:** a fixed-size circular queue.
> - **Interleaving:** pieces of different writes mixing together.

### Check yourself

**1. Which work moves off the caller's thread?**
Formatting and writing to the sinks, including slow disk or network operations.

**2. Why flush once per batch?**
Each flush is a costly system call, so doing it once per many lines is far cheaper.

## 6
### Overload: a full queue

The queue is bounded, and every bounded queue can fill up. The caption: *"Block and slow the service, or drop and lose lines. Drop low levels first and count what was dropped."* When does it fill? A burst of errors (an outage produces thousands of lines per second), a slow sink (the network log server is down), or a runaway loop logging in a tight cycle. **The worst time to lose logs or freeze is exactly when things are going wrong.**

### The two honest choices

When `put` finds the queue full, you must pick:

| Policy | What happens | Good | Bad |
|---|---|---|---|
| **Block** | The caller waits until there's room | Nothing is lost | A slow log sink now **slows the whole service**: logging has taken the service down |
| **Drop** | The record is discarded immediately | The service keeps running at full speed | Some lines are lost, maybe the very ones you needed |

There's no free option. Say it plainly: *"This is a trade-off between completeness and availability. For most services, availability wins: I would rather lose a few DEBUG lines than stall a payment."*

### The nuanced answer: drop by importance, and count

*"Drop low levels first and count what was dropped."* Not all lines are equal. Under pressure:

1. **Keep** ERROR and CRITICAL; they explain the failure
2. **Drop** DEBUG, then INFO, then WARNING first
3. **Count** every drop, so you *know* data is missing

```python
def submit(self, rec: Record):
    try:
        self._q.put_nowait(rec)
        return
    except queue.Full:
        pass
    if rec.level >= ERROR:
        # important: make room by evicting the oldest low-level record, or wait briefly
        if self._evict_low_priority() or self._try_put_with_timeout(rec, 0.05):
            return
    self._dropped[rec.level] += 1                      # count by level
```

A simple structure to implement priority: **two queues**, a small, protected one for ERROR+ and a larger one for the rest. The writer drains the important queue first.

### Make the loss visible

A silent drop is the worst kind. Two measures:

- **A dropped counter** per level, exposed as a metric, and
- **A summary record** inserted by the writer when it next has room: `"WARN dropped 4,812 INFO records between 09:12:03 and 09:12:09 (queue full)"`

Now a reader of the log sees the gap and knows that the quiet seconds weren't really quiet. The picture shows the new `dropped count` box fed from the queue (`q>drop`).

### Preventing floods at the source

Dropping at the queue is the last defence. Better to stop floods earlier:

- **Rate limiting per call site or message:** if the same message appears more than N times per second, emit the first few and then a summary: `"payment slow (suppressed 1,200 similar in the last 10 s)"`
- **Sampling:** for very chatty DEBUG paths, log 1 in 100
- **Dedup of identical exceptions** in a tight loop
- **Level discipline:** a hot loop must not log at INFO per iteration

```python
class RateLimiter:
    def __init__(self, per_second=5): ...
    def allow(self, key) -> bool: ...        # token bucket per message key
```

### Slow sinks versus the queue

If the **network sink** is the slow one, it shouldn't hold up the **file sink**. Give each sink its **own queue and writer thread**, so a stuck network sink fills only its own queue and drops its own records, while the file sink continues normally. This is called **bulkheading** (isolating failures, like watertight compartments in a ship).

### Timeouts and circuit breaking for the network sink

- Set connect and send **timeouts** (say 2 seconds)
- After N consecutive failures, **open a circuit**: stop trying for 30 seconds, dropping (and counting) records for that sink, then retry with a single probe
- Optionally **spill to local disk** and ship later (a store-and-forward agent)

### Trace of an overload

```
Queue capacity 4. Levels: D = DEBUG, E = ERROR.   Sink stalls.
t1 put D1 → ok   queue [D1]
t2 put D2 → ok   [D1 D2]      t3 D3 [D1 D2 D3]   t4 D4 [D1 D2 D3 D4]  (full)
t5 put D5 → full, DEBUG → dropped (count D: 1)
t6 put E1 → full, ERROR → evict oldest low priority (D1), insert E1 → [D2 D3 D4 E1]  (dropped D: 2)
Sink recovers → writer drains, then logs: "WARN dropped 2 DEBUG records"
```

### The decision to state in an interview

> "By default I'd drop with priority and count, because a logging problem shouldn't become a service outage. For an audit trail, where loss is unacceptable, I'd use a separate synchronous or durable path, and accept back-pressure there."

### Reading the diagram

A new box, `dropped count`, appears, fed from the queue (`q>drop`). **The drop path is part of the design, not an accident:** it has its own counter and its own summary line. Say which levels survive longest in a full queue, and what the log shows afterwards.

### What an interviewer will push on

*"What happens when the log queue is full?"* "Either block the caller, which risks a slow sink stalling the service, or drop records, which loses data. I'd drop by priority, lowest levels first, never ERROR if I can help it, and count the drops, then emit a summary line so the gap is visible. I'd also rate-limit repetitive messages at the source."

*"How do you stop one slow destination from affecting the others?"* "Each sink gets its own queue and writer, so a stuck network sink only fills its own queue. Add timeouts and a circuit breaker for the network sink."

> **New words**
> - **Back-pressure:** slowing producers when consumers can't keep up.
> - **Load shedding:** dropping work deliberately under overload.
> - **Bulkhead:** isolating parts so one failure doesn't spread.
> - **Token bucket:** a rate-limiting method that allows bursts up to a limit.
> - **Sampling:** keeping only a fraction of events.
> - **Circuit breaker:** stops calling a failing target for a cool-down.

### Check yourself

**1. Which two policies exist for a full queue?**
Block the caller, or drop records.

**2. Why insert a summary line after dropping?**
So whoever reads the log can see that lines are missing and how many.

## 7
### Shutdown: flush on the way out

The process receives a termination signal, a deploy replaces it, or it crashes after an exception. The caption: *"Drain the queue with a deadline at exit, or the last, most useful lines vanish."* The final seconds before a crash are exactly the lines you want: the error and what led to it. With async logging, those lines may still be **sitting in the queue** when the process dies.

### Graceful shutdown

```python
def shutdown(self, timeout=5.0):
    self._stop.set()                           # 1. stop accepting new records
    self._thread.join(timeout)                 # 2. let the writer drain the queue, with a deadline
    if self._thread.is_alive():
        self._report(f"log shutdown timed out, {self._q.qsize()} records lost")
    for sink, _ in self._sinks:
        try:
            sink.flush()
            sink.close()                       # 3. flush and close each sink
        except Exception:
            pass

import atexit, signal
atexit.register(shutdown)                      # normal interpreter exit
signal.signal(signal.SIGTERM, lambda *_: (shutdown(), sys.exit(0)))   # orchestrator stop signal
```

Three important details:

- **A deadline:** if the network sink is hung, `join` without a timeout would make the process **refuse to exit** until the platform kills it. Bound the wait (Kubernetes gives about 30 s between SIGTERM and SIGKILL; leave margin)
- **Order:** stop producers, drain, flush sinks, then close. Never close a sink the writer is still using
- **Idempotent:** calling `shutdown` twice must be harmless

### The writer thread should be a daemon, but not abandoned

The writer is a **daemon thread** so a bug can't keep the program alive forever, but a daemon thread is **killed abruptly** at interpreter exit, taking unflushed data with it. That's why an explicit `shutdown` (via `atexit`) must run first, to drain before the daemon dies.

### Hard crashes

A segmentation fault, `kill -9`, an out-of-memory kill or a power cut gives **no chance** to flush. Mitigations:

- **Flush ERROR+ promptly**: after writing a batch containing ERROR or above, flush immediately instead of waiting for the timer
- **Shorter flush interval** for important levels (or synchronous writes for CRITICAL)
- **Write to a local file with the OS managing the buffer**: the kernel's page cache survives the *process* dying (not the machine), so a process crash after `write` returns doesn't lose the data, but `kill -9` of a process with data still in *your* user-space buffer does
- Python's `faulthandler` can dump the traceback to a file on segfaults
- For unrecoverable-loss tolerance, ship logs via an **external agent** reading the file or stdout, so even if the app dies, the agent has what was written

State the realistic position: *"Async logging can lose the last fraction of a second on a hard crash; I reduce that window for severe levels and accept the rest."*

### Fork and multiprocess pitfalls

If the application **forks** (a pre-fork web server such as Gunicorn), the child inherits the parent's queue but **not its writer thread**, so records pile up with nobody draining them. Start the writer **after** the fork (in each worker), or re-initialise on `os.register_at_fork`.

### The callout: secrets and personal data

*"Secrets and personal data need redaction before the record leaves the process, not in the log store."* Log lines have a way of capturing things nobody intended: a request body with a password, an `Authorization` header with a token, a full card number in an exception message, a customer's phone number. Once written to a log store with many readers, long retention and backups, they are **hard to remove** and a compliance risk (data protection laws, payment card standards).

So **redact in the library, before output**:

```python
SENSITIVE = {"password", "passwd", "token", "authorization", "secret", "api_key", "card_number", "cvv"}

def redact(fields: dict) -> dict:
    out = {}
    for k, v in fields.items():
        if k.lower() in SENSITIVE:
            out[k] = "***"
        elif isinstance(v, dict):
            out[k] = redact(v)                   # nested
        elif isinstance(v, str):
            out[k] = _mask_patterns(v)           # e.g. 16-digit card numbers, bearer tokens
        else:
            out[k] = v
    return out
```

- **By key name** (fields called `password`) catches the obvious
- **By pattern** (a 16-digit number, `Bearer eyJ...`, an email) catches the accidents inside free text
- **Allow-lists beat block-lists** for sensitive paths: log only the fields you list for a request body
- **Mask partially** where useful: card `**** **** **** 4242` keeps the last four for support
- Do it **before the queue or in the formatter**, so redacted text is all that ever reaches sinks and the network
- **Test it:** a unit test that logs a fake password and card number and asserts neither appears in the output

Also: don't log whole objects (`log.info("user", user=user)` may dump the password hash), and keep personal data out of **metric labels** and **filenames**.

### Testing the lifecycle

```python
def test_shutdown_drains_queue():
    sink = ListSink()
    d = AsyncDispatcher([(sink, TextFormatter())])
    for i in range(1000):
        d.submit(make_record(f"line {i}"))
    d.shutdown(timeout=2)
    assert len(sink.lines) == 1000                  # nothing lost on graceful exit

def test_redaction():
    out = format_with_redaction({"password": "hunter2", "note": "card 4111111111111111"})
    assert "hunter2" not in out and "4111111111111111" not in out
```

### A tidy summary of the design

```
get_logger(name) ── Logger: level threshold inherited down the name tree
   │ level check first (cheap when disabled)
   ▼
Record (plain data: level, ts, logger, message, fields, thread, exc_text) + request context
   │ redaction
   ▼
bounded queue (drop low levels first, count drops; per-sink queues for bulkheads)
   ▼
writer thread (batch, format, flush once per batch)
   ├─ Formatter: text / JSON
   └─ Sinks: console, rotating file, network (timeouts, circuit breaker)
shutdown: stop → drain with deadline → flush → close;  atexit + SIGTERM
```

### The whole answer, in one minute

> "A logger has a dotted name, a level threshold inherited down the name tree, and calls take a short message plus structured fields. A disabled level returns before anything is built. An enabled call captures a plain record, level, time, logger, message, fields, thread and the exception as text, with request-scoped context merged in, and redacts sensitive fields. The caller puts it on a bounded queue and returns; one writer thread drains batches, formats each with a text or JSON formatter chosen per sink, and writes to sinks such as console, rotating file and network, with each sink's failures contained. When the queue is full I drop lowest levels first, count the drops and log a summary, rather than let a slow sink stall the service; audit logs can use a synchronous mode. On exit I stop intake, drain with a deadline, flush and close the sinks, and flush severe records promptly so a crash costs as little as possible."

### Reading the diagram

The final diagram shows the whole pipeline: `code`, `Logger(level filter)`, `bounded queue`, `writer`, `Formatter`, `file sink`, `network sink` and the `dropped count`. **Shutdown touches every box after the logger:** the queue must be drained, the writer finished, and the sinks flushed and closed in that order. Say what would be lost if the sinks were closed before the queue was drained.

### What an interviewer will push on

*"What happens to buffered logs when the process exits?"* "On a normal exit or SIGTERM I stop accepting records, let the writer drain the queue with a deadline, flush and close the sinks, so the last lines survive. On a hard crash the unflushed window can be lost, so I flush promptly after severe records."

*"How do you keep secrets out of logs?"* "I redact in the library before records leave the process: by field name such as password and token, by pattern for things like card numbers, and with allow-lists for request bodies. Doing it later in the log store is too late, since the data is already copied and retained."

*"What changes under a pre-fork server?"* "The child doesn't inherit the writer thread, so I start the writer after the fork in each worker, or re-initialise at fork."

> **New words**
> - **Graceful shutdown:** stopping in an orderly way that saves pending work.
> - **Daemon thread:** a background thread that doesn't keep the program alive.
> - **`atexit`:** a hook that runs when the interpreter exits.
> - **SIGTERM / SIGKILL:** a polite stop request and a forced kill.
> - **Redaction:** hiding sensitive values.
> - **Allow-list:** logging only fields explicitly approved.
> - **Pre-fork:** a server model where workers are forked from a parent.

### Check yourself

**1. Why does shutdown use a deadline?**
A hung sink could otherwise keep the process from exiting until it is force-killed.

**2. Why redact before the record leaves the process?**
Once sensitive data reaches the log store it is copied, retained and hard to remove.

**3. What goes wrong with a forked worker and an inherited queue?**
The writer thread isn't copied into the child, so records pile up with nobody draining them.
