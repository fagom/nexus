---
title: Promises and async/await
level: beginner
minutes: 13
summary: A promise is a receipt for something that isn't there yet. With await it reads like ordinary code, and the traps are where that illusion ends.
outcomes:
  - Run things one after another or at the same time, deliberately
  - Deal with errors, timeouts and cancelling
  - Find the forgotten await
key_points:
  - await pauses the function, not the program.
  - Independent things belong in Promise.all, not one after another.
  - fetch doesn't report an error with 404 or 500. You have to check response.ok.
  - forEach doesn't wait. Take for...of or map with Promise.all.
references:
  - {kind: article, title: "Promises, async/await", url: "https://javascript.info/async", source: javascript.info, why: "A whole chapter with exercises, from callbacks to await."}
  - {kind: video, title: JavaScript Visualized - Promise Execution, url: "https://www.youtube.com/watch?v=Xs1EMmBLpn4", source: Lydia Hallie, minutes: 9, why: "What happens inside a promise, in excellent animations."}
  - {kind: docs, title: JavaScript Guide, url: "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", source: MDN, why: "The section on using promises, with a list of the common mistakes."}
interview:
  - q: What's the difference between Promise.all, allSettled, race and any?
    level: intermediate
    a: all waits for all of them and fails with the first failure. allSettled always waits for all of them and says of each how it ended. race takes the first to finish, whether good or bad. any takes the first success, and only fails if all fail.
  - q: How do you load 1,000 URLs without opening 1,000 connections at once?
    level: intermediate
    a: With a limit. I start, say, ten loops that share an index and each fetch the next URL until none is left, and wait for them with Promise.all. In real code I'd take p-limit. Promise.all over all 1,000 would start everything at once.
---
In a café you order at the counter and get a buzzer. You can sit down, talk, read. At some point it buzzes: your coffee's ready. Or somebody comes and says: "Sorry, we're out of milk."

The buzzer is a **promise**. It's **pending**, then **fulfilled** or **rejected**, and never changes again after that.

## await

```js
async function loadTea(id) {
  const res = await fetch(`/api/teas/${id}`)
  if (!res.ok) throw new Error(`Tea ${id}: ${res.status}`)
  return res.json()
}
```

`await` pauses **this function**. The rest of the page goes on: buttons work, animations run. An `async` function always returns a promise, even if you only write `return 5`.

Note the second line. `fetch` only fails if there was **no answer at all**. A 404 or 500 is an answer, and to `fetch` that's a success. Everybody forgets this once.

## One after another, or at the same time?

```js
const user = await loadUser()      // 100 ms
const teas = await loadTeas()      // 100 ms
const news = await loadNews()      // 100 ms
```

These three have nothing to do with each other, and yet each waits for the one before. Better:

```js
const [user, teas, news] = await Promise.all([loadUser(), loadTeas(), loadNews()])
```

:::bars
title: Three requests of 100 ms each
unit: " ms"
caption: "Measured. The same three requests. This one change is often the cheapest way of making a page faster."
items:
  - {label: One after another, value: 304}
  - {label: Promise.all, value: 102}
:::

The reason: a promise starts working **when it's created**, not when you await it. So `Promise.all` doesn't start anything. It only waits together.

If the second one needs the result of the first, then one after the other is right, of course. But then ask whether the server could do it in one go.

## The four combiners

:::slides
title: Three requests, one fails
nodes:
  a: server 0,0 A | 1 s, ok
  b: server 0,1.7 B | 2 s, error
  c: server 0,3.4 C | 3 s, ok
  r: user 8,1.7 Result
frames:
  - title: Promise.all
    text: "After 2 s: **error**. It gives up as soon as one fails. A and C go on running, but nobody's interested in them any more."
    links: ["a -> r", "b ..> r: error"]
    hot: [b]
  - title: Promise.allSettled
    text: "After 3 s: a list, with \"fulfilled\", \"rejected\", \"fulfilled\". Good for a page with independent areas."
    links: ["a -> r: ok", "b ..> r: error", "c -> r: ok"]
    hot: [r]
  - title: Promise.any
    text: "After 1 s: A's result. The first **success** wins. Good if several sources can answer the same thing."
    links: ["a ~> r: ok"]
    hot: [a]
  - title: Promise.race
    text: "After 1 s: A's result, but only because A was the first. If B had been quicker, it would've been an error."
    links: ["a ~> r: first"]
    hot: [a]
:::

## The traps

:::cards
title: Seen in every code base
items:
  - {front: "items.forEach(async x => await save(x))", back: "forEach ignores the promises. I tried it: \"after forEach\" is printed **before** the first one's finished. And errors disappear."}
  - {front: "One after another in a loop", back: "for (const x of items) await save(x). Right if the order matters or the server is to be spared."}
  - {front: "All at once", back: "await Promise.all(items.map(save)). Right for a few dozen, but not for ten thousand."}
  - {front: "if (isAllowed(user)) without await", back: "A promise is an object, and so always true. **Everyone** is allowed. A linter rule finds that: no-misused-promises."}
  - {front: "return without await in a try", back: "try { return load() } catch { }: the catch never sees the error. return await load() does."}
:::

## Errors

```js
try {
  const tea = await loadTea(id)
  show(tea)
} catch (err) {
  showMessage('That tea couldn\'t be loaded.')
  report(err)
} finally {
  hideSpinner()
}
```

As with ordinary code. Two rules: catch it where you can **do** something about it, and otherwise let it through. And never write `catch {}`, as then the error has never existed. If you start a promise without awaiting it, it needs a `.catch(report)` of its own, or an error ends up in the console as "Uncaught (in promise)", and in Node.js it ends the program.

## Cancelling and timeouts

`fetch` has no time limit by itself. You bring one along:

```js
const res = await fetch(url, { signal: AbortSignal.timeout(5000) })
```

After 5 seconds it throws a `TimeoutError`. And if the user types on while a search is running, you call the old one off:

```js
let controller
async function search(q) {
  controller?.abort()
  controller = new AbortController()
  const res = await fetch(`/search?q=${encodeURIComponent(q)}`, { signal: controller.signal })
  render(await res.json())
}
```

Without that there's a **race**: the answer for "te" may arrive after the one for "tea", and overwrites the better result. This is the most common concurrency bug in the frontend, and in a system without threads at that.

:::sort
prompt: What do you take?
buckets: [Promise.all, Promise.allSettled, for with await]
items:
  - {text: "User, basket and prices, and without one of them the page makes no sense", into: Promise.all, why: "If one's missing, it's all for nothing."}
  - {text: "Six widgets on a dashboard", into: Promise.allSettled, why: "Five working ones are better than none."}
  - {text: "Run database migrations in order", into: for with await, why: "Each builds on the one before."}
  - {text: "Upload 5 pictures and report which didn't work", into: Promise.allSettled, why: "You need the result of each one."}
:::

:::quiz
questions:
  - q: "fetch returns 500. What happens?"
    options: ["The catch block runs", "fetch tries again", "The promise is fulfilled, and res.ok is false", "The page reloads"]
    answer: 3
    why: Only network errors, CORS and cancelling reject it. You have to check the status yourself.
  - q: "const p = loadTeas(); doSomething(); const teas = await p. When does loading start?"
    options: ["At the first line", "At await", "After doSomething", "In the next frame"]
    answer: 1
    why: The call starts it, and await only waits for the end.
  - q: "Why might a search show results for an older input?"
    options: ["Because of the cache", "Answers can overtake one another", "Because fetch sorts", "Because await blocks"]
    answer: 2
    why: Cancel the older request, or check on arrival whether the input's still the same.
:::

:::video
youtube_id: Xs1EMmBLpn4
title: JavaScript Visualized - Promise Execution
channel: Lydia Hallie
minutes: 9
why: "You see what's happening in the promise while your code goes on. A good step towards the event loop."
:::

:::think
prompt: |
  Write `retry(fn, times)` in your head: it calls an asynchronous function, and tries again if it fails, with a growing pause. For which requests is it dangerous?
answer: |
  ```js
  async function retry(fn, times = 3) {
    for (let i = 0; ; i++) {
      try {
        return await fn()
      } catch (err) {
        if (i >= times - 1) throw err
        const wait = 200 * 2 ** i * (0.5 + Math.random())
        await new Promise(r => setTimeout(r, wait))
      }
    }
  }
  ```

  `return await` and not only `return`, otherwise the `catch` sees nothing. The random part prevents all the clients from coming back at the same second. **Dangerous** for everything that changes something: a payment that failed with a timeout may have gone through all the same. Repeat reading as you like, and writing only with an idempotency key, by which the server recognises the repetition. And don't repeat everything: with a 400 or 404, the second attempt has the same outcome as the first.
:::
