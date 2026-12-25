---
title: Without a lock
level: staff
minutes: 12
summary: "Look, calculate, and at the end check whether anyone was faster. The idea behind compare-and-swap, why losing is no problem, and why you should still nearly always take the finished thing."
outcomes:
  - Explain compare-and-swap and its retry loop
  - Recognise the ABA problem and solve it with a version
  - Transfer the same idea to databases and APIs
  - Give reasons for when a lock is the better choice
key_points:
  - Compare-and-swap writes only if the old value is still there.
  - Whoever loses reads again and retries. Nobody holds anything up.
  - The same value doesn't mean that nothing happened in between. A version number shows it.
  - Under heavy competition, most of the work is wasted. Then split up.
  - It protects one single memory cell. For a rule across several, you need a lock.
references:
  - {kind: article, title: "An Introduction to Lock-Free Programming", url: "https://preshing.com/20120612/an-introduction-to-lock-free-programming/", source: Jeff Preshing, minutes: 15, why: "The clearest introduction, including what \"lock-free\" really means."}
  - {kind: docs, title: "LongAdder", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/atomic/LongAdder.html", source: Oracle, minutes: 4, why: "A counter that splits up under competition. Two paragraphs that explain when it's better."}
  - {kind: docs, title: "java.util.concurrent", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/package-summary.html", source: Oracle, minutes: 15, why: "The finished building blocks that you should reach for."}
  - {kind: docs, title: "The Go Memory Model", url: "https://go.dev/ref/mem", source: Go, minutes: 20, why: "Recommends channels and locks before atomics, and gives reasons."}
interview:
  - q: What does lock-free guarantee, and what doesn't it?
    level: staff
    a: "It guarantees that at least one thread always gets on, whatever the others do. If one is paused in the middle, it holds nobody up. It doesn't guarantee that my thread gets on. That one can lose again and again, although that's rare. If every thread has to finish in a bounded number of steps, that's called wait-free, and is considerably harder. And it doesn't guarantee that it's faster than a lock."
  - q: Where have you used compare-and-swap without calling it that?
    level: advanced
    a: "In databases. Update set version equals 8 where id is 5 and version is 7. If zero rows are changed, somebody else was faster, and I read again. That's exactly the same thing, only larger. HTTP has it too, with ETag and If-Match. It's suitable when conflicts are rare. If two people constantly change the same row, a lock is better, because otherwise most of the work is thrown away."
---
A small clinic in Jaipur with one wall calendar.

**Careful:** there's one pen on a hook. Whoever wants to book takes the pen, looks, thinks, writes, hangs it back. Everyone else waits, even if they want a completely different day.

**Confident:** everyone has a pen. You look: 10:30 is free. You work out what you want to write. And **in the moment of writing, you check: is 10:30 still free?** If yes, done. If not, look again.

The second is the idea of this lesson. Nobody ever waits for someone who's just thinking.

## Compare and swap

Processors have one instruction for this, **CAS** (*compare-and-swap*):

> "If there's still **7** here, write **8**. Otherwise do nothing. Tell me which it was."

One indivisible step. From that you can build a counter:

```java
int old, next;
do {
    old  = count.get();
    next = old + 1;
} while (!count.compareAndSet(old, next));      // lost? once more
```

:::slides
title: Losing isn't a problem
nodes:
  a: worker 0,0 Thread 1
  b: worker 0,3 Thread 2
  c: db 7,1.5 count
frames:
  - title: "Both read 10"
    text: "Both calculate 11. Nobody has locked anything."
    links: ["c ~> a: 10", "c ~> b: 10"]
    hot: [a, b]
  - title: "Thread 1 swaps"
    text: "\"If 10, then 11.\" There's a 10. **It works.**"
    links: ["a ~> c: 10 → 11 ✓"]
    hot: [c]
  - title: "Thread 2 swaps"
    text: "\"If 10, then 11.\" But there's an 11. **Refused.** Nothing's been overwritten, so nothing's been lost."
    links: ["b ..> c: 10 → 11 ✗"]
    hot: [b]
  - title: "Once more"
    text: "Thread 2 reads 11, calculates 12, swaps. It works."
    links: ["b ~> c: 11 → 12 ✓"]
    hot: [c]
:::

Remember the race with the likes? There, thread 2 blindly overwrote. Here it **notices**. That's the entire difference.

And if thread 1 is put to sleep in the middle by the operating system? With a lock, everyone would wait for it. Here it simply isn't holding anything. That's called **lock-free**: *someone* always gets on. Not necessarily you.

:::quiz
questions:
  - q: "Ten threads try a CAS on the same cell at the same time. How many succeed in the first round?"
    options: ["All ten", "None", "Half", "Exactly one"]
    answer: 4
    why: "The first changes the value, and with that the other nine have the wrong old value. They retry. With a lot of competition, a lot of work goes to waste like this."
:::

## Same value, different world

You're looking at the calendar: next to 10:30 it says "free". You go to fetch a pen. In the meantime **someone books 10:30, and cancels again**. You come back: "free". Everything as before?

For the calendar, yes. But sometimes something important has happened in between, and the value doesn't show it. This is called **ABA**: it was A, then B, then A again.

:::diagram
title: "The trap with a stack: A comes back, but B is gone"
nodes:
  t1: worker 0,0 Thread 1 | sees A, next is B
  t2: worker 0,2.8 Thread 2 | takes A, takes B, puts A back
  h: db 6.4,1.4 Top = A
  r: guardrail 12.4,1.4 Top → B? | B no longer exists
links: ["t1 -> h: if A, then B", "t2 -> h: meanwhile", "h -> r: CAS succeeds!"]
hot: [r]
caption: "Thread 1 checks \"still A?\", gets a yes, and sets the top to B. But B was given back long ago."
:::

The solution is simple: **count along.** Not just "A" but "A, version 7". After taking off and putting back it's "A, version 9", and the swap fails.

In languages with garbage collection (Java, Go, Python), the bad version with reused memory hardly ever arises. In C and C++ it's a classic.

## You've known this for a long time

The same idea with a version number is everywhere, usually under the name **optimistic locking**:

:::compare
title: CAS in a different size
tabs:
  - label: Database
    text: |
      ```sql
      UPDATE articles SET text = '…', version = 8
      WHERE id = 5 AND version = 7;
      ```
      0 rows changed? Somebody was faster. Read again, show, ask.
  - label: HTTP
    text: |
      `If-Match: "v7"` when saving. If the server already has v8, it answers `412 Precondition Failed`.

      That way, two tabs don't overwrite each other.
  - label: Git
    text: |
      `git push` is refused if somebody has pushed in the meantime. Fetch, merge, once more.

      **The same loop, with a human as the processor.**
:::

It pays off when conflicts are **rare**. If ten people are constantly changing the same row, nine always throw their work away. Then a lock is more honest.

## When everyone wants the same number

A counter that 64 cores constantly increase. No lock, and yet it's slow: the memory cell travels from core to core, and nearly every CAS loses.

So split it up, as with locks: 64 small counters, each adds to its own, and whoever wants to know the total adds them up. Java's `LongAdder` does this. The price: the sum is only roughly right while others are counting. For statistics it doesn't matter, for a sequence number it does.

:::sort
prompt: What do you take?
buckets: [Atomic operation, Finished structure, Lock]
items:
  - {text: "Count hits in a cache", into: Atomic operation, why: "One number. LongAdder if there's a lot going on."}
  - {text: "A table shared by many threads", into: Finished structure, why: "ConcurrentHashMap or sync.Map. Written and tested over years by specialists."}
  - {text: "Take money from A and give it to B", into: Lock, why: "Two values, one rule. CAS only protects one cell."}
  - {text: "A switch 'please stop'", into: Atomic operation, why: "One value, set once."}
  - {text: "A queue between threads", into: Finished structure, why: "Please never write it yourself."}
:::

## Why not everything like this?

:::cards
title: Three reasons for the good old lock
items:
  - {front: "Only one cell", back: "\"Free + booked = 200\" can't be kept with one CAS. There's a trick, pack both into **one** object and swap the reference. Good for small states."}
  - {front: "It's incredibly hard to get right", back: "Errors turn up once in a billion runs, and only on ARM processors. Even published algorithms had bugs that were found only years later."}
  - {front: "Often it isn't even faster", back: "A free lock costs about 20 ns, and inside there's one CAS as well. The gain only comes under certain kinds of competition. **Measure.**"}
:::

:::note
kind: insight
title: The best answer in an interview
text: "\"I'd use a mutex here and measure.\" If you're then asked how it could work without, you explain the CAS loop. That shows both, that you know the tool **and** that you know when not to use it."
:::

:::video
youtube_id: EDdq_dva6Mo
title: "Compare and Swap Operation - Computerphile"
channel: Computerphile
minutes: 19
why: "Explained at leisure on paper, from the counter that miscounts to the loop."
:::

:::think
prompt: |
  A wiki uses version numbers when saving (`WHERE version = 7`). Users complain: "I wrote for 20 minutes, pressed save, and got 'Conflict, please reload'. Everything gone." Is optimistic locking wrong here? What do you change?
answer: |
  **The method is right, the way it treats the loser is wrong.** In the CAS loop, losing costs a nanosecond: read again, calculate again. Here "calculate again" means 20 minutes of human work.

  **Straight away:** never throw anything away. On a conflict, show the text entered beside the new version and highlight the differences. And save drafts in the browser continuously.

  **Then: fewer false conflicts.** If one person changed section 2 and the other section 5, it's not a real conflict. So merge automatically as Git does, and only ask about overlaps. Or give each section its own version, in effect splitting up the lock.

  **Then: warn early.** "Asha has been editing this page for 5 minutes." No lock, just a hint, and most people wait or talk to each other.

  **A real lock** ("only one may edit") would be worse: someone opens the page, goes to lunch, and nobody can get in.

  And if it happens all the time on the same page, optimism is simply the wrong assumption there. Then you need simultaneous editing, as in a shared document. That's a completely different and much bigger design.
:::
