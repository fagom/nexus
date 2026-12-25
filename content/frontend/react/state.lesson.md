---
title: State
level: intermediate
minutes: 12
summary: State is a component's memory. As little of it as possible, in the right place, and never the same thing twice. Most React bugs are bugs in exactly these three points.
outcomes:
  - Find the smallest state, and calculate the rest
  - Explain why a value is still old after setState
  - Decide where state should live
key_points:
  - What can be calculated isn't state.
  - In a render, state is a photo. set orders a new photo.
  - Never change it, always replace it.
  - As near as possible to where it's needed, and as high as necessary.
references:
  - {kind: docs, title: Choosing the State Structure, url: "https://react.dev/learn/choosing-the-state-structure", source: react.dev, minutes: 58, why: "Five principles with exercises. If you only do one exercise page, do this one."}
  - {kind: video, title: "All 12 useState & useEffect Mistakes Junior React Developers Still Make", url: "https://www.youtube.com/watch?v=-yIsQPp31L0", source: ByteGrad, minutes: 46, why: "Seen over a million times. You'll recognise yourself at least three times."}
  - {kind: video, title: You Are Using useState Wrong (and how to fix it), url: "https://www.youtube.com/watch?v=MO-w7Y4zRl0", source: Cosden Solutions, minutes: 23, why: "The same subject, with rebuilds of real components."}
interview:
  - q: "setCount(count + 1) three times in a row. What's the result, and how do you get three?"
    level: beginner
    a: It goes up by one. In this render count is a fixed value, so all three calls say the same thing, for example set it to 1. With setCount(c => c + 1), each one gets the result of the one before, and it goes up by three. React also collects the changes and renders only once.
  - q: When do you need a library for state?
    level: intermediate
    a: Later than people think. First I separate off server data, which belongs in something like TanStack Query. Filters and tabs belong in the URL. For what's left, useState and lifting up usually suffice, and Context for things that change rarely, like the theme. If a lot of distant components change the same thing often, an editor for example, I take Zustand or something similar.
---
A whiteboard in the kitchen: "2 litres of milk, 6 eggs". Useful. Beside it somebody writes: "8 things altogether". Then one person drinks a litre of milk and changes the first line. Not the second one.

From now on the board is lying. The mistake wasn't forgetting. The mistake was writing "8" on it in the first place.

## Calculate instead of remembering

```tsx
// Too much
const [items, setItems] = useState<Item[]>([])
const [total, setTotal] = useState(0)
const [isEmpty, setIsEmpty] = useState(true)

// Enough
const [items, setItems] = useState<Item[]>([])
const total = items.reduce((sum, i) => sum + i.price * i.qty, 0)
const isEmpty = items.length === 0
```

`total` is simply worked out again with every render. It **can't** be wrong. And don't worry about the time: adding up 1,000 numbers takes a few microseconds.

:::sort
prompt: Is it state?
buckets: [State, Calculate it]
items:
  - {text: "The text in the search field", into: State, why: "Can't be derived from anything."}
  - {text: "The filtered list", into: Calculate it, why: "From the list and the search text."}
  - {text: "The selected tea as an object", into: Calculate it, why: "Remember only the ID, and look for the tea in the list. Otherwise you show an outdated copy."}
  - {text: "Which tab's open", into: State, why: "Best of all in the URL, so that it survives reloading and sharing."}
  - {text: "Whether the form is valid", into: Calculate it, why: "From the fields."}
:::

## A photo per render

```tsx
function Counter() {
  const [count, setCount] = useState(0)
  function handle() {
    setCount(count + 1)
    console.log(count)     // still 0
  }
  return <button onClick={handle}>{count}</button>
}
```

:::slides
title: Why it still says 0
nodes:
  r1: doc 0,1.4 Render 1 | count = 0
  h: service 5,1.4 Click
  q: queue 10,1.4 Order | set 1
  r2: doc 15,1.4 Render 2 | count = 1
frames:
  - title: A photo
    text: "During render 1, count is a constant with the value 0. The handler created there has it in its rucksack."
    links: ["r1 -> h"]
    hot: [r1]
  - title: An order
    text: "setCount(1) doesn't change count. It says: \"Next time, 1, please.\" The console therefore prints 0."
    links: ["r1 -> h", "h ~> q"]
    hot: [q]
  - title: A new photo
    text: "React calls the component again. In this render count is 1, and there's a new handler with a new rucksack."
    links: ["q ~> r2"]
    hot: [r2]
:::

If the new value depends on the old one, pass a **function**: `setCount(c => c + 1)`. It gets the current value, even if several orders are waiting. React collects all changes in a handler and renders **once**.

## Replace, don't change

```tsx
items.push(newItem); setItems(items)            // nothing happens
setItems([...items, newItem])                   // right
setItems(items.map(i => i.id === id ? { ...i, qty: i.qty + 1 } : i))
```

React asks "is it the same object?" and with `push` the answer's yes. So it sees no reason to do anything. You know the reason from the first lesson: address, not contents.

If you have state that's nested deeply, that gets laborious. Then first ask whether it couldn't be flatter. If it really can't, **Immer** helps, which lets you write as if you were changing it.

## Where does it live?

:::compare
tabs:
  - label: In the component
    text: |
      Whether a menu's open. Only this component is interested.

      Always start here.
  - label: In the shared parent
    text: |
      The search field sets the text, and the list needs it. Both are children of the page. So the text lives **in the page** ("lifting state up"), is passed down to both, and the field gets `onChange`.
  - label: In the URL
    text: |
      Filter, page number, open tab, search text.

      Survives reloading, the back button and being sent to a colleague. Forgotten surprisingly often.
  - label: In Context
    text: |
      Logged-in user, language, theme. Needed everywhere, changes rarely.

      Careful: **all** who read it render with every change. So not for a text being typed.
  - label: On the server
    text: |
      The list of teas itself isn't your state. It belongs to the server, and you have a **copy**. For that there are tools of their own, two lessons further on.
:::

The most common wrong turn is a global store for everything, "to be on the safe side". Then nobody knows any more who's changing something, and a component can't be used in a second place.

## Several that belong together

If changes always occur together, or if there are clear events, a **reducer** is easier to read:

```tsx
function cartReducer(cart: Cart, action: Action): Cart {
  switch (action.type) {
    case 'added':   return { ...cart, items: [...cart.items, action.item] }
    case 'cleared': return { ...cart, items: [] }
  }
}
const [cart, dispatch] = useReducer(cartReducer, emptyCart)
```

A pure function that you can test without React. The names say **what happened** ("added"), not what's to be set.

And remember the unions from TypeScript: `status: 'idle' | 'sending' | 'error'` is better than `isSending` plus `hasError`.

:::cards
title: Traps
items:
  - {front: "useState(props.name)", back: "Only the **first** value counts. If the prop changes later, the state stays. Either use the prop directly, or give the component a key."}
  - {front: "useState(expensive())", back: "Calculated in every render and thrown away. useState(() => expensive())."}
  - {front: "Setting state while rendering", back: "Endless loop: \"Too many re-renders.\" Usually onClick={setOpen(true)} without the arrow."}
  - {front: "A value that nobody sees", back: "The ID of a timer, for instance. That's a useRef. Changing it doesn't render anything."}
:::

:::quiz
questions:
  - q: "You have products and search. Where does the filtered list belong?"
    options: ["In a state of its own with an effect", "In Context", "Worked out during rendering", "In localStorage"]
    answer: 3
    why: It follows from the other two. A copy could be out of date.
  - q: "count is 0. setCount(count + 1); setCount(count + 1). What's count next?"
    options: ["1", "2", "0", "Error"]
    answer: 1
    why: Both calls say set it to 1. With c => c + 1 it would be 2.
  - q: "cart.items.push(x); setCart(cart). Why doesn't anything appear?"
    options: ["push is asynchronous", "It's the same object, so React sees no change", "A key is missing", "setCart needs a function"]
    answer: 2
    why: Create a new object with a new array.
:::

:::video
youtube_id: -yIsQPp31L0
title: "All 12 useState & useEffect Mistakes Junior React Developers Still Make in 2026"
channel: ByteGrad
minutes: 46
why: "A good list for checking your own code against. The chapters can be watched one by one."
:::

:::think
prompt: |
  In an email app, clicking on a mail opens it in the detail view. The state is `const [selected, setSelected] = useState<Mail | null>(null)`. Mails are reloaded every 30 seconds. Name two bugs that arise from this.
answer: |
  **One**: `selected` is a copy from the moment of the click. If the mail's marked as read elsewhere or gets a label, the list shows it, and the detail view doesn't. **Two**: if the mail's deleted, it disappears from the list, and the detail view goes on showing it, with a "Reply" button that leads nowhere. Both disappear with `const [selectedId, setSelectedId] = useState<string | null>(null)` and `const selected = mails.find(m => m.id === selectedId)`. Now there's one truth, and "not found" is a case that you can deal with on purpose. Better still, the ID's in the URL, `/mail/abc`. Then the back button works, you can open a mail in a new tab, and after reloading you're where you were.
:::
