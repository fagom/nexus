---
title: When React renders, and when it's too much
level: advanced
minutes: 12
summary: Rendering is normal and usually cheap. Learn what triggers it, how to find the one expensive place, and what the React Compiler now does for you.
outcomes:
  - Predict which components render after a change
  - Find a slow place with the profiler instead of guessing
  - Restructure before memoising
key_points:
  - If a component renders, so do all its children. Props don't matter for that.
  - Render isn't the same as DOM change.
  - Move state down, or pass contents as children. That often makes memo unnecessary.
  - The React Compiler memoises for you, if your components are pure.
references:
  - {kind: article, title: Why React Re-Renders, url: "https://www.joshwcomeau.com/react/why-react-re-renders/", source: Josh W. Comeau, why: "Clears up the most stubborn misunderstandings, with things to click."}
  - {kind: docs, title: React Compiler, url: "https://react.dev/learn/react-compiler", source: react.dev, minutes: 3, why: "How to introduce it, step by step or all at once."}
  - {kind: docs, title: Render and Commit, url: "https://react.dev/learn/render-and-commit", source: react.dev, minutes: 11, why: "The basics, briefly and officially."}
  - {kind: video, title: "React Compiler Explained in 3 Minutes", url: "https://www.youtube.com/watch?v=40osg7LoShc", source: Better Stack, minutes: 4, why: "What happens to your code, with a before and after."}
interview:
  - q: When does a component re-render?
    level: intermediate
    a: When its own state changes, when its parent renders, or when a context that it reads changes. Changed props aren't a cause of their own, as they can only change when the parent renders. If I use memo, React skips a child whose props are the same according to a shallow comparison.
  - q: What's the difference between useMemo, useCallback and memo?
    level: intermediate
    a: useMemo remembers a calculated value, useCallback a function, and memo the result of an entire component as long as its props are the same. Without memo on the child, useCallback usually achieves nothing. With the React Compiler I hardly write any of them by hand any more.
---
The boss of a kitchen calls "New order!", and everyone looks up briefly. Most see at once that it doesn't concern them, and go on. That costs hardly anything.

It only becomes a problem if someone starts to recalculate the entire stock with every call. Then it's no use telling everyone to look up less often. You talk to that **one** person.

## What sets off rendering

Three things, and only three:

1. The component's **own state** changes.
2. Its **parent** renders.
3. A **context** that it reads changes.

:::slides
title: One keystroke
nodes:
  p: service 0,1.7 Page | text
  s: client 6,0 Search field
  l: doc 6,1.7 List | 2,000 rows
  f: doc 6,3.4 Footer
  r: doc 12,1.7 Rows
frames:
  - title: The state is at the top
    text: "The text in the search field is in the page. With each letter, the page renders, and with it **everything** below: list, rows, footer."
    links: ["p ~> s", "p ~> l", "p ~> f", "l ~> r"]
    hot: [p]
  - title: Hardly anything happens in the DOM
    text: "React compares and changes only the field. But your functions ran all the same, 2,000 rows included."
    links: ["p -> s", "p -> l", "l -> r"]
    hot: [r]
  - title: Moved down
    text: "If only the search field needs the text, let it live there. Then only the search field renders. Without memo, without anything."
    links: []
    hot: [s]
:::

The stubborn misunderstanding: "It renders because its props have changed." No. It renders because the **parent** renders, whether the props are the same or not. (Only `memo` makes the comparison count.)

And: rendering isn't painting. If a function's run and the result is the same, React doesn't touch the DOM.

## First measure

React DevTools, tab **Profiler**, record, type one letter, stop. You see bars: who rendered, how long, and why.

:::sort
prompt: Is that a problem?
buckets: [Leave it, Look into it]
items:
  - {text: "40 components render in 2 ms altogether", into: Leave it, why: "One picture has 16 ms."}
  - {text: "Typing a letter takes 180 ms", into: Look into it, why: "It's noticeable. From about 50 ms on, it feels sluggish."}
  - {text: "The footer renders with every click", into: Leave it, why: "Unnecessary, but it costs nothing."}
  - {text: "One component needs 90 ms alone", into: Look into it, why: "That's the one person in the kitchen."}
:::

Always measure with a **production build**. In development, React is several times slower.

## First rebuild

:::compare
tabs:
  - label: Move state down
    text: |
      ```tsx
      function Page() {
        return <><SearchBox /><BigList /></>     // the text lives in SearchBox
      }
      ```
      Works if nobody else needs the value.
  - label: Pass as children
    text: |
      ```tsx
      function Collapsible({ children }) {
        const [open, setOpen] = useState(false)
        return <section>{open && children}</section>
      }
      <Collapsible><BigList /></Collapsible>
      ```
      `BigList` was created **outside**. If `open` changes, it's the same element, and React skips it.
  - label: Render less
    text: |
      Nobody can see 2,000 rows at the same time. A **virtual list** only creates the 20 visible ones. That beats every kind of remembering.
  - label: Later
    text: |
      ```tsx
      const deferred = useDeferredValue(text)
      const rows = useMemo(() => filter(all, deferred), [all, deferred])
      ```
      The field reacts at once, and the list follows. React can break off this second render if the next letter arrives.
:::

## Then memoise, or have it done

By hand it looks like this:

```tsx
const Row = memo(function Row({ tea, onAdd }: Props) { ... })

const handleAdd = useCallback((id: string) => dispatch({ type: 'added', id }), [])
const sorted = useMemo(() => teas.toSorted(byPrice), [teas])
```

It's a **chain**. `memo` compares props by address. A single `style={{ margin: 4 }}` or `onAdd={() => ...}`, and it's different each time, so `memo` compares for nothing. That's why it was so easy to get wrong.

Since October 2025 there's been the **React Compiler** in version 1.0. It runs when building, and inserts the remembering by itself, more finely than anybody would by hand:

:::note
kind: tip
title: With the compiler
text: |
  Write simple code without `useMemo`, `useCallback` and `memo`. The condition is that your components stick to the rules: pure when rendering, never changing props or state. If something breaks them, the compiler leaves that component out, and the ESLint plugin shows you where. New projects switch it on straight away, and old ones directory by directory.
:::

It doesn't take everything off your hands. A list of 10,000 rows is still 10,000 rows. State that's too high up still sets off a lot. And an expensive calculation is still expensive the first time.

:::cards
title: Context as a cost trap
items:
  - {front: "value={{ user, setUser }}", back: "A new object with each render of the provider, so everyone who reads it renders. Without the compiler: useMemo around it."}
  - {front: "One large context for everything", back: "The theme changes, and the basket renders. Divide by what changes together."}
  - {front: "Something that changes 60 times a second", back: "Doesn't belong in context. A store with selectors (Zustand), or a ref."}
:::

:::quiz
questions:
  - q: "The parent renders, the child's props are exactly the same, no memo and no compiler. Does the child render?"
    options: ["Yes", "No, the props are the same", "Only in development", "Only with a key"]
    answer: 1
    why: Children render along with their parent. It's memo that brings in the comparison.
  - q: "Typing in a field is slow since a large list renders along. Which attempt comes first?"
    options: ["useCallback everywhere", "A different framework", "Turning off StrictMode", "Moving the state of the field to where it's needed"]
    answer: 4
    why: Then the list isn't affected at all. Costs nothing and can't be forgotten.
  - q: "<Row onAdd={() => add(tea.id)} /> with memo(Row), without the compiler. Does memo help?"
    options: ["Yes, always", "No, the function's new with each render", "Only with keys", "Only in production"]
    answer: 2
    why: Compared by address, it's always different. The compiler would remember the function too.
:::

:::video
youtube_id: 40osg7LoShc
title: React Compiler Explained in 3 Minutes (Goodbye, re-renders)
channel: Better Stack
minutes: 4
why: "Shows what's produced from a normal component. Then it stops looking like magic."
:::

:::think
prompt: |
  A dashboard gets new prices by WebSocket 20 times a second. There are 300 cells, and everything stutters. The state is one big object in a context. What's your order of steps?
answer: |
  **First**, collect: nobody reads 20 values a second. Gather the messages in a ref, and pass them on once per picture with `requestAnimationFrame`, or simply four times a second. That's already a factor of five. **Second**, only touch what changes: a store with selectors, `usePrice(symbol)`, so that a cell only renders if **its** price is different. With the one context, all 300 render, even if a single one's changed. **Third**, look at which cells are visible at all. **Fourth**, look at the profiler again: perhaps it isn't React but the flashing animation that changes `box-shadow`, or a chart being drawn completely anew each time. Memoising by hand would come only after that. And ask the product side: do the numbers have to flicker? A calm display that updates every second is often easier to read, and that solves everything at once.
:::
