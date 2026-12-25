---
title: Effects, and why you rarely need them
level: advanced
minutes: 12
summary: useEffect connects a component with something outside React. It isn't there for reacting to changes, though it's used for that all the time.
outcomes:
  - Decide whether an effect is right at all
  - Write an effect that cleans up after itself
  - Understand the dependency list instead of outwitting it
key_points:
  - An effect is for synchronising with something that isn't React.
  - Calculations belong in rendering, and reactions to a click in the handler.
  - Every effect that begins something has to end it again.
  - The dependencies describe the code. You don't choose them.
references:
  - {kind: docs, title: You Might Not Need an Effect, url: "https://react.dev/learn/you-might-not-need-an-effect", source: react.dev, minutes: 67, why: "Twelve cases without an effect, each with the better version. Read it twice a year."}
  - {kind: article, title: A Complete Guide to useEffect, url: "https://overreacted.io/a-complete-guide-to-useeffect/", source: Dan Abramov, why: "Long, and worth it. After that, you'll have understood it for good."}
  - {kind: video, title: "You might not need useEffect() ...", url: "https://www.youtube.com/watch?v=V1f8MOQiHRw", source: Academind, minutes: 22, why: "Goes through the most common unnecessary effects and rebuilds them."}
interview:
  - q: When do you use useEffect?
    level: intermediate
    a: When I have to keep something outside React in step with the state, such as a WebSocket connection, a map library, a browser event or the title of the page. Not for derived values, which I calculate while rendering, and not for reactions to something the user did, which go in the event handler. For fetching data I use a library or the framework.
  - q: Your effect runs in an endless loop. What do you check?
    level: intermediate
    a: Whether it sets a state that's in its own dependencies, or whether an object or a function is in the list that's created anew with each render. Then I'd first ask whether the effect's needed. Otherwise I move the object into the effect or pass only the primitive values.
---
A thermostat keeps the heating in step with the number on the dial. If you turn it, it adjusts. If you move out, somebody switches it off.

That's an **effect**: it keeps something **outside** in step with what's **inside**. If there's nothing outside, you don't need a thermostat.

## What it's meant for

```tsx
useEffect(() => {
  const conn = connect(roomId)       // begin
  conn.on('message', onMessage)
  return () => conn.close()          // end
}, [roomId])
```

:::slides
title: The life of an effect
nodes:
  c: service 0,1.5 Component | room A
  e: gateway 5.4,1.5 Effect
  a: server 10.8,0 Room A
  b: server 10.8,3 Room B
frames:
  - title: Appears
    text: "First the page is painted, then the effect runs. It connects to room A."
    links: ["c -> e", "e ~> a"]
    hot: [a]
  - title: "roomId becomes B: tidy up first"
    text: "React first runs the function that you **returned**, with the old values. The connection to A is closed."
    links: ["e ..> a: close"]
    hot: [a]
  - title: And begin again
    text: "Then the effect runs with the new values."
    links: ["c -> e", "e ~> b"]
    hot: [b]
  - title: Disappears
    text: "The component's removed, and it's tidied up once more. If the return is missing, connections pile up."
    links: ["e ..> b: close"]
    hot: [e]
:::

In development, React does the following in StrictMode when a component appears: run the effect, tidy up, run it again. If that breaks something, the tidying up is missing. People then look for ways to switch this off. Better to be thankful for it.

## What it isn't meant for

:::compare
tabs:
  - label: Deriving a value
    text: |
      ```tsx
      // Not like this
      useEffect(() => { setFull(first + ' ' + last) }, [first, last])
      // But like this
      const full = first + ' ' + last
      ```
      The effect renders twice, and for a moment the page shows the old value.
  - label: Reacting to a click
    text: |
      ```tsx
      // Not like this
      useEffect(() => { if (submitted) send(form) }, [submitted])
      // But like this
      async function handleSubmit() { await send(form) }
      ```
      The **handler** knows what happened. The effect only sees that some value's different, and perhaps it sends twice.
  - label: Resetting on change
    text: |
      ```tsx
      // Not like this
      useEffect(() => { setDraft('') }, [userId])
      // But like this
      <Editor key={userId} />
      ```
      A new key, a new component, fresh state.
  - label: Informing the parent
    text: |
      ```tsx
      // Not like this
      useEffect(() => { onChange(value) }, [value])
      // But like this
      function update(v) { setValue(v); onChange(v) }
      ```
      Both in the same event, one render.
:::

The test question: **why should this code run?** Because the user did something → handler. Because the component is **visible** → effect. Because a value can be calculated → neither.

:::sort
prompt: Where does it belong?
buckets: [Effect, Handler, Render]
items:
  - {text: "Send an order after clicking on Buy", into: Handler, why: "Because of an action."}
  - {text: "Listen for the size of the window", into: Effect, why: "The browser is outside React. Unsubscribe in the return."}
  - {text: "Sort a list by price", into: Render, why: "Calculated."}
  - {text: "Start and destroy a map library in a div", into: Effect, why: "Someone else's system."}
  - {text: "Show \"Saved\" after saving", into: Handler, why: "It follows from the action."}
:::

## The dependency list

`[roomId]` means "run again if `roomId` differs". The list isn't a wish but a **description**: everything from the component that the effect uses goes in it. The linter (`react-hooks/exhaustive-deps`) knows that better than you do.

If you leave something out in order to have it run less often, you get a **stale closure**: the effect goes on using the values from the past.

If it runs too often, change the **code**, not the list:

- An object as a dependency is new with each render. Create it **inside** the effect, or use single values from it.
- `setCount(c => c + 1)` instead of `setCount(count + 1)`, then `count` isn't needed any more.
- You want to **read** a value without reacting to it? That's what `useEffectEvent` is for, since React 19.2:

```tsx
const onMessage = useEffectEvent((msg: Message) => {
  if (!muted) playSound()        // always the current muted
})
useEffect(() => {
  const conn = connect(roomId)
  conn.on('message', onMessage)
  return () => conn.close()
}, [roomId])                     // muted doesn't reconnect
```

## Fetching data by hand

If you have to do it, at least do it properly:

```tsx
useEffect(() => {
  const ctrl = new AbortController()
  fetch(`/api/teas?q=${encodeURIComponent(q)}`, { signal: ctrl.signal })
    .then(r => r.ok ? r.json() : Promise.reject(new Error(String(r.status))))
    .then(setTeas)
    .catch(e => { if (e.name !== 'AbortError') setError(e) })
  return () => ctrl.abort()
}, [q])
```

Without `abort`, an old answer can overwrite a newer one. And there's still no cache, no loading state, no repetition, no tidying up of the error on the next attempt. Every component would need all of that. Precisely for this reason the next lesson but one exists.

:::cards
title: Related hooks
items:
  - {front: "useLayoutEffect", back: "Runs **before** painting. Only for measuring and immediately adjusting, a tooltip for instance. Otherwise it delays the picture."}
  - {front: "useRef", back: "A box for a value that shouldn't trigger rendering, or for a DOM element."}
  - {front: "useSyncExternalStore", back: "For reading from a source outside React, for example navigator.onLine. Cleaner than effect plus state."}
  - {front: "A hook of your own", back: "useOnlineStatus(). Effects that can't be avoided belong in one, with a name that says what it's for."}
:::

:::quiz
questions:
  - q: "useEffect(() => setTotal(sum(items)), [items]). What's better?"
    options: ["useLayoutEffect", "An empty list", "Calculating const total = sum(items) while rendering", "A global store"]
    answer: 3
    why: It's derived. The effect costs a second render and shows something old for a moment.
  - q: "When does the function returned by an effect run?"
    options: ["Before the next run of the effect, and on removal", "Only when closing the browser", "Immediately", "After each click"]
    answer: 1
    why: Always with the values of the run that it belongs to.
  - q: "The linter wants muted in the list, but then the chat reconnects. What do you do?"
    options: ["Switch off the rule", "Leave out the list", "Put muted in localStorage", "Read muted in a useEffectEvent"]
    answer: 4
    why: There it's always up to date without being a reason to run again.
:::

:::video
youtube_id: V1f8MOQiHRw
title: "You might not need useEffect() ..."
channel: Academind
minutes: 22
why: "Look at the effects in your own project afterwards. Usually half of them can go."
:::

:::think
prompt: |
  In your project there's this chain: effect A loads the user and sets `user`. Effect B reacts to `user` and sets `country`. Effect C reacts to `country` and loads `prices`. Describe what the user sees, and how you'd clear it up.
answer: |
  Four renders one after another, and in between half-finished states: a page with a name but without a country, then a country with the prices of the one before. In addition a **waterfall**: the prices only begin when the user's there and everything's been rendered twice. And if somebody adds a fourth effect, nobody understands any more what sets off what. Clearing up: `country` is **derived**, `const country = user?.address.country ?? 'IE'`, so B disappears. A and C are loading data and belong in queries, `useQuery(['user'])` and `useQuery(['prices', country], { enabled: !!user })`. Best of all the server answers in **one** go, as it knows the user and so the country as well, and then the waterfall has gone too. From three effects none are left. Chains of effects are nearly always a sign that somebody's rebuilding a calculation with events.
:::
