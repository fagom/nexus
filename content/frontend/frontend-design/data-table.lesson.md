---
title: "Design: a table with 100,000 rows"
level: advanced
minutes: 12
summary: Sorting, filtering, selecting, editing, and all of it without stuttering. The decisions are who does the calculating, and how many rows really exist.
outcomes:
  - Decide whether the browser or the server sorts and filters
  - Explain virtualisation, including its price
  - Design selection and actions for more rows than are loaded
key_points:
  - Only render what's visible.
  - If not everything's loaded, only the server can sort.
  - The state of the table belongs in the URL.
  - "\"Select all\" is a rule, not a list of IDs."
references:
  - {kind: docs, title: TanStack Virtual, url: "https://tanstack.com/virtual/latest", source: TanStack, minutes: 5, why: "The usual library for virtual lists."}
  - {kind: article, title: Virtualize large lists with react-window, url: "https://web.dev/articles/virtualize-long-lists-react-window", source: web.dev, why: "The idea with pictures. Older, but the principle's the same."}
  - {kind: docs, title: Grid Pattern, url: "https://www.w3.org/WAI/ARIA/apg/patterns/grid/", source: W3C, minutes: 17, why: "How a table that can be edited is operated by keyboard."}
  - {kind: video, title: "Let's Build a VIRTUALIZED LIST from Scratch in React.js", url: "https://www.youtube.com/watch?v=Yz4eK-4LKXg", source: Raj tries ai, minutes: 13, why: "Once built by yourself, you'll never forget it."}
interview:
  - q: How does a virtual list work?
    level: intermediate
    a: The container has the height of the entire list, so the scroll bar is right. From the scroll position and the row height I work out which rows are visible, and render only those plus a few above and below, shifted to the right place. That way, there are always around 30 rows in the DOM, no matter how many exist. Difficulties are differing heights, searching in the page, and screen readers, which need aria-rowcount and aria-rowindex.
  - q: When do you sort in the browser and when on the server?
    level: intermediate
    a: If all the data are in the browser anyway, a few thousand rows, then there, as it's instant. As soon as only part is loaded, it has to be on the server, because otherwise I'd only be sorting the page that happens to be there. That also needs an index in the database, and an unambiguous second criterion so that paging is stable.
---
You're looking at a landscape from a train. Outside there are 400 kilometres of it. In your window there's always just one section.

Nobody would think of building all 400 kilometres in the carriage. But a naive table does.

## Clarify

"Orders for employees in an office. Up to 100,000 rows. Sort, filter, select several and change their status. On a monitor, all day. Numbers must be right."

The next question is the most important: **what do people do with it?** Hardly anyone reads 100,000 rows. They look for **one**, or for all those with a problem. So good filters and a search may bring more than perfect scrolling.

## Who does the calculating?

:::compare
tabs:
  - label: All in the browser
    text: |
      Up to a few thousand rows. Load once, and then sorting and filtering are instant, without a network.

      The simplest solution. If it's enough, stop here.
  - label: All on the server
    text: |
      ```text
      GET /api/orders?status=open&sort=-createdAt,id&cursor=...&limit=100
      ```
      For any quantity. Every change is a request, so 100 to 300 ms with a waiting state. Needs suitable indexes.
  - label: A mixture
    text: |
      Load the filtered result on the server, and if it's small, go on in the browser.

      Best of both, with twice the logic. Only if it's really needed.
:::

The trap: 100 rows are loaded, and you sort them **in the browser** by amount. Then the user sees "the largest order", and it's only the largest of the first 100. That isn't a flaw in appearance but a wrong answer.

`sort=-createdAt,id`: the second criterion makes the order unambiguous. Without it, rows with the same time swap places between two pages.

## Only what's visible

:::slides
title: 100,000 rows, 30 in the DOM
nodes:
  d: db 0,1.6 Data | 100,000
  w: gateway 5,1.6 Window | row 5,000 to 5,020
  r: doc 10,1.6 DOM | 30 rows
  s: client 15,1.6 Screen
frames:
  - title: The full height
    text: "An empty container with 100,000 × 36 = 3.6 million pixels. So the scroll bar is right. There's nothing in it."
    links: ["d -> w"]
    hot: [d]
  - title: Which are visible?
    text: "Scroll position 180,000 / 36 = row 5,000. The window's 720 high, so 20 rows. Plus 5 above and below as a buffer."
    links: ["d ~> w"]
    hot: [w]
  - title: Only these exist
    text: "30 rows are created and pushed to 180,000 pixels with transform. If you scroll on, the elements get new contents."
    links: ["w ~> r"]
    hot: [r]
  - title: The price
    text: "Ctrl+F finds only the 30. Printing as well. A screen reader needs aria-rowcount and aria-rowindex. If one scrolls very quickly, it flashes white."
    links: ["r ~> s"]
    hot: [s]
:::

And there's a limit that surprises people: browsers don't allow elements of any height at all. Depending on the browser, it's over at some 17 to 33 million pixels. At 36 pixels a row, that's about half a million rows.

That's why there's a legitimate alternative: **pages** with 50 or 100 rows. No virtualisation, Ctrl+F works, and one can say "it's on page 3". For office software, often the better choice.

## State in the URL

`/orders?status=open&sort=-amount&q=ada`. Then one can send a colleague the view, bookmark it ("my open ones"), and after looking at an order, back leads to the **same** list. Column widths and hidden columns are personal and belong in the profile or in `localStorage`.

## Selecting

This is where many designs fall down.

:::cards
title: Questions that somebody has to answer
items:
  - {front: "\"Select all\": the 50 visible ones or all 8,412?", back: "Both, clearly separated: \"50 selected. Select all 8,412 that match this filter?\""}
  - {front: "How do you send 8,412 IDs?", back: "You don't. You send the **rule**: { filter: ..., except: [...] }. The server carries it out."}
  - {front: "And if new ones have arrived in the meantime?", back: "Send the time of the view along too, or show a number and have it confirmed. \"Archive 8,412 orders\" may only affect those."}
  - {front: "Three of 8,412 fail", back: "Report which and why. Never just \"Error\". And that takes time, so it's a job in the background with progress."}
:::

## Editing

One cell, saved on leaving, shown optimistically. What if somebody else has changed the same order in the meantime? Send the **version** along that you've seen: `If-Match: "v7"`. If the server has v8 already, the answer's 412, and you show both. Without this the last one wins silently, and the first person's work is gone.

With new data from outside: values may update, but **rows mustn't leap** while somebody's working. "4 changes, refresh?" is more pleasant than a table that re-sorts itself under the mouse.

:::sort
prompt: Where does it live?
buckets: [URL, Personal setting, Only in memory]
items:
  - {text: "Filter and sorting", into: URL, why: "That's the view. It should be shareable."}
  - {text: "Column widths", into: Personal setting, why: "Each to their own, permanently."}
  - {text: "Selected rows", into: Only in memory, why: "Applies to this moment. A selection from yesterday would be dangerous."}
  - {text: "Which columns are hidden", into: Personal setting, why: "Or a saved view that a team shares."}
:::

## Built properly

`<table>`, `<th scope="col">`, `aria-sort="descending"` on the sorted column, and the sort trigger is a `<button>` in it. Numbers right-aligned with `font-variant-numeric: tabular-nums`, so that the digits stand under one another. The header stays with `position: sticky`. And **export as CSV**: sooner or later somebody will want it in Excel, and then please on the server and with the current filter.

:::quiz
questions:
  - q: "100 of 50,000 rows are loaded. The user sorts by amount. Where?"
    options: ["In the browser, that's quicker", "Not at all", "In a web worker", "On the server"]
    answer: 4
    why: Otherwise you'd only be sorting the 100 that happen to be there, and that would be a wrong answer.
  - q: "What does a virtual list lose?"
    options: ["Searching in the page for rows that aren't visible", "The scroll bar", "The colours", "Sorting"]
    answer: 1
    why: They aren't in the DOM. So offer a search of your own.
  - q: "\"Archive all 8,412\". What do you send?"
    options: ["8,412 single requests", "A list with 8,412 IDs", "The filter as a rule, plus exceptions", "Only the visible ones"]
    answer: 3
    why: It's small, and the server can carry it out as one job.
:::

:::video
youtube_id: Yz4eK-4LKXg
title: Let's Build a VIRTUALIZED LIST from Scratch in React.js
channel: Raj tries ai
minutes: 13
why: "After this, the library isn't a mystery any more. For real tables, still take the library."
:::

:::think
prompt: |
  The table's slow. A colleague wants to put in virtualisation. You look at the profiler: 200 rows, 14 columns, and with each keystroke in the filter it takes 240 ms. Is virtualisation the answer?
answer: |
  200 rows aren't many. 2,800 cells in 240 ms is nearly 0.1 ms per cell, so there's something **in the cells**. Candidates: each has its own tooltip component with a listener, creates `new Intl.NumberFormat()` anew each time (which is surprisingly expensive, so create it once outside), or calls a context. Look at which bar in the profiler is the widest, and mend that. Second, the reason: **why** does everything render with each letter? If the filter text is in the page, `useDeferredValue` separates typing from the list. Virtualisation would reduce the 240 ms to around 30, and so hide the problem, but in return you'd lose Ctrl+F, printing and simplicity. For 200 rows, that's a poor exchange. It's right when the **number** is the problem, and not when each single one is too expensive.
:::
