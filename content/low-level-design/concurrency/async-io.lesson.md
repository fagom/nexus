---
title: One waiter, forty tables
level: advanced
minutes: 13
summary: "A single thread that serves thousands of connections. How the event loop works, why one wrong line brings everything to a halt, and how you make sure that no task is forgotten."
outcomes:
  - Explain what happens at an await
  - Recognise blocking calls and move them out
  - Find races between two awaits
  - Start tasks in groups that tidy up after themselves
key_points:
  - While one waits, the loop does something else. So async helps with waiting and not with computing.
  - A task gives up control only at an await. Without await, nobody else gets a turn.
  - One blocking call stops everyone.
  - Between two awaits you're alone. Across an await, anything can change.
  - Start tasks in a group. It waits for all and tidies up when there are errors.
references:
  - {kind: docs, title: "Coroutines and tasks", url: "https://docs.python.org/3/library/asyncio-task.html", source: Python, minutes: 25, why: "TaskGroup, timeout and gather, with examples."}
  - {kind: docs, title: "Developing with asyncio", url: "https://docs.python.org/3/library/asyncio-dev.html", source: Python, minutes: 10, why: "The debug mode, which reports slow callbacks and forgotten awaits."}
  - {kind: article, title: "Notes on structured concurrency, or: Go statement considered harmful", url: "https://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/", source: Nathaniel J. Smith, minutes: 35, why: "The text that made task groups known. Changes the way you look at background tasks."}
  - {kind: docs, title: "JEP 444: Virtual Threads", url: "https://openjdk.org/jeps/444", source: OpenJDK, minutes: 25, why: "The alternative. Ordinary code, but threads that cost almost nothing."}
interview:
  - q: Your async service has short stalls in which nothing gets answered. How do you find the cause?
    level: advanced
    a: "Something is blocking the loop. I turn on asyncio's debug mode, which reports every step that takes longer than 100 milliseconds, with its place in the code. In production I run a small task that sleeps for 10 milliseconds and measures how late it wakes up. That's the lag of the loop, and I set an alarm on it. Usual suspects are a synchronous database driver, a large JSON document, password hashing or a time.sleep in a library."
  - q: When do you choose async, and when threads?
    level: advanced
    a: "Async for very many connections that mostly wait, such as chat or a gateway, and if the libraries I need support it. Threads if there are a few hundred, if the libraries block, or if the team doesn't know async, because the code stays ordinary. In Go and in newer Java the question hardly arises, because light threads give me both. And for computing, neither helps in Python, there I take processes."
---
A breakfast place in Bengaluru, forty tables, **one** waiter.

A bad one takes an order, goes to the kitchen and **stands there** until the dosa is ready. Then the next table.

A good one hands in the order and goes to the next table. When the kitchen rings, they fetch it. The same person, the same speed, forty tables. They simply never stand around.

That's asynchronous code.

```python
async def handle(table):
    order = await take_order(table)
    dish  = await kitchen.cook(order)      # hands in the order, serves others meanwhile
    await serve(table, dish)
```

## The loop

:::slides
title: What happens at an await?
nodes:
  l: agent 6,1.5 Event loop | one thread
  a: doc 0,0 Task A
  b: doc 0,3 Task B
  o: server 12,1.5 Operating system | network
frames:
  - title: "A is running"
    text: "The loop runs A, until it gets to `await read()`. There's no data yet."
    links: ["l ~> a: running"]
    hot: [a]
  - title: "A steps aside"
    text: "The loop tells the operating system: \"let me know when something arrives for A.\" **And takes B.**"
    links: ["l -> o: wake me for A", "l ~> b: running"]
    hot: [b]
  - title: "The bell"
    text: "B has just reached an await itself. The loop asks: who's ready? A."
    links: ["o ~> l: data for A"]
    hot: [l]
  - title: "Carry on"
    text: "A carries on exactly behind its `await`, with all its local variables, as if nothing had happened."
    links: ["l ~> a: carry on"]
    hot: [a]
:::

A waiting task needs a few kilobytes and no thread. That's why one process manages tens of thousands of open connections.

But note: **the waiter doesn't cook.** While something is being computed, nobody is being served.

:::quiz
questions:
  - q: "Three calls of one second each: `await a(); await b(); await c()`. How long does it take?"
    options: ["1 second, it's async after all", "0 seconds", "Depends on the number of cores", "3 seconds, they run one after another"]
    answer: 4
    why: "await means \"wait for it here\". For them to run at the same time, you have to start them as tasks, for example in a TaskGroup. Then it's 1 second."
  - q: "When can another task get a turn?"
    options: ["At any time, as with threads", "After every line", "Only at an await that really has to wait", "Every 5 milliseconds"]
    answer: 3
    why: "That's the great difference from threads. You see in the code where a switch can happen."
:::

## One line, and everything stands still

```python
async def login(user, password):
    if bcrypt.checkpw(password, user.hash):     # 250 ms of computing
        ...
```

There's no `await`. For 250 ms, the waiter is standing in the kitchen and stirring. **All** other connections are waiting, thousands. Four logins a second, and the service is dead.

:::sort
prompt: Does this block the loop?
buckets: [Blocks, Fine]
items:
  - {text: "time.sleep(1)", into: Blocks, why: "Use `await asyncio.sleep(1)`."}
  - {text: "requests.get(url)", into: Blocks, why: "A synchronous library. Use an async one such as httpx or aiohttp."}
  - {text: "await client.get(url)", into: Fine, why: "Waits without holding anyone up."}
  - {text: "json.loads() of 200 MB", into: Blocks, why: "Pure computing, for seconds. Small documents are harmless."}
  - {text: "total = sum(prices), 50 entries", into: Fine, why: "Microseconds. Not everything without await is a problem, only what takes long."}
:::

What can't be made async gets sent out:

```python
ok   = await asyncio.to_thread(bcrypt.checkpw, password, user.hash)   # threads
data = await loop.run_in_executor(process_pool, crunch, rows)         # processes
```

Threads for blocking calls and for libraries that release the GIL (bcrypt does). Processes for heavy computing in pure Python.

## Races despite one thread

"Only one thread, so no races." Nearly:

```python
async def withdraw(amount):
    balance = await db.get_balance()
    if balance >= amount:
        await db.set_balance(balance - amount)      # is the balance still what it was?
```

At the second `await`, others get a turn. Two withdrawals read 500, both check, both write. **The same race as with threads, only with fewer places where it can happen.**

:::compare
title: Where am I alone?
tabs:
  - label: Between two awaits
    text: |
      ```python
      count = self.count
      self.count = count + 1
      ```
      Safe. There's no await in it, so nobody can get in between.
  - label: Across an await
    text: |
      Everything you knew before may be different afterwards. Check again, or do it in one step at the source (`UPDATE … WHERE balance >= …`).
  - label: If it has to be
    text: |
      `async with lock:` with an `asyncio.Lock`. Not a `threading.Lock`! That one blocks the loop, and so also the one who's supposed to give it back.
:::

## No forgotten tasks

```python
asyncio.create_task(send_receipt(order))      # started and forgotten
```

What if it fails? Then there's a note in the log at some point, or none at all. What if the program ends? Then it's broken off in the middle. In Python it may even be **tidied away while it's running**, because nobody holds a reference to it.

Better: tasks have a parent who waits for them.

```python
async with asyncio.TaskGroup() as tg:
    user   = tg.create_task(load_user(uid))
    orders = tg.create_task(load_orders(uid))
# here BOTH are finished, or both have been cancelled
print(user.result(), orders.result())
```

:::order
prompt: "Three tasks are running in a TaskGroup. The second fails. What happens?"
items:
  - "The second raises an error"
  - "The group cancels the first and the third"
  - "These two get a CancelledError at their next await, and tidy up"
  - "The group waits until both have really finished"
  - "Only then does the error come out of the 'async with'"
why: "Nothing carries on in the background. After the block you know that everything's finished, one way or another. It's called *structured concurrency*, and Kotlin, Swift and Java have it as well or are getting it."
:::

:::note
kind: tip
title: Time limits
text: "`async with asyncio.timeout(2):` cancels everything inside after 2 seconds, however deeply nested. That's far easier than with threads, because every task has places where it can be interrupted."
:::

:::video
youtube_id: RIVcqT2OGPA
title: "Asyncio Finally Explained: What the Event Loop Really Does"
channel: ArjanCodes
minutes: 13
why: "Shows the loop at work, and the typical mistakes with blocking calls."
:::

:::think
prompt: |
  Your async service fetches prices from 300 shops for one search. `await asyncio.gather(*[fetch(s) for s in shops])`. Normally it takes 1 s, sometimes 60 s, and now and then the whole search fails because of one single shop. What do you change?
answer: |
  Three separate problems:

  **60 seconds:** the slowest shop determines everything. So a time limit per shop, for example 2 s. And one for the whole: after 2.5 s I show what's there.

  **One failure ruins everything:** `gather` passes on the first error (and lets the others carry on running, unobserved). Here a shop that doesn't answer isn't a disaster. So `fetch` catches its own errors and returns "no price from this shop", with a note in the log. A **TaskGroup** would be wrong here unless I catch the errors inside, because it cancels all of them at the first one. It's right when I need *all* of the parts.

  **300 at once:** that's also 300 connections per search. With 50 searches at the same time, 15,000. Limit it with `asyncio.Semaphore(50)` per search, or better one for the whole service, and one per shop so that nobody blocks us.

  And one question beyond the code: do I have to ask each time? Prices that are five minutes old would probably be fine. Then most searches come from the cache, and all three problems get small.
:::
