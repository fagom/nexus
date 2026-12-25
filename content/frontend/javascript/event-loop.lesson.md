---
title: The event loop
level: intermediate
minutes: 12
summary: JavaScript has a single thread for your code, clicks and painting. The event loop decides who's next. Whoever understands it knows why pages freeze.
outcomes:
  - Predict the order of timers, promises and ordinary code
  - Explain why a long calculation freezes the page
  - Break up long tasks, or move them to a worker
key_points:
  - One thing at a time. As long as your code's running, nothing's painted and no click is handled.
  - After every task, all the microtasks run first, and only then comes the next task.
  - setTimeout(f, 0) means as soon as possible, not at once.
  - More than 50 milliseconds at a stretch counts as a long task.
references:
  - {kind: video, title: "What the heck is the event loop anyway?", url: "https://www.youtube.com/watch?v=8aGhZQkoFbQ", source: "Philip Roberts, JSConf EU", minutes: 27, why: "The talk that has made it clear to millions."}
  - {kind: video, title: "Jake Archibald on the web browser event loop", url: "https://www.youtube.com/watch?v=cCOL7MC4Pl0", source: JSConf, minutes: 35, why: "The next level, with painting and requestAnimationFrame. Very funny."}
  - {kind: article, title: "Tasks, microtasks, queues and schedules", url: "https://jakearchibald.com/2015/tasks-microtasks-queues-and-schedules/", source: Jake Archibald, why: "Step through the queues by clicking. Old, and still right."}
  - {kind: article, title: "Event loop: microtasks and macrotasks", url: "https://javascript.info/event-loop", source: javascript.info, minutes: 11, why: "With practical uses such as splitting up long tasks."}
interview:
  - q: "What's printed: console.log(1); setTimeout(() => console.log(2)); Promise.resolve().then(() => console.log(3)); console.log(4)?"
    level: beginner
    a: 1, 4, 3, 2. First all the ordinary code runs to the end. Then the microtasks, which includes promise callbacks. Only after that does the next task come, the timer.
  - q: How do you keep a page responsive when you have to process 100,000 rows?
    level: advanced
    a: First ask whether it has to happen in the browser at all, and whether all of them are needed. Then a web worker, because that's a thread of its own. If it needs the DOM, I split it into pieces of a few milliseconds and hand back control in between, with scheduler.yield or setTimeout. A promise in between isn't enough, because microtasks run before painting.
---
A small post office with one counter. The person behind it does **everything**: parcels, stamps, questions, and in between they also dust the window display. If someone arrives with 400 parcels, everyone waits. And the window display stays dusty.

That's the browser's main thread. The 400 parcels are your `for` loop.

## One at a time

Three things take turns on this one thread: your **JavaScript**, the handling of **input**, and **painting** (ideally 60 times a second, so every 16.7 ms).

:::slides
title: One turn of the loop
nodes:
  t: queue 0,1.5 Tasks | clicks, timers
  j: service 4.8,1.5 Your code
  m: queue 9.6,0 Microtasks | promises
  p: client 9.6,3 Painting
frames:
  - title: Take one task
    text: "A click, an expired timer, an answer from the network. **One** is taken, and runs to its end. Nobody interrupts it."
    links: ["t ~> j"]
    hot: [j]
  - title: All the microtasks
    text: "Then everything that's waiting in .then or after an await. **All** of it, including what's added in the meantime."
    links: ["j ~> m"]
    hot: [m]
  - title: Perhaps paint
    text: "If it's time for a new picture, layout is worked out and painted. If the task took 300 ms, 18 pictures were left out."
    links: ["m ~> p"]
    hot: [p]
  - title: And again
    text: "Next task. And so on, for as long as the page is open."
    links: ["p ~> t"]
    hot: [t]
:::

## The famous order

```js
console.log('A')
setTimeout(() => console.log('timer'))
Promise.resolve().then(() => console.log('promise'))
console.log('B')
```

```text
A
B
promise
timer
```

First the current task to the end (A, B). Then all the microtasks. Then the next task. Whoever keeps those three lines in mind can solve every one of these puzzles.

`await` is the same thing in different clothes: **everything after the `await`** is a microtask.

## Zero isn't zero

`setTimeout(f, 0)` puts `f` in the queue. If somebody's at the counter, it waits. I started a timer with 0 ms, and then had a loop calculate for 200 ms. The timer came after **200 ms**.

So timers are a **minimum**, never a promise. For animations therefore never `setTimeout`, but `requestAnimationFrame` (called right before each picture), or better still CSS, which can partly be done without the main thread.

## When the page freezes

:::cards
title: What users say, and what it is
items:
  - {front: "\"The button doesn't react\"", back: "The click's in the queue. In front of it a task is running that takes 800 ms."}
  - {front: "\"Typing stutters\"", back: "Every letter sets off a calculation that takes longer than the gap to the next letter."}
  - {front: "\"The loading circle's stopped\"", back: "It's drawn by JavaScript, and that's busy. With CSS transform it would have gone on."}
  - {front: "\"It says 'Page unresponsive'\"", back: "An endless loop, or something that takes seconds."}
:::

From 50 ms on, browsers call it a **long task**. You find them in the developer tools under "Performance", marked with a red corner.

## Three ways out

:::compare
tabs:
  - label: Do less
    text: |
      Are all 100,000 rows needed? Can the server do it? Is it calculated again and again though nothing's changed?

      The best solution, and the one most often skipped.
  - label: In bites
    text: |
      ```js
      let last = performance.now()
      for (const row of rows) {
        process(row)
        if (performance.now() - last > 8) {
          await scheduler.yield()     // or: await new Promise(r => setTimeout(r))
          last = performance.now()
        }
      }
      ```
      In between, clicks get their turn, and painting can happen. It takes a little longer altogether, and feels much faster.
  - label: Somewhere else
    text: |
      A **web worker** is a real second thread. It can calculate for as long as it likes.

      In return it can't get at the page (no DOM), and data is copied back and forth as messages. Right for searching, compressing, parsing large files, small models.
:::

:::note
kind: warning
title: await alone doesn't help
text: |
  `await Promise.resolve()` in the loop looks like a break, but isn't one. Microtasks run **before** painting and before the next click. A chain of them freezes the page just like an ordinary loop. You need a genuine task: `setTimeout`, `scheduler.yield()` or `requestAnimationFrame`.
:::

By the way: `fetch` and timers don't block, because the waiting happens **outside**, in the browser. JavaScript only gets the message at the end. What blocks is **calculating**. That's why a page can wait for 50 requests with ease, and choke on one `JSON.parse` of 30 MB.

:::order
prompt: "log(1); setTimeout(() => log(3)); queueMicrotask(() => log(2)); (async () => { log(4); await null; log(5) })(); log(6). In which order is it printed?"
items:
  - "1"
  - "4"
  - "6"
  - "2"
  - "5"
  - "3"
why: An async function runs like ordinary code until its first await, so 4 comes before 6. Then the microtasks in the order in which they were registered (2, then 5), and the timer last of all.
:::

:::quiz
questions:
  - q: "A task runs for 500 ms. The user clicks after 100 ms. When does the click handler run at the earliest?"
    options: ["Immediately", "After 500 ms", "At the next picture, so after 16 ms", "Never"]
    answer: 2
    why: The running task isn't interrupted. The user waits for 400 ms.
  - q: "Which one gives the browser a chance to paint?"
    options: ["await Promise.resolve()", "queueMicrotask", "A longer loop", "await new Promise(r => setTimeout(r))"]
    answer: 4
    why: The timer is a new task, and between tasks painting may happen.
  - q: "What can't a web worker do?"
    options: ["Change the DOM", "Calculate for a long time", "Use fetch", "Exchange messages"]
    answer: 1
    why: It sends the result to the main thread, and that changes the page.
:::

:::video
youtube_id: 8aGhZQkoFbQ
title: What the heck is the event loop anyway? | Philip Roberts | JSConf EU
channel: JSConf
minutes: 27
why: "If you only watch one video in this course, take this one."
:::

:::think
prompt: |
  ```js
  button.onclick = () => {
    status.textContent = 'Calculating…'
    const result = heavy()          // 2 seconds
    status.textContent = result
  }
  ```
  The user never sees "Calculating…". Why, and why doesn't an `async` in front of it help?
answer: |
  The first line does change the page, but it's only **painted** once the task has ended. By then the result's already in there. The intermediate state existed, just not for anybody's eyes. `async` alone changes nothing, as `heavy()` still calculates on the same thread. What helps: hand back control before calculating, so that a picture can be painted, `await new Promise(r => requestAnimationFrame(() => setTimeout(r)))`. (Only `requestAnimationFrame` would be too early, since that runs right **before** painting.) Then the text is visible, but the page is still frozen for 2 seconds. The proper solution is a worker, and then the loading circle turns as well.
:::
