---
title: Housekeeping with a trolley
level: advanced
minutes: 11
summary: "A hotel with 500 rooms. Housekeeping doesn't look for rubbish. It asks who's still there, and clears the rest. Garbage collection works just like that, and that explains why short-lived objects cost nothing and what a leak is."
outcomes:
  - Know the memory areas of the JVM
  - Explain reachability and generations
  - Recognise and find a leak
  - Avoid unnecessary load
key_points:
  - Whatever's reachable from a root stays. The rest is rubbish.
  - Creating objects is extremely cheap.
  - Most die young. A young collection only pays for the survivors.
  - A leak is something that's still being held although nobody needs it.
  - Reading the base line after collections tells you whether it's leaking.
references:
  - {kind: docs, title: "HotSpot GC Tuning Guide", url: "https://docs.oracle.com/en/java/javase/21/gctuning/", source: Oracle, minutes: 40, why: "Read \"Garbage Collector Implementation\" with the pictures of the generations."}
  - {kind: docs, title: "JVM Anatomy Quarks", url: "https://shipilev.net/jvm/anatomy-quarks/", source: Aleksey Shipilëv, minutes: 20, why: "Number 4 on TLAB allocation shows why `new` is only moving a pointer."}
  - {kind: docs, title: "Troubleshooting Guide: Memory Leaks", url: "https://docs.oracle.com/en/java/javase/21/troubleshoot/", source: Oracle, minutes: 20, why: "What to do when it says OutOfMemoryError."}
interview:
  - q: How does Java know that an object may go?
    level: beginner
    a: "By reachability. The collector starts from the roots, so local variables on the thread stacks, static fields, JNI references, and follows all references. Whatever it doesn't reach is free. It doesn't count references, so circles between two unused objects are no problem."
  - q: How do you find a memory leak?
    level: intermediate
    a: "First, is it one at all: look at the heap after a full or mixed collection over hours. If this base line rises, something's being held. Then a heap dump, better two at an interval, and open them in Eclipse MAT. The dominator tree shows which object holds the most, and the path to the GC root shows who's holding it. Mostly it's a static map without a limit, a listener that's never deregistered or a ThreadLocal in a pool."
---
A hotel, 500 rooms, new guests daily. How does housekeeping find out which rooms can be cleared?

It could look at every towel and think about whether someone still needs it. Much simpler: it asks at **reception** who's still staying. Everything that belongs to nobody may go.

That's **garbage collection**. The reception desk are the **roots**: local variables of running methods, static fields. From there the JVM follows all references. What it reaches lives. The rest is gone, without anyone looking at it.

:::slides
title: Who's still reachable?
nodes:
  r: lock 0,1.4 Roots | stack, static
  a: note 4.6,0 Order
  b: note 9.2,0 Customer
  c: note 4.6,2.8 Old invoice
  d: note 9.2,2.8 Old item
frames:
  - title: "Follow the references"
    text: "Order and customer are reachable. They stay."
    links: ["r ~> a", "a ~> b", "c <-> d"]
    hot: [a, b]
  - title: "An island"
    text: "Invoice and item point to each other, but nobody points to them. Rubbish. Circles aren't a problem."
    links: ["r -> a", "a -> b", "c ..> d", "d ..> c"]
    hot: [c, d]
:::

## Where things live

:::cards
title: The areas
items:
  - {front: "Stack (one per thread)", back: "Local variables and which method is currently running. Is cleared by itself at the end of the method. Too deep: `StackOverflowError`."}
  - {front: "Heap", back: "All objects. `-Xmx` sets the upper limit. Full: `OutOfMemoryError: Java heap space`."}
  - {front: "Metaspace", back: "The classes. Outside the heap."}
  - {front: "The rest", back: "Machine code from the JIT, network buffers, the JVM itself. All this comes on top, important in containers."}
:::

## Most are only passing through

In the hotel, most stay one night, a few live there for months. It's the same with objects: 95% live only for the duration of a request. So you divide the building:

- **Young:** all new arrivals. Cleaned often.
- **Old:** the long-term guests. Rarely.

:::slides
title: A young collection
frames:
  - title: "Young is full"
    text: "Eight objects, two of them are still needed."
    viz:
      - {type: array, title: young, values: [a, b, C, d, e, F, g, h], tones: {2: found, 5: found}}
      - {type: array, title: old, values: [X, Y, ""]}
  - title: "Copy those alive"
    text: "C and F are carried over. Only that costs anything."
    viz:
      - {type: array, title: young, values: [a, b, "", d, e, "", g, h], tones: {0: dim, 1: dim, 3: dim, 4: dim, 6: dim, 7: dim}}
      - {type: array, title: survivors, values: [C, F], tones: {0: found, 1: found}}
      - {type: array, title: old, values: [X, Y, ""]}
  - title: "Young is empty"
    text: "All in one go. The six dead ones were never touched. Whoever survives several times moves to old."
    viz:
      - {type: array, title: young, values: ["", "", "", "", "", "", "", ""]}
      - {type: array, title: survivors, values: [C, F]}
      - {type: array, title: old, values: [X, Y, ""]}
:::

Two things follow from this:

1. `new` is cheap. Since the free space is in one piece, creating means: move a pointer. No searching.
2. Small, short-lived objects are **fine**. Whoever builds a pool of their own to "save" objects makes them long-lived and thus expensive.

:::quiz
questions:
  - q: "A young collection finds 1 million dead objects and 200 alive. What does it take the time for?"
    options: ["For the 200: only they're looked at and copied", "For the million", "For both", "For the old area"]
    answer: 1
    why: "Hence the sentence: you pay for the survivors, not for the rubbish."
  - q: "How can Java have a memory leak at all, if everything's cleared automatically?"
    options: ["It can't", "An object that nobody needs any more but that's still referenced somewhere", "Because of bugs in the JVM", "Only with native code"]
    answer: 2
    why: "The guest left long ago, but reception still has them on the list. Housekeeping can't know."
:::

## The leak

:::compare
title: The usual suspects
tabs:
  - label: The map without an end
    text: |
      `static final Map<String, Session> sessions = new HashMap<>();`, only `put`, never `remove`. In 8 out of 10 cases it's this one, usually it's called "cache".
  - label: The listener
    text: |
      Registered, never deregistered. The publisher holds it for ever, and with it everything the listener knows.
  - label: ThreadLocal in a pool
    text: |
      The thread lives for months, and with it its value. Always `remove()` in the `finally`.
  - label: The huge query
    text: |
      Not a real leak: `findAll()` over 5 million rows. Fits in the test, not in operation.
:::

Whether it's a leak, you see from the **base line**: how much is left after each clean-up?

:::bars
title: Memory after the collection, over one day
unit: MB
caption: "An example. Sawteeth are normal. What counts is whether the lower points rise."
items:
  - {label: "08:00", value: 400}
  - {label: "12:00", value: 620}
  - {label: "16:00", value: 850}
  - {label: "20:00", value: 1080}
:::

230 MB more every 4 hours: with 2 GB of heap, it's over at about noon the next day. If it stays at 400, everything's fine, even if it goes up to 1,900 in between.

:::order
prompt: "Find the leak"
items:
  - "Look at the base line over several hours: does it rise?"
  - "Take a heap dump: `jcmd <pid> GC.heap_dump file.hprof`"
  - "Another one, an hour later"
  - "Open in Eclipse MAT: which class has more?"
  - "Path to the root: who's holding them?"
  - "Repair, and observe the base line again"
why: "Taking the dump stops the JVM for seconds and writes a file as large as the heap. And it contains customer data in plain text. Handle it accordingly."
:::

:::note
kind: tip
title: Always set this
text: "`-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps` and `-XX:+ExitOnOutOfMemoryError`. After an OutOfMemoryError the program's in an unknown state: better secure the evidence, end, and start anew. In a container the path must point to a mounted volume, otherwise the dump's gone together with it."
:::

:::sort
prompt: Does this put a load on memory?
buckets: [Harmless, Worth a look]
items:
  - {text: "A record per request", into: Harmless, why: "Dies young."}
  - {text: "`List<Integer>` with 50 million numbers", into: Worth a look, why: "Around 1 GB instead of 200 MB as `int[]`. And everything lives for long."}
  - {text: "A lambda in a stream", into: Harmless, why: "Tiny or not there at all."}
  - {text: "Reading a 200 MB upload completely into a `byte[]`", into: Worth a look, why: "Ten users at once, and it's 2 GB. Pass it through."}
:::

:::video
youtube_id: Mlbyft_MFYM
title: "Java's Garbage Collection Explained - How It Saves Your Lazy Programmer Butt"
channel: Coding with John
minutes: 9
why: "The basics with humour: stack, heap, reachable, young and old."
:::

:::think
prompt: |
  Your colleague proposes: "GC runs too often. I'll build an object pool for the 40-byte price objects, so that we reuse them instead of creating new ones." What do you say?
answer: |
  With a question first: *What did you measure?* "Often" isn't a problem. Ten young collections a minute of 3 ms each are 30 ms per minute, 0.05%.

  And the pool would probably make it **worse**:

  - The pooled objects live for ever, so they end up in the old area. Short-lived ones cost nothing there, these do: they've got to be followed at every large collection.
  - Handing out and returning needs synchronisation between threads. That costs more than moving a pointer.
  - Whoever forgets to return one has a leak. Whoever returns it twice gives two users the same price object. That's no longer a performance problem but a wrong invoice.

  Pools are right for things that are expensive to **create**: database connections, threads, large buffers. Not for 40 bytes.

  If GC really were a problem (long pauses, more than a few percent of CPU), then in this order:

  1. Is the heap too small? Often it's only that.
  2. **Who** creates so much? A profile with Flight Recorder shows it. Typically one place: a log line that builds a large text and throws it away, or JSON that's parsed twice.
  3. Repair this place.
  4. A different collector. Next lesson.
:::
