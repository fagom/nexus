---
title: Functions with a rucksack
level: beginner
minutes: 12
summary: A function remembers the variables from the place where it was born. That's a closure, and half of JavaScript is built on it. With this it's the opposite, since that depends on who's calling.
outcomes:
  - Explain a closure and use it on purpose
  - Predict what this is, using one question
  - Recognise stale values and memory leaks through closures
key_points:
  - A function takes along the variables themselves, not their values at the time.
  - this is decided by the call, namely by what's in front of the dot.
  - Arrow functions have no this of their own. They use the one outside.
  - What a closure holds on to can't be cleared away.
references:
  - {kind: docs, title: Closures, url: "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Closures", source: MDN, minutes: 23, why: "With many practical examples, from private data to event handlers."}
  - {kind: docs, title: "this", url: "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/this", source: MDN, minutes: 26, why: "Every case there is. For looking up."}
  - {kind: video, title: Closures Explained in 100 Seconds, url: "https://www.youtube.com/watch?v=vKJpN5FAeF4", source: Fireship, minutes: 5, why: "Including the loop question that's so popular in interviews."}
interview:
  - q: What's a closure? Give a practical example.
    level: beginner
    a: A function together with the variables from its surroundings that it uses, even when those surroundings have long finished. For example debounce, where the returned function shares a timer variable that nobody else can see. Every event handler in a React component is one as well, because it uses the props of its render.
  - q: Why does this get lost when you pass a method on as a callback?
    level: intermediate
    a: Because this is decided when calling. With obj.method(), it's obj. If I pass on obj.method without calling it, only the function arrives, and later it's called without anything in front of it. Then this is undefined in strict mode. I wrap it in an arrow function, use bind, or a class field with an arrow function.
---
A child goes to school with a rucksack. In it is what was packed at home. At school nobody can see the kitchen at home, but the child has the sandwich with them.

A function also gets a rucksack when it's born. In it are the variables from where it was created.

## The rucksack

```js
function makeCounter() {
  let n = 0
  return () => ++n
}

const a = makeCounter()
const b = makeCounter()
a()   // 1
a()   // 2
b()   // 1, it has its own rucksack
```

`makeCounter` finished long ago. Yet `n` lives on, since the returned function needs it. And **nobody else** gets at `n`. That's how you got private data before classes could do that.

:::slides
title: How a name is found
nodes:
  f: service 0,1.4 Function
  o: doc 4.8,1.4 makeCounter | n
  m: doc 9.6,1.4 Module | const max
  g: doc 14.4,1.4 Global | window
frames:
  - title: Looking at home first
    text: "The function uses n. Does it have a variable n of its own? No."
    hot: [f]
  - title: Then one further out
    text: "It looks where it was **written**. In makeCounter there's an n. Found."
    links: ["f ~> o"]
    hot: [o]
  - title: And so on
    text: "For max it goes on to the module, and in the end to the global things. Always from the inside out, never the other way round."
    links: ["f -> o", "o ~> m", "m ~> g"]
    hot: [m]
  - title: Written, not called
    text: "What counts is where the function stands in the source. Who calls it, and from where, doesn't matter for variables. For **this** it's exactly the other way round."
    links: ["f -> o", "o -> m"]
:::

## You use them every day

`debounce` waits until someone's finished typing:

```js
function debounce(fn, ms) {
  let timer                              // in the rucksack
  return (...args) => {
    clearTimeout(timer)
    timer = setTimeout(() => fn(...args), ms)
  }
}

const search = debounce(q => load(q), 250)
```

Each call finds the **same** `timer` and stops the previous one. It's a favourite in interviews. You should be able to write it without looking.

## Variable, not value

The rucksack contains the **variable**, and not a photo of it:

```js
let price = 5
const show = () => price
price = 9
show()    // 9
```

But in React each render has **new** variables. A timer that was started in the first render still has the rucksack of the first:

```js
useEffect(() => {
  const id = setInterval(() => console.log(count), 1000)   // 0, for ever
  return () => clearInterval(id)
}, [])
```

This is called a **stale closure**, and is by far the most common riddle in React. You'll meet it again in the lesson on effects. When you see an outdated value, ask: "In which render was this function born?"

## this: who's calling?

`this` isn't in the rucksack. It's decided **when calling**. Look at what's in front of the dot:

```js
const user = {
  name: 'Ada',
  hi() { return this?.name },
}
user.hi()          // 'Ada'. In front of the dot: user
const h = user.hi
h()                // undefined. There's nothing in front
```

:::cards
title: The four cases, in order
items:
  - {front: "new User()", back: "this is the new object."}
  - {front: "fn.call(x) or fn.bind(x)", back: "this is x. bind makes a function on which it's fixed for good."}
  - {front: "x.fn()", back: "this is x."}
  - {front: "fn()", back: "undefined in modules and classes. In old scripts, window, which was even worse."}
:::

**Arrow functions don't take part.** They have no `this` of their own, and use the one from outside, as with an ordinary variable. That's why `later() { return [1].map(() => this.name) }` works: the arrow function finds the `this` of `later`.

So the rule of thumb is: a **method** in a class or an object is written in the short form, `hi() { }`. **Everything you pass on** is an arrow function.

:::sort
prompt: "What's this? (class Cart with the method add)"
buckets: [The cart, undefined]
items:
  - {text: "cart.add()", into: The cart, why: "It's in front of the dot."}
  - {text: "button.onclick = () => cart.add()", into: The cart, why: "The arrow function calls it with cart in front of it."}
  - {text: "const { add } = cart; add()", into: undefined, why: "Nothing in front of it."}
  - {text: "items.forEach(cart.add)", into: undefined, why: "Passed on without a call. forEach calls it alone."}
  - {text: "items.forEach(cart.add.bind(cart))", into: The cart, why: "Fixed with bind."}
:::

(With `button.addEventListener('click', cart.add)`, `this` is the button by the way, because the browser sets it that way. No better.)

If you prefer to do without `this`: in modern JavaScript, that works well. Functions with closures and plain objects are enough for most things, and React has got by without classes since 2019.

## When the rucksack gets heavy

As long as a function's alive, so is everything in its rucksack:

```js
function setup() {
  const big = loadHugeTable()
  window.addEventListener('resize', () => draw(big))
}
```

The listener lives as long as the page. So the table does as well, even if the user moved on to another view long ago. Whoever subscribes must also unsubscribe: `removeEventListener`, `clearInterval`, or for several at once an `AbortController`, whose `signal` you can pass to `addEventListener`.

:::quiz
questions:
  - q: "const a = makeCounter(); a(); a(); const b = makeCounter(). What does b() return?"
    options: ["1", "2", "3", "undefined"]
    answer: 1
    why: Every call of makeCounter creates a new n.
  - q: "setTimeout(user.hi, 0) prints undefined instead of the name. What's the repair?"
    options: ["A longer wait", "const instead of let", "async in front of hi", "setTimeout(() => user.hi(), 0)"]
    answer: 4
    why: The arrow function makes the call with user in front of the dot.
  - q: "Where does an arrow function get its this?"
    options: ["From the caller", "From where it was written", "It's always window", "From bind"]
    answer: 2
    why: It has none of its own, and looks further out, as with a variable.
:::

:::video
youtube_id: vKJpN5FAeF4
title: Closures Explained in 100 Seconds // Tricky JavaScript Interview Prep
channel: Fireship
minutes: 5
why: "Pause at the interview question, and answer it aloud before going on."
:::

:::think
prompt: |
  Write `once(fn)` in your head: the first call runs `fn` and returns the result, and every further one returns the same result without running `fn` again. What do you have to put in the rucksack? And what happens if `fn` throws an error the first time?
answer: |
  In the rucksack: whether it's already run, and the result.

  ```js
  function once(fn) {
    let done = false, result
    return (...args) => {
      if (!done) {
        result = fn(...args)
        done = true
      }
      return result
    }
  }
  ```

  Two details that an interviewer waits for. A separate `done` is needed because `result` could rightly be `undefined`. And the order: `done = true` is **after** the call. If `fn` throws, it stays `false`, and the next call tries again. If you put it in front, all later calls would silently return `undefined`. Which one is right depends on the purpose, but you should have decided. And if `fn` is asynchronous, `result` is the promise, so all callers share it, a failure included.
:::
