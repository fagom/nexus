---
title: Values, copies and where names live
level: beginner
minutes: 12
summary: JavaScript was thought up in ten days, and still runs everywhere. Learn which half of it you use, which oddities you have to know, and when two variables are secretly the same thing.
outcomes:
  - Predict when a change shows up in another variable
  - Use let, const and === and say why
  - Avoid the well-known traps with numbers, sorting and falsy values
key_points:
  - Primitive values are copied. With objects, only the reference is.
  - const protects the name, and not the contents.
  - Always ===, and ?? instead of || for defaults.
  - let and const live in their block. var doesn't, and so it's no longer used.
references:
  - {kind: docs, title: JavaScript Guide, url: "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", source: MDN, why: "The reference work, well written and always up to date."}
  - {kind: article, title: "Variable scope, closure", url: "https://javascript.info/closure", source: javascript.info, minutes: 21, why: "How names are found, with drawings. The preparation for the next lesson."}
  - {kind: video, title: Learn JavaScript Hoisting In 5 Minutes, url: "https://www.youtube.com/watch?v=EvfRXyKa_GI", source: Web Dev Simplified, minutes: 6, why: "What happens with names before the first line runs."}
interview:
  - q: What's the difference between == and ===?
    level: beginner
    a: === compares value and type. == first converts according to rules that hardly anybody knows by heart, so that "" == 0 is true and null == 0 isn't. I always use ===. The only exception I accept is x == null, which checks for null and undefined at once.
  - q: What's the temporal dead zone?
    level: intermediate
    a: A variable with let or const is known in its block from the first line on, but can't be used until its declaration has run. In between, accessing it throws a ReferenceError. With var you'd simply get undefined there. So the mistake becomes visible instead of silently going on.
---
You give a friend a photo of your flat. If you repaint the kitchen, the photo stays the same.

You give a friend your **address**. If you repaint the kitchen, they see it on their next visit.

In JavaScript numbers and texts are photos, and objects are addresses. Most confusing bugs come from somebody mixing the two up.

## Photo or address

```js
let a = 5
let b = a
b = 9           // a is still 5

const tea = { name: 'Assam', price: { amount: 450 } }
const copy = tea
copy.name = 'Sencha'    // tea.name is now 'Sencha' too
```

:::slides
title: Copying with ...
nodes:
  t: user 0,0 tea
  c: user 0,3.2 copy
  o1: doc 5.4,0 Object 1 | name, price
  o2: doc 5.4,3.2 Object 2 | name, price
  p: doc 10.8,1.6 price | amount 450
frames:
  - title: copy = tea
    text: "Two names, one object. Whoever changes something through one sees it through the other."
    links: ["t -> o1", "c -> o1"]
    hot: [o1]
  - title: "copy = { ...tea }"
    text: "A new object. copy.name = 'Sencha' no longer affects tea. But look at price: that's an address in turn, and it was copied as an address."
    links: ["t -> o1", "c ~> o2", "o1 -> p", "o2 ~> p"]
    hot: [o2]
  - title: "copy.price.amount = 0"
    text: "And tea's price is 0 as well. The three dots only copy **the top level**."
    links: ["o1 -> p", "o2 ~> p: = 0"]
    hot: [p]
  - title: All the way down
    text: "Either copy each level that you change: { ...tea, price: { ...tea.price, amount: 0 } }. Or everything with structuredClone(tea)."
    links: ["t -> o1", "c -> o2", "o1 -> p"]
:::

This is why `===` says no to two identical objects: `{} === {}` is `false`. It's comparing addresses. React later uses exactly this to notice whether something's changed. So get used to **making new objects instead of altering old ones**.

`const` only means that the name always points to the same thing. The object behind it can still be changed. Use `const` everywhere, and `let` only if you really assign something new.

## Where a name is valid

```js
if (true) {
  let inside = 1
  var leaks = 2
}
leaks    // 2
inside   // ReferenceError
```

`let` and `const` live in the **block**, between curly brackets. `var` ignores blocks, and lives in the whole function. The best-known consequence:

```js
const fs = []
for (var i = 0; i < 3; i++) fs.push(() => i)
fs.map(f => f())      // [3, 3, 3]

// with let: [0, 1, 2]
```

With `var` there's **one** `i` for the entire loop, and at the end it's 3. With `let`, each pass has its own. New code no longer uses `var`. You have to be able to read it, though.

## The oddities that you need

:::cards
title: Run on the console, and yes, really
items:
  - {front: "0.1 + 0.2", back: "0.30000000000000004. All languages with this kind of number do that. Calculate money in cents."}
  - {front: "[1, 10, 2].sort()", back: "[1, 10, 2]. Sorts as **text**. For numbers: .sort((a, b) => a - b). It also changes the original. toSorted() gives you a new one."}
  - {front: "typeof null", back: "'object'. A mistake from 1995 that can never be put right."}
  - {front: "'5' * 2 and '5' + 2", back: "10 and '52'. The plus prefers to join texts."}
  - {front: "NaN === NaN", back: "false. Check with Number.isNaN(x)."}
  - {front: "9007199254740993", back: "Becomes ...992. Above 2 to the power of 53, whole numbers are no longer exact. Large IDs belong in strings or BigInt."}
:::

## True enough

In an `if`, these count as false: `false`, `0`, `''`, `null`, `undefined`, `NaN` (and `0n`). Everything else is true, even `[]` and `'0'`.

Here's a genuine trap:

```js
const qty = input.qty || 1     // 0 turns into 1. Wrong!
const qty = input.qty ?? 1     // only null and undefined turn into 1
```

`??` asks "is there nothing there?" and `||` asks "is it false-ish?". Nearly always you mean the first.

And `user?.address?.city` stops with `undefined` as soon as something's missing, instead of crashing. Use it where something **may** be missing. If you scatter it everywhere, you're hiding mistakes: then the page simply shows nothing, and nobody knows why.

:::sort
prompt: Does it change the original?
buckets: [Changes it, Gives something new]
items:
  - {text: "arr.push(4)", into: Changes it, why: "The new way: [...arr, 4]"}
  - {text: "arr.map(f)", into: Gives something new, why: "Always a new array of the same length."}
  - {text: "arr.sort()", into: Changes it, why: "toSorted() doesn't."}
  - {text: "arr.slice(0, 2)", into: Gives something new, why: "Not to be confused with splice, which cuts out."}
  - {text: "text.trim()", into: Gives something new, why: "Texts can never be changed."}
:::

:::quiz
questions:
  - q: "const a = { n: 1 }; const b = a; b.n = 2. What's a.n?"
    options: ["1", "2", "undefined", "An error because of const"]
    answer: 2
    why: Both names point to the same object, and const only protects the name.
  - q: "A discount of 0 should be possible, and 10 if nothing's given. What's right?"
    options: ["discount || 10", "discount ? discount : 10", "discount ?? 10", "discount && 10"]
    answer: 3
    why: With the other ones, 0 would count as missing.
  - q: "Why is [10, 9, 1].sort() the result [1, 10, 9]?"
    options: ["It compares as text", "It's a bug in the browser", "It sorts by length", "The array's too short"]
    answer: 1
    why: As texts, \"10\" comes before \"9\". Pass a comparison function for numbers.
:::

:::video
youtube_id: EvfRXyKa_GI
title: Learn JavaScript Hoisting In 5 Minutes
channel: Web Dev Simplified
minutes: 6
why: "Shows what var, let and functions each do before their line's been reached."
:::

:::think
prompt: |
  ```js
  function addItem(cart, item) {
    cart.items.push(item)
    return { ...cart }
  }
  ```
  The author says: "I'm returning a new cart, so the old one's untouched." Is that right?
answer: |
  Only for the outer shell. `push` has changed the array **in the old cart**, before the copy was made. And old and new also share the same array afterwards. If you keep the old one for an "undo", it already contains the new item. And whoever checks `old.items === new.items` to find out whether anything's changed gets "no". Right: `return { ...cart, items: [...cart.items, item] }`. Both levels that change are new, and everything else can safely be shared. You'll write this pattern hundreds of times in React.
:::
