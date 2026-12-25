---
title: One waiter for ten thousand guests
level: advanced
minutes: 13
summary: A thread per connection is simple, up to a certain number. After that, one that only goes where something's ready is better. That's how nginx, Redis and Node.js work.
outcomes:
  - Compare blocking, non-blocking and asynchronous input and output
  - Explain what epoll does and why it scales
  - Recognise what blocks an event loop
key_points:
  - Most connections are idle. Threads that wait for them cost memory for nothing.
  - With epoll, the kernel reports only those where something's happening.
  - In the loop nobody may dawdle. One slow step holds up everyone.
  - Files can't take part in epoll. io_uring closes this gap.
references:
  - {kind: article, title: "Async IO on Linux: select, poll, and epoll", url: "https://jvns.ca/blog/2017/06/03/async-io-on-linux--select--poll--and-epoll/", source: Julia Evans, minutes: 9, why: "The three generations, explained by someone who's just learning it themselves."}
  - {kind: docs, title: epoll(7), url: "https://man7.org/linux/man-pages/man7/epoll.7.html", source: Linux man-pages, minutes: 11, why: "The manual page, with example code and the difference between level-triggered and edge-triggered."}
  - {kind: video, title: "All About Epoll - Scalable I/O Syscalls in Linux!", url: "https://www.youtube.com/watch?v=WuwUk7Mk80E", source: hoff._world, minutes: 19, why: "From select to epoll, with code."}
  - {kind: video, title: The Design and Evolution of io_uring, url: "https://www.youtube.com/watch?v=y4cb39pBp0I", source: TigerBeetle, minutes: 42, why: "By Jens Axboe, its author."}
interview:
  - q: Why can nginx serve ten thousand connections with a few processes?
    level: intermediate
    a: Because it doesn't tie up a thread per connection. Each worker has an event loop. It gives the kernel a list of all its connections through epoll and is told which are ready. It serves those briefly and goes back to waiting. Idle connections only cost a little memory.
  - q: A Node.js service gets slow on all endpoints as soon as somebody calls one certain report. Why?
    level: advanced
    a: The report computes for a long time in the main thread, for instance serialising a huge JSON. While it's doing that, the event loop is at a standstill, and nobody else gets a turn. I'd confirm it by measuring event loop delay, and then move the work to a worker thread or another process, or break it into pieces.
---
A restaurant with one waiter per table. The waiter stands there while the guests read the menu, chew, and argue. With ten tables, that's elegant. With a thousand, there are more waiters than guests.

In a normal restaurant **one** serves twenty tables. They only go where a hand goes up. That's an event loop.

## One thread per connection

```python
while True:
    conn, _ = server.accept()
    Thread(target=handle, args=(conn,)).start()   # in it: conn.recv() waits
```

`recv` **blocks**: the thread sleeps until something arrives. That's simple to write and simple to read, and entirely right for some hundreds of connections.

With ten thousand, you have ten thousand threads, of which 9,950 are asleep. Each needs its own stack, and the kernel has to manage them all. In 1999 someone wrote this up as the "C10K problem". Today single computers manage a million connections, and this lesson is about the reason.

## Asking the kernel

:::slides
title: The event loop
nodes:
  k: gateway 0,1.6 epoll | 10,000 connections
  l: service 5,1.6 Loop | one thread
  a: worker 10,0 Connection 17
  b: worker 10,1.6 Connection 402
  c: worker 10,3.2 Connection 8,113
frames:
  - title: Register
    text: "Once per connection: \"Let me know when something arrives here.\" Then sleep, with one single call for all of them."
    links: ["l ~> k: 10,000 times once"]
    hot: [k]
  - title: Two hands go up
    text: "The kernel wakes the loop and hands over a list of **two** entries, and not ten thousand. That's the decisive point."
    links: ["k ~> l: 17 and 402"]
    hot: [l]
  - title: Serve briefly
    text: "Read what's there, work out an answer, send it. A fraction of a millisecond each. Then back to asking."
    links: ["l ~> a", "l ~> b"]
  - title: One dawdles
    text: "Connection 402 wants a report that takes 2 seconds to compute. In the meantime 8,113 raises its hand. Nobody sees it. Nor the other 9,997."
    links: ["l -> b: 2 s", "c ..> l: hello?"]
    hot: [b]
:::

The older `select` and `poll` could do this too, but you had to hand over the **whole list** each time, and the kernel went through all of it. With `epoll` it remembers the list. The work depends on how many are **active**, and not on how many there are. On macOS and BSD it's called `kqueue`.

That's the basis of nginx, Redis, HAProxy, Node.js, Python's asyncio, and Go too. In Go you don't notice: you write as if it were blocking, and the runtime puts the goroutine to sleep and uses epoll underneath.

## Don't dawdle

The biggest rule, and the source of most trouble: **in the loop, nobody may take long.**

:::sort
prompt: May that happen in the event loop?
buckets: ["Yes", "No, move it out"]
items:
  - {text: "await db.fetch(...)", into: "Yes", why: "While it's waiting, others get their turn."}
  - {text: "time.sleep(1) in an async function", into: "No, move it out", why: "Everything stands still. await asyncio.sleep(1) is right."}
  - {text: "Parsing 50 MB of JSON", into: "No, move it out", why: "Pure computing for perhaps half a second."}
  - {text: "Hashing a password with argon2", into: "No, move it out", why: "It's slow on purpose. Use a thread or process."}
  - {text: "Reading a header with 200 bytes", into: "Yes", why: "Microseconds."}
  - {text: "requests.get(...) in an async function", into: "No, move it out", why: "This library blocks. Take httpx or aiohttp with await."}
:::

How do you notice? The symptom is odd: **all** the requests become slow, even the simplest ones, and the CPU's at exactly one core. Measure how late the loop is: set a timer for 100 ms, and see when it really comes. Python's `asyncio` reports slow steps in debug mode, and Node has `monitorEventLoopDelay`.

:::compare
tabs:
  - label: Threads
    text: |
      Simple code. A slow request only disturbs itself. The kernel shares things out fairly.

      Memory per connection, switches, and locks for shared data.

      **For:** some hundreds at the same time, and mixed work.
  - label: Event loop
    text: |
      Very many connections, little memory, hardly any locks.

      One slow step holds everyone up. `async` spreads through the entire code.

      **For:** proxies, chats, gateways, many APIs behind it.
  - label: Lightweight threads
    text: |
      Written like threads, running like a loop: goroutines, Java's virtual threads (since 21), Erlang.

      The best of both, if your language has it.
:::

## And files?

`epoll` doesn't work with ordinary files. For it, they're "always ready", even if the disk needs another 10 ms. That's why event loops secretly have a small **pool of threads** for files (in Node, four of them by default, and DNS lookups are in there as well). If you're ever puzzled that reading a hundred files is so sluggish: that's it.

**io_uring** does it differently. Instead of asking "is it ready?", you say "do this, and tell me when it's **finished**". Program and kernel share two ring buffers, one for jobs and one for results. With a lot of jobs, hardly any system calls are needed. It works for files and network alike. Databases such as Postgres use it (as an option since version 18). It's had a number of security holes, though, and so it's blocked in some environments, among them Docker's default profile.

:::note
kind: definition
title: Backpressure
text: |
  If a client reads slowly, the answer piles up. In the loop it's easy to simply put it in a buffer, and for ten thousand slow clients that's a lot of memory. So stop reading from the source as long as the destination isn't keeping up. In Node, `write()` returns `false` for this, and in Python there's `await writer.drain()`.
:::

:::quiz
questions:
  - q: "What's the decisive advantage of epoll over select?"
    options: ["It encrypts", "It works with files", "The kernel only reports those that are active, and remembers the list", "It uses several cores"]
    answer: 3
    why: With select, the whole list wandered back and forth with every call.
  - q: "In an async service, one handler calls time.sleep(2). What happens?"
    options: ["Every request waits for two seconds", "Only this request waits", "Python reports an error", "The kernel starts a new thread"]
    answer: 1
    why: time.sleep blocks the thread, and the entire loop runs in it.
  - q: "How does io_uring differ in principle from epoll?"
    options: ["It's only for the network", "It needs one thread per connection", "It's a library and not in the kernel", "It reports what's finished, and not what's ready"]
    answer: 4
    why: You hand over the job, and get the result. With epoll you still have to read for yourself after the message.
:::

:::video
youtube_id: WuwUk7Mk80E
title: All About Epoll - Scalable I/O Syscalls in Linux!
channel: hoff._world
minutes: 19
why: "With code in which you see the two lists, and the difference."
:::

:::think
prompt: |
  Redis processes its commands in a single thread, and still manages over a hundred thousand per second. How does that fit together, and which command would you never call in production?
answer: |
  Every command works in memory and takes around a microsecond. The network is the expensive part, and epoll means that nobody has to wait for anybody. One thread also means **no locks**: each command is atomic by itself, which makes a great many things simpler. (Newer versions spread reading and writing on the network over additional threads, and the commands themselves still run one after another.) The price is the rule of this lesson: one slow command stops everyone. `KEYS *` with ten million keys is the classic. It runs for seconds, and in the meantime all the services that use this Redis stand still. `SCAN` does the same in small bites. Large `HGETALL`, `SMEMBERS` and long Lua scripts are in the same family.
:::
