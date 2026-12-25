---
title: "Design: search with suggestions"
level: advanced
minutes: 12
summary: It looks like an input field with a list. In it there are races, caching, keyboard operation and a screen reader. That's why it's asked so often.
outcomes:
  - Design an autocomplete from requirement to detail
  - Prevent outdated answers from overwriting newer ones
  - Describe the complete keyboard operation
key_points:
  - Debounce saves requests. Cancelling prevents wrong results. You need both.
  - A small cache per input makes deleting and retyping instant.
  - The focus stays in the field, and only the marking moves.
  - Enter without a selection searches for exactly what's been typed.
references:
  - {kind: docs, title: Combobox Pattern, url: "https://www.w3.org/WAI/ARIA/apg/patterns/combobox/", source: W3C, minutes: 19, why: "Every key, every role. Nobody knows it by heart, but you should know that it exists."}
  - {kind: video, title: Design Autocomplete / Typeahead, url: "https://www.youtube.com/watch?v=Ntmy-z-b4pk", source: Shivam Bhalla, minutes: 37, why: "The same task as a complete interview."}
  - {kind: docs, title: useDeferredValue, url: "https://react.dev/reference/react/useDeferredValue", source: react.dev, minutes: 26, why: "What React itself offers for this, and the difference from debounce."}
interview:
  - q: What's the difference between debounce and throttle?
    level: beginner
    a: Debounce waits until there's been quiet for a while, and then runs once. Suitable for a search field. Throttle runs at most once per period, even if it goes on and on. Suitable for scrolling or moving the mouse. With debounce and somebody who types without a pause, nothing happens for a long time, which you should know.
  - q: How do you make sure that the results fit the input?
    level: intermediate
    a: I cancel the previous request with an AbortController as soon as a new one starts. In addition I store the results under the query that they belong to, and only display those for the current one. With TanStack Query I get both, since the text is part of the query key and it hands me a signal.
---
At the baker's you say "I'd like a cro…", and the assistant is already reaching for the croissants. Then you say "…quette". A good assistant puts the croissant back immediately. A bad one hands it to you.

## Clarify

"Suggestions while typing in a tea shop. Public, many on the phone. A click leads to the tea, and Enter to the results page. At most eight suggestions. Popular searches when the field's empty. No typo correction in the browser, since the server does that."

```text
GET /api/suggest?q=ass&limit=8
→ { q: "ass", items: [{ id, name, kind: "tea" | "category", imageUrl }] }
```

That `q` comes back is a small trick: each answer says which question it belongs to.

## The journey of a letter

:::slides
title: Ada types "assam"
nodes:
  f: client 0,1.6 Field
  d: clock 4.6,1.6 Debounce | 150 ms
  c: cache 9.2,0 Cache | per text
  s: server 13.8,1.6 Server
  l: doc 9.2,3.2 List
frames:
  - title: The field reacts at once
    text: "Every letter appears immediately. Nothing about the search may ever slow down typing."
    links: ["f -> d"]
    hot: [f]
  - title: Wait for a moment
    text: "\"a\", \"as\", \"ass\" in quick succession: only one request, 150 ms after the last letter. Longer feels sluggish, shorter saves nothing."
    links: ["f ~> d"]
    hot: [d]
  - title: Already known?
    text: "If \"ass\" was asked a minute ago, it's in the cache. The list's there without a request. Very common when deleting and retyping."
    links: ["d ~> c", "c ~> l"]
    hot: [c]
  - title: Ask, and cancel the old
    text: "If a request's still running, it's cancelled. The answer goes into the cache under **its** text."
    links: ["d ~> s: q=assam", "s ~> l"]
    hot: [s]
  - title: Meanwhile
    text: "The old suggestions stay, slightly faded. Emptying and refilling the list with every letter would flicker."
    links: ["s -> l"]
    hot: [l]
:::

## Depth 1: the race

```tsx
function useSuggestions(text: string) {
  const q = useDebounced(text.trim().toLowerCase(), 150)
  return useQuery({
    queryKey: ['suggest', q],
    queryFn: ({ signal }) => fetchSuggestions(q, signal),
    enabled: q.length >= 2,
    staleTime: 60_000,
    placeholderData: keepPreviousData,
  })
}
```

Five lines, five decisions. `queryKey` with the text: an answer can **never** end up with the wrong input. `signal`: a request that's no longer needed is cancelled. `enabled`: with a single letter it's hardly worth it. `staleTime`: the cache for a minute. `placeholderData`: no flickering.

In an interview, be able to explain it without a library as well: an `AbortController` per request, a `Map` as the cache.

:::note
kind: warning
title: Debounce isn't protection against races
text: |
  A popular mistake. Debounce makes it **rarer**, and nothing more. If the network's slow, the answer to "ass" can still arrive after the one to "assam". Only cancelling or comparing solves that.
:::

## Depth 2: the keyboard

:::cards
title: Every key
items:
  - {front: "Arrow down / up", back: "Marks the next suggestion. The **focus stays in the field**, so that one can go on typing. aria-activedescendant tells a screen reader what's marked."}
  - {front: "Enter", back: "With a marking: open it. Without: search for what's been typed. **Never** automatically take the first one."}
  - {front: "Escape", back: "Closes the list. Pressed again, empties the field."}
  - {front: "Tab", back: "Closes the list and goes on. Doesn't select anything."}
  - {front: "While composing (Japanese, Chinese)", back: "There, Enter confirms the character. Check event.isComposing, or you'll send off half a word."}
:::

The field has `role="combobox"`, `aria-expanded` and `aria-controls`, the list `role="listbox"`, and each suggestion `role="option"`. An `aria-live` area says "6 suggestions". In real life: take a finished, tested combobox (React Aria, Base UI, Downshift), and build your looks round it.

And a classic with the mouse: `blur` on the field closes the list **before** the click on a suggestion arrives. Solution: `onPointerDown` with `preventDefault()` on the list, so that the field doesn't lose the focus.

## Small things that matter

- Mark what's new to the reader: **Ass**am. Build that from pieces of text, never with `dangerouslySetInnerHTML`.
- On error: **no** red message. Show nothing. The search with Enter still works. Suggestions are an extra.
- Search engines and measuring: did someone take a suggestion, and which position? How often is the list empty? Without that, nobody can improve it.
- The server also has to hold out. With 150 ms and 10,000 people typing, that's quickly several thousand requests a second. Popular beginnings go on the CDN: `Cache-Control: public, max-age=300`.

:::sort
prompt: Debounce, throttle or neither?
buckets: [Debounce, Throttle, Neither]
items:
  - {text: "Suggestions while typing", into: Debounce, why: "Only the last state counts."}
  - {text: "Work out the reading position while scrolling", into: Throttle, why: "It should follow along during the movement."}
  - {text: "Show the letter in the field", into: Neither, why: "Always at once."}
  - {text: "Save a draft automatically", into: Debounce, why: "After a pause. Plus once when leaving the page."}
  - {text: "Click on Buy", into: Neither, why: "Lock the button and use an idempotency key. Waiting would be the wrong tool."}
:::

:::quiz
questions:
  - q: "Suggestions for 'ass' appear although it says 'assam'. What's missing?"
    options: ["A longer debounce", "Cancelling, or assigning answers to their text", "More servers", "useMemo"]
    answer: 2
    why: A longer debounce only makes it rarer.
  - q: "Someone types 'green' and presses Enter, without having marked anything. What happens?"
    options: ["The results page for 'green'", "The first suggestion opens", "Nothing", "The list closes"]
    answer: 1
    why: They searched for what they typed. Everything else is a surprise.
  - q: "Where's the focus when going through with the arrow keys?"
    options: ["On the suggestion", "On the page", "In the text field", "On the list"]
    answer: 3
    why: So typing can continue. The marking is communicated with aria-activedescendant.
:::

:::video
youtube_id: Ntmy-z-b4pk
title: Design Autocomplete / Typeahead - Frontend System Design Guide
channel: Shivam Bhalla
minutes: 37
why: "Do it yourself first, on paper with a timer. Then compare."
:::

:::think
prompt: |
  The product team would like "instant results": instead of eight suggestions, the entire results page changes with each letter, with pictures and filters. What changes in your design?
answer: |
  **Weight.** One answer is now 50 KB with 24 pictures, not 2 KB. So wait longer (250 to 300 ms), and only load pictures once it's been quiet. **URL.** The text belongs in the address so that one can share and go back, but with `replaceState`: if each letter became an entry of its own, one would have to press back five times. On Enter, make a real entry. **Rendering.** The field and the results have to be separated, `useDeferredValue` or a transition, so that typing remains smooth while 24 cards render. **Screen reader.** Don't read out everything, just "24 results", and only after a pause. **Jumping.** If the number of hits changes, the page mustn't jump about under the finger. And a question back: is it really better? On a phone the keyboard covers half of it anyway. I'd test it against good suggestions, and measure who finds more.
:::
