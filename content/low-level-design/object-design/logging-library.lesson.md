---
title: "Exercise: a logging library"
level: advanced
minutes: 13
summary: "log.info(\"...\") looks like the most boring line in the program. Behind it: records, destinations, a queue, and the question of what matters more, the program or its diary."
outcomes:
  - Separate a log entry from its presentation
  - Make switched-off levels practically free
  - Move writing away from the request, and bound the queue
  - Decide what's dropped when overloaded, and bring the last lines to safety
key_points:
  - The call creates a record. How it looks and where it goes is decided later.
  - Check the level first, before anything is built.
  - A slow destination must never slow down the program.
  - When the queue is full, something has to give. Drop the unimportant first, and count it.
  - On stopping, empty the queue, with a time limit.
references:
  - {kind: docs, title: "Python: Logging HOWTO", url: "https://docs.python.org/3/howto/logging.html", source: Python, minutes: 25, why: "Logger, handler, formatter. The same division in a library you use every day."}
  - {kind: docs, title: "Python: Logging Cookbook", url: "https://docs.python.org/3/howto/logging-cookbook.html", source: Python, minutes: 30, why: "Contains the recipe with QueueHandler, for writing from another thread."}
  - {kind: docs, title: "Log4j: Asynchronous loggers", url: "https://logging.apache.org/log4j/2.x/manual/async.html", source: Apache, minutes: 15, why: "Honest about what asynchronous logging gains, and what you can lose."}
  - {kind: docs, title: "structlog", url: "https://www.structlog.org/en/stable/", source: Hynek Schlawack, minutes: 10, why: "Entries as data with fields, and no longer as sentences."}
  - {kind: article, title: "The Twelve-Factor App: Logs", url: "https://12factor.net/logs", source: Adam Wiggins, minutes: 3, why: "The view that a program should only write to its output, and somebody else takes care of the rest."}
interview:
  - q: Why not simply write to the file in each call?
    level: intermediate
    a: "Because writing is usually fast and sometimes very slow, when the disk is busy or the destination is a network. Then every request waits for the slowest log line, and an outage of the log server becomes an outage of the shop. So the call puts the record into a bounded queue in memory, and a thread of its own writes. The price is that lines in the queue get lost in a hard crash. For audit logs, where that's not allowed, I write synchronously."
  - q: A customer's password turned up in your logs. How do you prevent that in the library?
    level: advanced
    a: "At several points. Since records are data with named fields, a step before output can blank certain names, such as password, token or card number, for all destinations at once. In addition, a type of its own for secrets, whose text representation is just stars. That also helps when someone logs a whole object. Pattern matching on the text is only the last net. And what's already in there has to be deleted, and the password changed."
---
At a hospital reception in Chennai there's a diary. "09:12 ambulance arrived." "09:40 complaint about the lift."

It's useful for two reasons: when something has gone wrong, you can look it up. And **the person writing mustn't be so busy with it that nobody looks after the patients.**

The second one is the hard part of this exercise.

## Data first, text later

```python
log.info("order placed", order_id=4711, amount=1500)
```

The obvious thing would be to turn that into a sentence straight away and write it. But who reads it? You in the terminal want a readable line. The search system wants JSON. **The same event, two presentations.** So the call creates only a record:

```python
@dataclass(frozen=True)
class Record:
    time: float
    level: int
    logger: str
    message: str
    fields: dict
```

:::slides
title: The path of one line
nodes:
  c: service 0,1.5 Your code
  l: gateway 4.4,1.5 Logger | level OK?
  q: queue 8.8,1.5 Queue
  w: worker 13.2,1.5 Writer
  f: doc 17.8,0 File | JSON
  t: panel 17.8,3 Terminal | text
frames:
  - title: "The call"
    text: "Is the level switched on? If not, it's over here, after a few nanoseconds."
    links: ["c ~> l"]
    hot: [l]
  - title: "Put it down"
    text: "Build the record, into the queue, back. **Your code carries on**, after about a microsecond."
    links: ["c -> l", "l ~> q"]
    hot: [q]
  - title: "Write"
    text: "A thread of its own takes many at once and gives them to every destination. Each has its own format and its own minimum level."
    links: ["q ~> w", "w ~> f", "w ~> t"]
    hot: [w]
:::

## Switched off must cost nothing

`DEBUG` is switched off in production. But this line builds the sentence **anyway**:

```python
log.debug(f"cart: {expensive_dump(cart)}")      # expensive_dump runs every time
```

Python evaluates the argument before `debug` can even ask whether anyone's interested. In a loop, this can cost more than the actual work.

```python
log.debug("cart", cart_id=cart.id)              # only a reference, no text
if log.enabled(DEBUG):                          # for really expensive things
    log.debug("cart", dump=expensive_dump(cart))
```

:::quiz
questions:
  - q: "Why does the library take fields instead of a finished sentence?"
    options: ["It looks more modern", "Sentences take up more memory", "Because JSON demands it", "You can search for order_id=4711 without taking sentences apart, and blank fields such as password"]
    answer: 4
    why: "\"Order 4711 for ₹1,500 placed\" reads nicely, until somebody rewrites the sentence and all searches come up empty."
  - q: "Which level does 'card declined by the bank' belong to?"
    options: ["ERROR, something failed", "DEBUG", "CRITICAL", "INFO, for the shop it's everyday life and nobody has to do anything"]
    answer: 4
    why: "ERROR should mean \"somebody ought to look at this\". If ordinary events are in there, people stop looking."
:::

## Destinations and formats

Each destination has one method: `write(text)`. Each format has one: `format(record) → text`. They're combined freely:

```python
log = Logger("shop", level=INFO, sinks=[
    Sink(Console(),               TextFormat(), level=INFO),
    Sink(RotatingFile("app.log"), JsonFormat(), level=DEBUG),
    Sink(AlertChannel(),          TextFormat(), level=ERROR),
])
```

And if one of them raises an error? The disk is full. **Then a log line must not bring down the order.** Catch it per destination, count it, carry on. Report it to standard error, but at most once a minute, or it creates the next flood.

:::sort
prompt: What does the library do in these cases?
buckets: [Swallow and count, Pass it on]
items:
  - {text: "Disk full while writing", into: Swallow and count, why: "The program matters more than its diary."}
  - {text: "The format can't turn a field into JSON", into: Swallow and count, why: "Take str(value) in place of it, and mark it."}
  - {text: "Unknown level in the configuration at startup", into: Pass it on, why: "It should be noticed straight away, not only when lines are missing."}
  - {text: "The log server is unreachable", into: Swallow and count, why: "Otherwise its outage becomes the shop's outage."}
:::

## The queue is full

At 1,000 lines a second and a writer that manages 5,000, the queue is empty. Then the database fails. Every request logs an error with 40 lines of detail. 30,000 lines a second.

If the queue has no limit, the memory grows until the program dies. **In the exact minute in which you needed it most.**

:::compare
title: Something has to give
tabs:
  - label: Wait
    text: |
      The call blocks until there's room. No line is lost.

      But then the shop waits for its diary. For an audit log (who opened which patient file?) that's right.
  - label: Drop
    text: |
      The line is lost, the program goes on.

      The right thing for normal logs. But **count it**, and write: "1,204 lines dropped". A silent gap leads you astray.
  - label: Drop cleverly
    text: |
      From 80% full, no more DEBUG and INFO. Errors go through until the end.

      In addition for repeats: the same line for the thousandth time becomes "… repeated 999 times".
:::

```python
def submit(self, record):
    if record.level < WARNING and self._q.qsize() > self._soft_limit:
        self._dropped += 1
        return
    try:
        self._q.put_nowait(record)
    except queue.Full:
        self._dropped += 1
```

## The last lines

A new version is deployed, the old program is supposed to stop. In the queue: 300 lines. **Often exactly the ones that explain why it had to stop.**

:::order
prompt: Stopping cleanly
items:
  - "Accept nothing new"
  - "Put an end marker in the queue"
  - "The writer works through what's in front of the marker"
  - "Wait for it, at most 5 seconds"
  - "Flush the files to disk and close them"
why: "The time limit is needed because the log server may be the very thing that's hanging. Without it, the program never stops, and the platform kills it the hard way."
:::

:::note
kind: warning
title: What no queue can save
text: "In a hard crash (out of memory, power gone), whatever is only in memory is lost. If that's not acceptable, write errors directly and only the rest through the queue. That's why many programs let ERROR lines go to standard error immediately in addition."
:::

## One line isn't enough

A request goes through five services, and each one logs. Which lines belong together? Set a **trace ID** at the entrance, and the library writes it into every line without anyone having to think about it. In Python with `contextvars`, which also works with async.

:::cards
title: Follow-ups in an interview
items:
  - {front: "Make a file rotate at 100 MB", back: "A matter for the file destination. Because only one thread writes, there's no race when renaming."}
  - {front: "Change the level while it's running", back: "One variable that's read with every call. The most useful feature at 3 in the morning. Best with an expiry, so nobody forgets DEBUG."}
  - {front: "Blank out passwords", back: "A step between record and formats. Once for all destinations."}
  - {front: "Two processes, one file", back: "Better not. Each writes to its own output, and a collector joins them."}
:::

:::video
youtube_id: hOzH7ecc8vg
title: "Logger System LLD in Java | UML, Concurrency & Design Patterns Explained"
channel: Shubh Patel
minutes: 26
why: "Builds a similar library in Java. Compare what it does when the queue is full."
:::

:::think
prompt: |
  In your company every team writes to the console, and a program on each machine collects that. One team complains: "Since yesterday our service has been slow, and we changed nothing but added more logs." How can that be, although the console is so simple? What do you suggest?
answer: |
  **The console isn't free.** Standard output is a pipe to the collector. A pipe has a small buffer (often 64 KB). If the collector can't keep up, the buffer fills up, and then **every `print` waits**. The service is now as slow as the collector. And with one lock around the output, all threads queue for it.

  **Check:** look at where the threads are standing (a stack dump). If most are in `write`, that's it. And measure how many lines a second there are now.

  **Suggest, in this order:**

  1. **Fewer lines.** What was added yesterday? Often one line per element in a loop. One summary per request says more.
  2. **Queue in between**, bounded, dropping DEBUG and INFO when full, with a counter. Then the collector can never slow the service down again.
  3. Look at the collector: does it have enough CPU, and is the log server behind it slow?

  First 1, because that also saves money. But 2 should be **the default for all teams**, otherwise the next team will make the same discovery.
:::
