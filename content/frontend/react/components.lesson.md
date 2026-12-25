---
title: Components and props
level: intermediate
minutes: 11
summary: A React component is a function from data to a description of the page. You say what it should look like, and React sees to the differences. That sentence explains nearly everything.
outcomes:
  - Divide a page into components sensibly
  - Use props, children and lists correctly
  - Explain what a key is for
key_points:
  - The page is the result of a function. You change data, never the page.
  - Data flows down through props, and events go back up.
  - A key gives each item in a list an identity that stays the same.
  - Rendering must be pure. The same input, the same output, nothing on the side.
references:
  - {kind: docs, title: Quick Start, url: "https://react.dev/learn", source: react.dev, minutes: 22, why: "80 percent of everyday React on one page."}
  - {kind: docs, title: Thinking in React, url: "https://react.dev/learn/thinking-in-react", source: react.dev, minutes: 31, why: "From a sketch to components, step by step. The most important page in the documentation."}
  - {kind: docs, title: Render and Commit, url: "https://react.dev/learn/render-and-commit", source: react.dev, minutes: 11, why: "What happens between your function and the DOM."}
interview:
  - q: What are keys for, and why is the index usually a bad one?
    level: beginner
    a: React uses the key to recognise which item is which when the list changes. If I use the index and insert something at the front, then all the indices shift, and React thinks the items have got new contents. State such as typed text or focus stays at the position instead of moving along with the item. A stable ID from the data is right. The index is fine if the list never changes.
  - q: What's the virtual DOM?
    level: beginner
    a: The result of rendering, a tree of plain objects that describes the page. React compares the new one with the previous one and only changes in the real DOM what's different. It isn't faster than well-aimed changes by hand. The benefit is that I describe the result and don't have to work out the steps.
---
You can direct a taxi driver in two ways. "Left, second right, past the church." Or: "To the station, please."

Older frontend code gives directions: find the element, add a class, remove the text, insert a row. React wants to be told the destination: "This is what the page looks like with these data." It works out the way itself.

## A function

```tsx
type TeaCardProps = { tea: Tea; onAdd: (id: string) => void }

function TeaCard({ tea, onAdd }: TeaCardProps) {
  return (
    <article className="card">
      <h3>{tea.name}</h3>
      <p>{formatPrice(tea.price)}</p>
      {tea.soldOut
        ? <p>Sold out</p>
        : <button onClick={() => onAdd(tea.id)}>Add</button>}
    </article>
  )
}
```

The part that looks like HTML is **JSX**. It becomes function calls, and the result is an ordinary object: "an article, in it a heading ...". Nothing's been painted yet.

**Props** are the arguments. They're for reading only. A component that wants to change something calls a function that it's been given: data flows **down**, events go **up**.

:::slides
title: From click to picture
nodes:
  s: db 0,1.4 State
  f: service 4.8,1.4 Your functions
  t: doc 9.6,1.4 Description | tree
  d: client 14.4,1.4 DOM
frames:
  - title: Something changes
    text: "A click changes the state. You don't touch the page yourself."
    links: ["d ~> s: click"]
    hot: [s]
  - title: Render
    text: "React calls your functions, with the new data. A new description comes out."
    links: ["s ~> f", "f ~> t"]
    hot: [t]
  - title: Compare
    text: "Old description next to new one. The heading's the same, the price is different."
    links: ["f -> t"]
    hot: [t]
  - title: Commit
    text: "Only this one text is changed in the DOM. Everything else stays: scroll position, focus, a video that's playing."
    links: ["t ~> d: 1 change"]
    hot: [d]
:::

## Pure, please

Because React decides **when** and **how often** it calls your function, it mustn't do anything on the side:

```tsx
let n = 0
function Bad() {
  n++                                  // changes something outside
  document.title = 'Teas'              // likewise
  return <p>{Math.random()}</p>        // different every time
}
```

Calculating is allowed, as is changing something that you've only just created inside. Everything else belongs in event handlers or, rarely, in an effect. In development, `<StrictMode>` calls every component **twice**. That isn't a bug. It's meant to show you exactly this mistake.

## Lists and keys

```tsx
{teas.map(tea => <TeaCard key={tea.id} tea={tea} onAdd={add} />)}
```

:::compare
tabs:
  - label: key={tea.id}
    text: |
      A new tea comes in at the top. React sees: c is new, a and b are known. It inserts **one** element. What you've typed in a field in b stays with b.
  - label: key={index}
    text: |
      A new tea comes in at the top. Item 0 was a and is now c. Item 1 was b, now a. React keeps the elements **in position** and only exchanges the texts. The text you'd typed in is now beside the wrong tea.
  - label: key={Math.random()}
    text: |
      Each time everything's new. All of it is thrown away and created again, along with all the state and the focus. The worst of all.
:::

A key works outside lists too, as a trick: `<ProfileForm key={user.id} user={user} />`. If the user changes, it's a **different** form, with fresh state. You save yourself an effect for resetting.

## How to divide it up

One component per **idea**, not per 50 lines. Good reasons for a new one:

:::sort
prompt: A component of its own?
buckets: ["Yes", "Not yet"]
items:
  - {text: "A price display with a struck-through old price, in four places", into: "Yes", why: "One rule, one place."}
  - {text: "Three lines of JSX that are only used here", into: "Not yet", why: "It'd only mean jumping about."}
  - {text: "A search field with its own state in a large page", into: "Yes", why: "Then only the search field renders when typing."}
  - {text: "Two cards that look alike by chance, but mean different things", into: "Not yet", why: "Soon they'll differ, and you'd have a component with ten switches."}
:::

If a component has got props such as `showHeader`, `hideFooter`, `isCompact`, `variant2`, take the opposite path: **put it together from outside**.

```tsx
<Card>
  <Card.Title>Assam</Card.Title>
  <Price amount={450} />
  <Button>Add</Button>
</Card>
```

`children` is the most flexible prop there is. The card decides about the frame, and the user of the card about the contents. It also saves you passing props down through five levels.

:::cards
title: Small traps
items:
  - {front: "{count && <Badge />}", back: "If count is 0, a **0** appears on the page. Write count > 0 && ..."}
  - {front: "onClick={save()}", back: "Calls save when rendering. Without brackets: onClick={save}, or () => save(id)."}
  - {front: "A component defined within another", back: "With each render it's a new type. React throws away everything below it, including its state. Always define at the top level."}
  - {front: "{user}", back: "\"Objects are not valid as a React child.\" Show a field, not the object."}
:::

:::quiz
questions:
  - q: "A list is sorted, and texts typed in fields end up with the wrong entry. Cause?"
    options: ["StrictMode", "The index is used as key", "Too many components", "A missing useEffect"]
    answer: 2
    why: The state hangs on the position instead of on the item.
  - q: "Why does React call my component twice in development?"
    options: ["A bug in React", "Because of the props", "Because of TypeScript", "StrictMode wants to reveal impure components"]
    answer: 4
    why: A pure function doesn't mind. In production it's called once.
  - q: "How does a child change something in its parent?"
    options: ["It calls a function that it's received as a prop", "It changes the props", "With document.querySelector", "Not at all"]
    answer: 1
    why: Data goes down, and events go up.
:::

:::read
title: Thinking in React
url: https://react.dev/learn/thinking-in-react
source: react.dev
minutes: 31
why: "Read it with a sketch of your own page beside you, and draw the boxes in it."
:::

:::think
prompt: |
  A colleague builds a `<Table>` with 27 props: `sortable`, `onSort`, `renderHeader`, `hideColumns`, `footerText`, `loadingText` ... Each team that uses it asks for another one. What's going wrong, and how do you get out of it?
answer: |
  The table's supposed to **know** everything that anyone could ever want. So each wish lands in the same file, and every combination of 27 switches is a state that nobody's tested. The way out is turning it round. The table offers building blocks, `Table`, `Row`, `Cell`, `SortButton`, and the teams put them together. Whoever wants a footer writes a footer. What remains shared is the looks, the accessibility, and perhaps a hook `useSort(rows)` with the logic. For the 80 percent who want something normal, there's additionally **one** ready-made simple table built from the same blocks. You'll recognise a good division by the fact that new wishes can be met **without** changing the shared file. Don't rebuild everything at once, but put the new one beside it, and move over page by page.
:::
