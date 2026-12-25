---
title: When everyone waits for everyone
level: advanced
minutes: 12
summary: "Two handcarts in a narrow lane, both polite, both stuck. Which four conditions this needs, how a fixed order prevents it, and how to read a program that hangs."
outcomes:
  - Name the four conditions, and remove one on purpose
  - Introduce a fixed order for locks
  - Tell deadlock, livelock and starvation apart
  - Diagnose a hanging process
key_points:
  - A deadlock needs exclusive use, holding while waiting, no taking away, and a circle.
  - If everyone takes locks in the same order, no circle can form.
  - "Stepping back works too, but with a random pause."
  - A program that hangs and uses no CPU is probably waiting for itself. A thread dump shows where.
  - Databases have the same problem. They cancel one transaction, and you have to repeat it.
references:
  - {kind: paper, title: "Operating Systems: Three Easy Pieces, Common Concurrency Problems", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf", source: Arpaci-Dusseau, minutes: 30, why: "Examines real bugs from MySQL, Apache and Mozilla, and sorts them by kind."}
  - {kind: docs, title: "PostgreSQL: Explicit Locking", url: "https://www.postgresql.org/docs/current/explicit-locking.html", source: PostgreSQL, minutes: 15, why: "The section on deadlocks says exactly what the database does and what it expects of you."}
  - {kind: article, title: "The Deadlock Empire", url: "https://deadlockempire.github.io/", source: Petr Hudeček and Michal Pokorný, minutes: 30, why: "Bring about deadlocks yourself by switching threads cleverly."}
  - {kind: docs, title: "Python: faulthandler", url: "https://docs.python.org/3/library/faulthandler.html", source: Python, minutes: 5, why: "Prints where every thread is at the moment. The first tool when something hangs."}
interview:
  - q: How do you prevent deadlock in a transfer between two accounts?
    level: intermediate
    a: "I always lock the two accounts in the same order, say the smaller account number first, regardless of the direction of the transfer. Then two opposite transfers want the same lock first, one gets it, the other waits holding nothing. No circle is possible. I also have to handle a transfer to the same account, or I'd take the same lock twice. In a database, I do the same with SELECT FOR UPDATE ordered by id."
  - q: Your service hangs in production. What do you do in the first five minutes?
    level: advanced
    a: "First I take a thread dump, before anyone restarts it, because afterwards the evidence is gone. In Java that's jstack, which even names the deadlock, in Go a SIGQUIT, in Python py-spy dump. Then I look at what most of them are waiting for, and who's holding that, and what that one is waiting for. If it's a circle, I have both code places. Then restart. I look at a second instance too, so as to see whether it's heading for the same thing."
---
A narrow lane in an old market in Delhi. Two handcarts meet head-on. Each would gladly make room, **as soon as the other one does**. Both are polite. Both have been standing there for an hour.

Nobody made a mistake. The problem is the combination.

## The same thing in code

```python
def transfer(src, dst, amount):
    with src.lock:
        with dst.lock:
            src.balance -= amount
            dst.balance += amount
```

Looks careful: both accounts are locked. Now Asha pays Bilal, and at the same instant Bilal pays Asha.

:::slides
title: Each holds what the other needs
nodes:
  t1: worker 0,0 Asha → Bilal
  t2: worker 0,3 Bilal → Asha
  a: guardrail 8,0 Lock A
  b: guardrail 8,3 Lock B
frames:
  - title: "The first lock"
    text: "Thread 1 takes A. Thread 2 takes B. Both succeed at once."
    links: ["t1 ~> a: has", "t2 ~> b: has"]
    hot: [a, b]
  - title: "The second"
    text: "Thread 1 wants B, which thread 2 has. Thread 2 wants A, which thread 1 has."
    links: ["t1 -> a: has", "t2 -> b: has", "t1 ..> b: wants", "t2 ..> a"]
    hot: [t1, t2]
  - title: "Silence"
    text: "Both sleep. No error, 0% CPU, no line in the log. **Forever.** And whoever wants account A or B afterwards joins them."
    links: ["t1 ..> b: wants", "t2 ..> a"]
    hot: [t1, t2]
:::

## Four things have to come together

A deadlock needs **all four**. Take away one, and it can't happen:

:::cards
title: Which one do you take away?
items:
  - {front: "Exclusive: only one can have it", back: "Take away: don't share, or make it unchangeable. If nobody needs a lock, nobody hangs."}
  - {front: "Hold and wait: keep the first while you want the second", back: "Take away: get everything at once, or nothing. Or give back the first if the second doesn't work."}
  - {front: "No taking away: nobody can force it from you", back: "Take away: somebody from outside cancels one. That's what databases do."}
  - {front: "Circle: 1 waits for 2, 2 waits for 1", back: "Take away: **a fixed order.** The simplest and the most common."}
:::

## A fixed order

Rule: **always the smaller account number first.** No matter who's paying whom.

```python
def transfer(src, dst, amount):
    if src is dst:
        return
    first, second = sorted((src, dst), key=lambda acc: acc.id)
    with first.lock, second.lock:
        src.balance -= amount
        dst.balance += amount
```

Now both threads want A first. One gets it, the other waits, **and holds nothing while it does**. The circle can't close.

Why is that always true, with a hundred locks too? For a circle, someone would have to hold a larger number and wait for a smaller one. That's exactly what the rule forbids.

:::quiz
questions:
  - q: "Three threads. 1 holds A and wants B. 2 holds B and wants C. 3 holds C and wants nothing more. Is that a deadlock?"
    options: ["Yes, three are involved", "No, it's a queue. 3 finishes, then 2, then 1", "Yes, because 1 and 2 are waiting", "Only with four locks"]
    answer: 2
    why: "Without a circle there's always one who can carry on. It's slow, but it dissolves."
  - q: "Why does `sorted` by `id` and not by balance?"
    options: ["The balance changes, so two threads could arrive at different orders", "Numbers sort faster", "The balance is secret", "Both would work"]
    answer: 1
    why: "The order must be the same for everyone and at any time. So something that never changes."
:::

## If you can't sort

Sometimes you only know which lock you need second once you have the first. Then: try, and if it doesn't work, **give back the first** and start again.

```python
while True:
    with a.lock:
        if b.lock.acquire(timeout=0.05):
            try:
                return do_work(a, b)
            finally:
                b.lock.release()
    time.sleep(random.uniform(0, 0.05))      # random!
```

Without the random pause something funny happens: both step back at the same time, both try again at the same time, both step back … like two people in a corridor who both keep dodging to the same side.

:::compare
title: Three ways of not getting anywhere
tabs:
  - label: Deadlock
    text: |
      All **sleep** and wait for each other. CPU at 0%.

      Remedy: order.
  - label: Livelock
    text: |
      All are **busy**, and nobody gets anywhere. CPU at 100%. The people in the corridor.

      Remedy: chance, and longer and longer pauses.
  - label: Starvation
    text: |
      The others get on, only **one never gets a turn**. For example a writer when there's always some reader in there.

      Remedy: a fair queue. It costs some throughput.
:::

## It hangs. And now?

:::order
prompt: The service no longer responds and the CPU is at 0%.
items:
  - "Don't restart yet"
  - "Print where every thread is (thread dump)"
  - "Find threads that are waiting for a lock, and see who's holding it"
  - "See what the holder is waiting for in turn, until the circle closes"
  - "Restart, and fix the order in both places"
why: "After a restart the evidence is gone, and in three weeks it happens again. In Java `jstack` even says \"Found one Java-level deadlock\". In Python, `py-spy dump` helps without the program having been prepared for it."
:::

## Outside of your program

It exists in larger sizes too:

:::sort
prompt: Can this get stuck forever, or does somebody resolve it?
buckets: [Gets resolved, Can hang]
items:
  - {text: "Two database transactions change rows 1 and 2 in the opposite order", into: Gets resolved, why: "The database finds the circle and cancels one. **You have to repeat it.** And better, always change rows in the same order."}
  - {text: "Service A calls B, B calls A back, and both have full thread pools", into: Can hang, why: "Every thread in A is waiting for B and the other way round. Only time limits save you here."}
  - {text: "A task in a pool with 4 threads waits for the result of another task in the same pool", into: Can hang, why: "If all four are waiting, there's nobody left to do the work. That's a deadlock without a single lock."}
  - {text: "Two processes lock two files in opposite order", into: Can hang, why: "The operating system generally doesn't look for it."}
:::

:::note
kind: insight
title: The best solution is one lock
text: "Before you think up an order for five locks, ask whether **one** is enough. If you never hold two, there's no deadlock. Often one simple lock is fast enough, and you get to go home."
:::

:::video
youtube_id: y7DOHyBTWps
title: "Deadlock - Operating Systems | Simply Explained"
channel: TechPrep
minutes: 5
why: "The four conditions in five minutes, with pictures."
:::

:::think
prompt: |
  A restaurant app: `Table` and `Order` each have a lock. "Move order to another table" locks the order, then both tables. "Close table" locks the table and then all of its orders. Find the danger, and suggest a rule. What would be even simpler?
answer: |
  **The danger:** moving takes order → table. Closing takes table → order. If someone closes table 4 while someone's moving order 17 away from table 4, one holds the order and wants the table, the other holds the table and wants the order. A circle.

  **And a second one:** two moves in opposite directions (4 → 9 and 9 → 4) each hold one table and want the other.

  **Rule:** always **tables before orders**, and within the same kind by number, smaller first. Moving then has to lock both tables first and the order afterwards. There's a snag: which table is the order at? I only know that when I've read it. So: read, lock the tables, **check again** whether it's still at that table, otherwise start over.

  **Even simpler:** one lock for the whole restaurant. Moving and closing take microseconds, and there are 40 tables and 6 waiters. Nobody will ever notice a crowd. With that, no rule, no checking again, no deadlock.

  I'd take the last one, and write next to it why.
:::
