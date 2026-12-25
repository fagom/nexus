---
title: One cook, many pots
level: intermediate
minutes: 12
summary: "The rice takes twenty minutes. Nobody stands in front of it staring. async is exactly this for programmes that spend most of their time waiting, such as for a hundred answers from a language model."
outcomes:
  - Say when async helps and when it doesn't
  - Run many calls at the same time, with a limit
  - Handle errors and timeouts in groups
  - Recognise what blocks everything
key_points:
  - async helps with waiting, not with calculating.
  - await is the place where others may take over.
  - A TaskGroup starts together and cleans up together.
  - Without a limit, you overrun the other side. A semaphore is the limit.
  - One blocking call stops everyone.
references:
  - {kind: docs, title: "A Conceptual Overview of asyncio", url: "https://docs.python.org/3/howto/a-conceptual-overview-of-asyncio.html", source: Python, minutes: 20, why: "Explains the event loop from the inside. Read this before the reference."}
  - {kind: docs, title: "Coroutines and Tasks", url: "https://docs.python.org/3/library/asyncio-task.html", source: Python, minutes: 20, why: "gather, TaskGroup, timeout, to_thread, with examples."}
  - {kind: article, title: "Notes on structured concurrency", url: "https://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/", source: Nathaniel J. Smith, minutes: 35, why: "The idea behind TaskGroup. A text that has influenced several languages."}
interview:
  - q: async, threads or processes?
    level: intermediate
    a: "For much waiting with libraries that support async, async, since thousands of waiting tasks hardly cost anything. For waiting with blocking libraries, threads. For calculating in pure Python, processes, because of the GIL only one thread calculates at a time in the usual build. NumPy and the like release the GIL, so there threads can help too. The free-threaded build changes this, but not all libraries support it yet."
  - q: What's the difference between gather and TaskGroup?
    level: intermediate
    a: "With gather, if one fails, the error comes to me at once, but the others keep running in the background, and nobody looks after them. A TaskGroup cancels the rest, waits until all have finished, and reports all the errors together as an ExceptionGroup. For new code I take TaskGroup. If I want partial results, so some may fail, I use gather with return_exceptions=True, or catch the errors inside each task."
---
A cook makes a thali. Rice on the stove, twenty minutes. Do they stand in front of it and stare? No. They cut vegetables. While the dal's simmering, they roll rotis. **One person, many things at once,** because most of them consist of waiting.

Your programme is to summarise 100 documents with a language model. Each call takes 2 seconds, of which it calculates practically nothing: it's waiting for an answer. One after another: 200 seconds.

```python
import asyncio

async def summarise(doc):
    await asyncio.sleep(0.2)              # stands in for a real call
    return doc.upper()

async def main():
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(summarise(d)) for d in ["a", "b", "c"]]
    return [t.result() for t in tasks]

asyncio.run(main())                       # 0.2 s, not 0.6 s
```

:::bars
title: 100 calls of 2 seconds each
unit: s
caption: "Calculated, without limits on the other side. With at most 10 at a time, it's 10 rounds of 2 seconds."
items:
  - {label: "one after another", value: 200}
  - {label: "10 at a time", value: 20}
  - {label: "all at once", value: 2}
:::

## What await means

`await` says: "I'm waiting here now. **Somebody else can carry on.**"

:::slides
title: The cook goes from pot to pot
nodes:
  loop: worker 0,1.6 Event loop | the one cook
  a: agent 4.6,0 Task A
  b: agent 4.6,1.6 Task B
  c: agent 4.6,3.2 Task C
  api: llm 9.2,1.6 Model
frames:
  - title: "A starts and waits"
    text: "Sends its request, comes to await. The cook's free."
    links: ["loop ~> a", "a ~> api: request"]
    hot: [a]
  - title: "B and C as well"
    text: "Three requests under way. The cook has only spent a few milliseconds."
    links: ["loop ~> b", "loop ~> c", "a ..> api", "b ~> api", "c ~> api"]
  - title: "B's answer is there first"
    text: "The cook goes on with B, exactly in the line after the await."
    links: ["api ~> b: answer", "loop ~> b", "a ..> api", "c ..> api"]
    hot: [b]
:::

An `async def` function doesn't run when you call it. `summarise("a")` only gives you a **coroutine**, a recipe. It's cooked by `await` or `create_task`. Forgotten the await? Then you get the warning "coroutine was never awaited", and nothing happens.

And the most frequent mistake: `await` one after another in a loop.

```python
for d in docs:
    results.append(await summarise(d))     # one after another after all!
```

:::quiz
questions:
  - q: "A task calls `time.sleep(5)` (without await). What do the others do?"
    options: ["Carry on", "All stand still for 5 seconds. The one cook is staring at the pot", "They're aborted", "They run on another thread"]
    answer: 2
    why: "There's only one. `await asyncio.sleep(5)` would let the others go on. The same goes for `requests.get` and for heavy calculating."
  - q: "Convert 1,000 images (pure calculating). Does async help?"
    options: ["No, nobody's waiting for anything. Here processes help", "Yes, a lot", "Only with TaskGroup", "Only with gather"]
    answer: 1
    why: "Kneading dough can't be done on the side. For that you need more cooks."
:::

## Not too many at once

5,000 documents, all at the same time? The provider answers with "429 Too Many Requests", or your machine runs out of connections. So a **limit**:

```python
async def summarise_all(docs, limit=10):
    gate = asyncio.Semaphore(limit)

    async def one(doc):
        async with gate:                       # at most `limit` in here
            async with asyncio.timeout(30):
                return await summarise(doc)

    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(one(d)) for d in docs]
    return [t.result() for t in tasks]
```

The semaphore is like ten trolleys at the entrance: no trolley left, wait until one comes back. And `timeout` makes sure that nobody waits forever.

:::order
prompt: "What do you build around 5,000 calls to an API?"
items:
  - "A limit on how many run at the same time"
  - "A timeout per call"
  - "Retry only on 429 and temporary errors, with a growing pause"
  - "Save each result as soon as it's there"
why: "The last one gets forgotten. If the programme crashes after 4,900, you don't want to pay for all of them again."
:::

## If one fails

:::compare
title: What about the others?
tabs:
  - label: TaskGroup
    text: |
      One fails → the others are **cancelled**, everyone's waited for, all errors come together.

      Right if you need all of them. Nothing stays lying around in the background.
  - label: gather
    text: |
      `await asyncio.gather(*calls)`: the first error comes at once, **the others keep running** without anyone looking after them.

      With `return_exceptions=True`, you get errors as values in the result list. Right if parts are enough.
  - label: Catch inside
    text: |
      ```python
      async def safe(doc):
          try:
              return await summarise(doc)
          except (TimeoutError, ConnectionError) as e:
              return e
      ```
      In a TaskGroup. The clearest variant: each task decides itself what's fatal.
:::

## If something blocks

A library can't do async? Give it to a thread:

```python
def old_library_call(x):
    return x * 2

async def use_it():
    return await asyncio.to_thread(old_library_call, 21)
```

And if you have only one call at a time, leave async out. It spreads: whoever calls an `async` function must be `async` too. That's a price you only want to pay if you get something for it.

:::sort
prompt: What helps?
buckets: [async, Threads, Processes, Nothing needed]
items:
  - {text: "200 calls to a language model", into: async, why: "Only waiting, and the SDKs can do it."}
  - {text: "20 downloads with an old library without async", into: Threads, why: "Waiting, but blocking."}
  - {text: "Search large texts with pure Python for hours", into: Processes, why: "Calculating. Several cores."}
  - {text: "A script that reads one file and writes one", into: Nothing needed, why: "There's nothing that could overlap."}
:::

:::note
kind: insight
title: Threads that really calculate at the same time
text: "Since Python 3.13 there's a build without the global lock, in which threads calculate in parallel. From 3.14 on it's officially supported, but still a separate version, and not every library is ready. For waiting, async remains the lightest solution."
:::

:::video
youtube_id: RIVcqT2OGPA
title: "Asyncio Finally Explained: What the Event Loop Really Does"
channel: ArjanCodes
minutes: 13
why: "Shows with the output who's running when. Short and to the point."
:::

:::think
prompt: |
  Your web server is async. Each request loads a user (50 ms), their orders (80 ms) and their recommendations (300 ms, sometimes 5 seconds). Now it takes 430 ms. What do you do at the same time, what not, and what about the 5 seconds?
answer: |
  **What depends on what?** If the orders only need the user ID, which is already in the login token, all three can start at the same time: 300 ms rather than 430.

  ```python
  async def page(user_id):
      async with asyncio.TaskGroup() as tg:
          user = tg.create_task(load_user(user_id))
          orders = tg.create_task(load_orders(user_id))
          recs = tg.create_task(recommendations_or_none(user_id))
      return user.result(), orders.result(), recs.result()

  async def recommendations_or_none(user_id):
      try:
          async with asyncio.timeout(0.25):
              return await load_recommendations(user_id)
      except (TimeoutError, ConnectionError):
          return None
  ```

  **Recommendations are nice to have.** So they get a tight limit, and if they don't make it, the page appears without them. The timeout is caught **inside** the task. Otherwise the TaskGroup would cancel the user and the orders because of a recommendation!

  With 250 ms as the limit, the page now takes at most a little over 250 ms.

  And if user and orders lie in the same database: one single query with a join would perhaps take 60 ms. Running things at the same time doesn't replace asking the better question.
:::
