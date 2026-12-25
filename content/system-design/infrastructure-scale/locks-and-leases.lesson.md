---
title: Locks that expire
level: staff
minutes: 15
summary: '"Only one at a time" is simple on one computer. Across several it''s one of the easiest ways of destroying data while believing you''re safe.'
outcomes:
  - Explain why a lock with an expiry time alone isn't enough
  - Use a fencing token
  - Decide when you don't need a lock at all
key_points:
  - First ask what happens if two are in it. Is it only a waste, or is something destroyed?
  - A program can fall asleep in the middle of it and doesn't notice that its lock has expired.
  - The protected thing itself has to turn away old numbers. The lock can't do it alone.
  - A conditional write is often enough. Then you don't need a lock at all.
references:
  - {kind: article, title: How to do distributed locking, url: "https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html", source: Martin Kleppmann, minutes: 20, why: "The article that made fencing tokens known. Mandatory reading before anyone puts a lock in Redis."}
  - {kind: article, title: "Is Redlock safe?", url: "https://antirez.com/news/101", source: Salvatore Sanfilippo, minutes: 15, why: "The answer from the inventor of Redis. Read both and form your own opinion, it's an excellent exercise."}
  - {kind: paper, title: The Chubby lock service for loosely-coupled distributed systems, url: "https://static.googleusercontent.com/media/research.google.com/en//archive/chubby-osdi06.pdf", source: Google, minutes: 45, why: "Google's lock service, and how differently from planned people used it."}
interview:
  - q: Why don't you just use a longer timeout?
    level: staff
    a: Because it only makes the mistake rarer and doesn't prevent it. However long the lease is, a process can be stopped for longer, by garbage collection, a moved virtual machine or a hanging disk. In return, after a real crash everybody waits longer. So I choose the length according to how quickly I want to carry on after a crash, and get correctness from a token that the storage checks.
  - q: The protected resource can't check tokens. What now?
    level: staff
    a: Then I put something in front that can. For example, the result is written under a new name, and only the pointer to it is changed conditionally, in a database that can compare. Whoever is too late changes nothing. If that isn't possible either, such as with an external device, I can only reduce the probability, with a long safety interval and by making the action harmless to repeat. And I write down openly that a small risk remains.
---
A key for the storeroom hangs on a hook by the door. Whoever takes it may go in. Whoever's finished hangs it back.

One day, somebody takes the key and falls down the stairs. Nobody ever gets into the storeroom again.

So a rule is introduced: *"The key is valid for 30 minutes. After that, a second one is issued."* Sensible. And now it becomes dangerous.

## The sleeper

:::slides
title: Two in the storeroom
nodes:
  a: server 0,0 A
  b: server 0,3 B
  l: lock 5.2,1.5 Lock service
  s: blob 10.8,1.5 File
frames:
  - title: "A gets the lock"
    text: "\"You've got it for 30 seconds.\" A reads the file and begins to calculate."
    links: ["a ~> l", "l -> a: 30 s"]
  - title: "A falls asleep"
    text: Garbage collection, or the virtual machine is being moved. A stops for 40 seconds. **It doesn't notice.** For A, no time is passing.
    links: ["a ..> l"]
    hot: [a]
  - title: "B gets the lock"
    text: The 30 seconds are over, so B gets it, quite correctly. B changes the file.
    links: ["b ~> l", "l -> b: 30 s", "b ~> s: new version"]
  - title: "A wakes up"
    text: It believes that it still has the lock, and saves its old result. **B's work is gone.** Everybody has kept to the rules.
    links: ["a ~> s: old result"]
    hot: [s]
:::

"Then A should check before writing whether the lock's still valid!" Good idea. But A can fall asleep *between the check and the write* too. Between any two lines of code there may be a minute.

:::quiz
questions:
  - q: "Would it help to make the lease 10 minutes instead of 30 seconds?"
    options: ["Yes, then it's safe", "No, it gets worse", "Only with fast clocks", "It becomes rarer, but not impossible, and after a real crash everybody waits 10 minutes"]
    answer: 4
    why: "Time can't be the guarantee. It's only an estimate of how long something normally takes."
:::

## The number on the ticket

The solution doesn't lie with the lock but with the **file**.

With every lock, the service issues a number that always increases: A gets 33, and B 34. With every write the number is given as well. And the storage remembers the highest it has ever seen.

:::order
prompt: "The same story with numbers. In which order?"
items:
  - "A gets the lock with number 33"
  - "A falls asleep"
  - "B gets the lock with number 34"
  - "B writes with 34, and the storage remembers 34"
  - "A wakes up and writes with 33"
  - "The storage says no, because 33 is less than 34"
why: "A still believes it has the lock. It doesn't matter. The storage knows better. This number is called a fencing token."
:::

You've already seen it in this course: the epoch number after a failover, the term in Raft, the version number in a conditional write. **It's always the same idea.** An outdated boss has an outdated number, and is ignored.

## What's the lock for, actually?

Before you build something, ask one question: *What happens if two are in it at the same time after all?*

:::compare
title: Two very different kinds
tabs:
  - label: Saving effort
    text: |
      "Two are calculating the same preview image." It costs a little electricity, and nothing's broken.

      A simple lock in Redis with an expiry time is **entirely sufficient**.
  - label: Correctness
    text: |
      "Two are writing the same account." Data is destroyed.

      You need tokens that the storage checks, and a lock service with consensus (etcd, ZooKeeper). Or, better, no lock at all.
:::

The famous dispute about Redis locks (both articles are above) turns on precisely this distinction. For the first kind, everybody agrees.

## Better without

:::cards
title: Do you need a lock here?
items:
  - {front: "Sell seat A12", back: "No. `UPDATE … WHERE state = 'free'`. The database is the lock."}
  - {front: "Two people edit the same document", back: "No. A version number: \"I'm changing version 7\"."}
  - {front: "A job shouldn't run twice", back: "Usually not. A uniqueness rule on the run, or work that can be repeated without harm."}
  - {front: "Exactly one process should control a robot arm", back: "Yes. Here there's no database that could compare. So a lease, and the arm's controller checks the number."}
:::

If all the data is in **one** database, you hardly ever need a distributed lock. The database has been able to do that for fifty years.

## A lock service

If you do need one, take one that's built on consensus: three or five machines that agree by majority. If one fails, the locks remain.

They usually work with **sessions**. Your program regularly sends a sign of life. As long as it arrives, you keep your locks. If it stops, everything's released together. And you can have yourself notified when a lock becomes free.

:::sort
prompt: Watching out for the next in line. Good or bad?
buckets: [Good idea, Bad idea]
items:
  - {text: "All 500 waiting ones are notified when the lock becomes free", into: Bad idea, why: "500 rush off, and one gets it. A stampede."}
  - {text: "Each only watches the one in front of it", into: Good idea, why: "When that one's finished, exactly one wakes up. Like in a queue at the baker's."}
  - {text: "If the connection breaks, stop working immediately", into: Good idea, why: "You don't know whether you still have the lock. When in doubt, no."}
:::

Google observed something interesting with its lock service Chubby: people hardly used it for short locks. They used it for *"who's the boss?"* and for *small pieces of important information that everyone should know*. That's still what etcd and ZooKeeper do most of all. A lock that's held for days and not for milliseconds is the healthy use.

:::note
kind: warning
title: The lock everybody needs
text: "If every request has to fetch a lock from the lock service, you've built a bottleneck and a single point of failure in one go. Locks belong to **rare** decisions (who's responsible for this area?), and not to every single operation."
:::

:::think
prompt: |
  An import runs hourly and takes about 20 minutes. A colleague has built a Redis lock with a 60-minute expiry, so that it never runs twice. Last week, the figures were doubled all the same. How could that have happened, and what do you change?
answer: |
  Several ways are possible. The import took longer than 60 minutes that day because there was more data, the lock expired, and the next one started alongside it. Or Redis was restarted and the lock was gone. Or, the most frequent of all: at the end, the first one deleted "the lock" without checking whether it was still its own, and so deleted the second's, whereupon the third started.

  You could now improve the lock: extend it while it's working, and when deleting check whose it is. That makes it rarer. But the figures would still be doubled whenever it fails again.

  So look at the **effect**. Why does a second run double the figures at all? Because it *adds* rows. If each import has a key, "source X, hour 14", and replaces everything for this hour in one transaction, two runs come to the same result as one. Then the lock is only there to save computing time, and for that it's good enough as it is.

  This is the general lesson: don't try to make the lock perfect. Make the work so that it doesn't need a perfect one.
:::
