---
title: When timing decides
level: intermediate
minutes: 12
summary: "Two people tap the heart at the same time, and one like is missing. How such mistakes arise, why tests don't find them, and the four ways out."
outcomes:
  - Break a harmless line into its steps
  - Recognise the two shapes, read-change-write and check-then-act
  - Choose between an atomic operation and a lock
  - Avoid races by sharing less
key_points:
  - "`count += 1` is three steps. Between them, anything can happen."
  - Checking and acting must be one step, or what you checked is no longer true.
  - One value alone is protected by an atomic operation. For several that belong together, you need a lock.
  - Tests seldom find races. Tools and thinking do.
  - The safest race is the one for which nothing is shared.
references:
  - {kind: docs, title: "Data Race Detector", url: "https://go.dev/doc/articles/race_detector", source: Go, minutes: 10, why: "A tool that finds races while the program runs, with typical examples."}
  - {kind: docs, title: "threading: Thread-based parallelism", url: "https://docs.python.org/3/library/threading.html", source: Python, minutes: 20, why: "Lock and its relatives in Python."}
  - {kind: article, title: "The Deadlock Empire", url: "https://deadlockempire.github.io/", source: Petr Hudeček and Michal Pokorný, minutes: 30, why: "A game. You're the scheduler and have to break the program by switching at the worst moment."}
  - {kind: article, title: "Introduction to Concurrency", url: "https://www.hellointerview.com/learn/low-level-design/concurrency/intro", source: Hello Interview, minutes: 15, why: "Sorts the typical problems by kind, for interviews."}
interview:
  - q: Your colleague says the dictionary is thread-safe, so the code is too. What do you answer?
    level: intermediate
    a: "Each single operation on it is safe, so it doesn't break. But the code does two in a row, look whether the key is there, then create it. In between, another thread can do the same. Then there are two sessions for one user. The check and the creation have to be one step, either with a lock around both or with an operation that does that in one go, such as setdefault or computeIfAbsent."
  - q: How do you find a race that happens once a week in production?
    level: advanced
    a: "Not by trying it out. First I look for which data can be changed by several threads, and check for each place what protects it. In Go I run the tests with the race detector, in Java there are similar tools, and they report unprotected accesses even if nothing goes wrong. To confirm it, I put a short sleep between reading and writing, then it turns up straight away. After the fix, the same test stays quiet."
---
A video has 7 likes. Anjali and Bharat tap the heart at almost the same moment. Afterwards it should say 9.

Usually it does. **Sometimes it says 8.** No error message, nothing in the log. One like is simply gone.

## Three steps that look like one

`count = count + 1` is one line. The computer does three things: **read, add, write.**

:::slides
title: How a like disappears
nodes:
  a: user 0,0 Anjali
  b: user 0,3 Bharat
  c: db 7,1.5 count
frames:
  - title: "Anjali reads"
    text: "count is 7. Anjali's thread remembers 7."
    links: ["c ~> a: 7"]
    hot: [a]
  - title: "Bharat reads"
    text: "Before Anjali has written anything, it's Bharat's turn. count is still 7."
    links: ["c ~> b: 7"]
    hot: [b]
  - title: "Anjali writes"
    text: "7 + 1 = 8. Right."
    links: ["a ~> c: 8"]
    hot: [c]
  - title: "Bharat writes"
    text: "7 + 1 = 8. **Also right, only out of date.** Anjali's like has been overwritten."
    links: ["b ~> c: 8"]
    hot: [c]
:::

This is a **race condition**: the result depends on who happens to be faster.

It takes three things: shared data, at least one who writes, and nothing that creates an order. **If you remove one of the three, there's no race.** All the solutions below do exactly that.

## Why doesn't the test find it?

The dangerous moment between reading and writing lasts perhaps 3 nanoseconds. On your laptop, with two threads and a thousand taps, you may never hit it.

In production there are 5,000 taps a second on 64 cores, day and night. **What happens one time in ten million happens there every half hour.**

:::note
kind: tip
title: Make the gap wide
text: "If you suspect a race, put a `sleep(0.01)` between reading and writing in a test. If the suspicion is right, it now goes wrong nearly every time. Then fix it, and the test stays green even with the sleep."
:::

## The second shape: check, then act

```python
def get_session(user_id):
    if user_id not in sessions:                 # check
        sessions[user_id] = create_session()    # act
    return sessions[user_id]
```

Every single access to the dictionary is safe. Still, two threads can find that the session is missing at the same time, and **both create one**. Whoever writes last wins, and the other one holds a session that no longer exists anywhere.

You know this shape from everyday life: "There's still one seat free!", and when you get there, somebody's sitting on it.

:::sort
prompt: Is there a race here if several threads run it?
buckets: [Race, Safe]
items:
  - {text: "if balance >= 500: balance -= 500", into: Race, why: "Two withdrawals both see 800. Afterwards there's −200."}
  - {text: "Each thread adds up its own list and returns the sum", into: Safe, why: "Nothing's shared."}
  - {text: "if not file.exists(): file.create()", into: Race, why: "Someone else can create it in between. Better to create it with \"only if it doesn't exist\", in one step."}
  - {text: "All of them read a configuration that was loaded at the start", into: Safe, why: "Nobody writes."}
  - {text: "One thread writes the progress, another displays it", into: Race, why: "One writer is enough. The other may see old or half-finished things."}
:::

## Four ways out

:::compare
title: Close the gap
tabs:
  - label: One indivisible step
    text: |
      Processors can do "read, add, write" **as one**. This is called *atomic*:

      `likes.Add(1)` in Go · `counter.incrementAndGet()` in Java

      Perfect for a single number or a switch. In databases it's `UPDATE … SET likes = likes + 1`.
  - label: A lock
    text: |
      ```python
      with lock:
          if balance >= 500:
              balance -= 500
      ```
      Only one at a time is in this block. Necessary when **several values** belong together, or when there's a check beforehand.
  - label: Don't share
    text: |
      Each thread counts for itself, and at the end you add up. Or all changes go into a queue, and **one** thread works through them.

      No lock, no race, and usually faster.
  - label: Don't change
    text: |
      Anything that never changes can be read by any number of threads. For a new version, build a new object and swap the reference.
:::

When is atomic not enough? If there's a rule across several values. **"Free + booked = 200 always holds."** Two atomic steps, `free −1` and `booked +1`, have a moment in between when it's 199. Whoever looks right then sees nonsense. A lock covers both, and **reading needs it too**.

:::quiz
questions:
  - q: "A transfer moves ₹500 from A to B. Both balances are atomic numbers. What can someone see who's adding up both at the same time?"
    options: ["Always the right total", "An error message", "A negative total", "A total that's ₹500 too low, because the money has left A and hasn't arrived at B yet"]
    answer: 4
    why: "Each step is atomic by itself, but the two together aren't. This needs a lock around the transfer **and** around the adding up."
  - q: "What should you ask first when you find a race?"
    options: ["Which kind of lock is the fastest?", "How many threads are there?", "Does this data have to be shared at all?", "Can I put in a sleep?"]
    answer: 3
    why: "Every lock is a promise that everyone has to keep who ever touches this code. What isn't shared needs none."
:::

:::order
prompt: "You take over code with threads and want to know whether it's safe. How do you go about it?"
items:
  - "List which data more than one thread can reach"
  - "Cross out what's never changed after the start"
  - "For the rest, write down what protects it"
  - "Check that every access really uses this protection, reading too"
  - "Look for places where something's checked first and used afterwards"
why: "This takes an hour with pen and paper and finds more than a week of testing. If nobody can answer step 3 for some data, you've found the bug."
:::

:::video
youtube_id: bhpzTWtee2A
title: "The Weirdest Bug in Programming - Race Conditions"
channel: Core Dumped
minutes: 18
why: "Shows with animations what happens in the processor when two threads count."
:::

:::think
prompt: |
  A cinema sells seats online. Code: `if seat.is_free(): charge(card); seat.book(user)`. Charging takes 2 seconds. What goes wrong, and why isn't "a lock around everything" a good solution?
answer: |
  **What goes wrong:** the gap between checking and booking is two seconds long, not nanoseconds. Anyone who chooses the same seat in this time also sees "free". Two people pay for one seat.

  **A lock around everything** would be right and terrible: while one person's card is being charged, nobody else can buy anything. With 2 seconds per purchase, that's 30 a minute for the entire cinema. And a lock in memory doesn't help once there's a second server.

  **Better: make it into two short steps with a new state in between.**

  1. *Reserve:* `UPDATE seats SET held_by = me, held_until = now + 5 min WHERE id = 7F AND (free OR held_until < now)`. Milliseconds, atomic. 0 rows changed? "Sorry, just taken", **before** the money.
  2. Charge the card. Takes as long as it takes, and blocks nobody.
  3. *Book*, if the reservation is still mine. Otherwise refund.

  That's the general trick against long gaps: don't hold a lock, but **write down** that something is under way, with an expiry date in case nobody comes back.
:::
