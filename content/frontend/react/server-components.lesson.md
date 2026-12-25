---
title: Server components and rendering
level: advanced
minutes: 13
summary: Where is the HTML made, and which code reaches the browser? Four ways of delivering a page, and what React Server Components change about it.
outcomes:
  - Distinguish client rendering, server rendering, static pages and server components
  - Put the "use client" border in a sensible place
  - Name the security traps of server functions
key_points:
  - Server components run only on the server. Their code never gets to the browser.
  - "\"use client\" marks a border, and everything below it goes along."
  - Hydration connects finished HTML with your code. Until then it's a picture.
  - A server function is a public endpoint. Check permissions in it.
references:
  - {kind: article, title: Making Sense of React Server Components, url: "https://www.joshwcomeau.com/react/server-components/", source: Josh W. Comeau, why: "The best introduction, with drawings and without assuming anything."}
  - {kind: article, title: The Two Reacts, url: "https://overreacted.io/the-two-reacts/", source: Dan Abramov, minutes: 20, why: "Why some components belong with the data, and others with the user."}
  - {kind: docs, title: Server Components, url: "https://react.dev/reference/rsc/server-components", source: react.dev, minutes: 17, why: "The reference."}
  - {kind: article, title: Critical Security Vulnerability in React Server Components, url: "https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components", source: react.dev, why: "What went wrong in December 2025, and which versions are repaired."}
interview:
  - q: What's the difference between server-side rendering and server components?
    level: advanced
    a: SSR turns the page into HTML on the server for the first view, but all the code of the components also goes to the browser and is run there again for hydration. Server components run only on the server, and only their result is sent, so they cost no JavaScript and may access the database directly. They don't replace each other. Next.js uses both together.
  - q: What's a hydration mismatch?
    level: intermediate
    a: The HTML from the server doesn't agree with what the browser calculates on the first render. Typical causes are the time, random numbers, the language or time zone, localStorage and window. React then has to throw away part of it. I render something neutral at first and add the browser-specific part in an effect, or use a cookie so that the server knows as well.
---
Flat-pack furniture can be sold in three ways. You deliver parts and instructions, and it's built at the customer's (slow start). You deliver it ready-built (heavy, but there straight away). Or you deliver the cupboard ready-built, and only the lamp with its switch is connected on the spot.

The third way is the idea behind server components.

## Four ways to a page

:::slides
title: What's in the first answer?
nodes:
  b: client 0,1.5 Browser
  s: server 6,1.5 Server
  d: db 12,1.5 Database
frames:
  - title: Client rendering
    text: "An empty HTML with a script. It loads, starts, asks for the data, and only then is anything visible. Simple to run, good behind a login."
    links: ["s -> b: empty HTML", "b ~> s: data?", "s ~> d"]
    hot: [b]
  - title: Server rendering (SSR)
    text: "The server fetches the data and sends finished HTML. Visible quickly. Then the **entire** code comes after it and brings the page to life (hydration)."
    links: ["s ~> d", "s ~> b: HTML + all the JS"]
    hot: [s]
  - title: Static
    text: "The HTML is created when building and is on the CDN. The fastest and cheapest. For everything that looks the same for everyone, such as a blog."
    links: ["s ~> b: finished HTML"]
    hot: [b]
  - title: With server components
    text: "HTML as with SSR, but only the code of the **interactive** parts. The rest stays on the server, together with its libraries."
    links: ["s ~> d", "s ~> b: HTML + a little JS"]
    hot: [s]
:::

None of these is "the right one". For an internal tool behind a login, client rendering with Vite is entirely fine. For a shop that wants to be found and has to be fast, it isn't.

## Hydration

After the server's HTML has arrived, the page looks finished. But nobody's connected the buttons yet. React first has to run the code and attach the handlers. That's **hydration**. If someone clicks in between, nothing happens at first (React remembers many clicks and catches up on them). The more code, the longer this gap.

And the first render in the browser must produce **exactly the same** as the server did. `new Date().toLocaleString()`, `Math.random()`, `window.innerWidth`, `localStorage.theme`: all different there and here.

## Server components

```tsx
// page.tsx: runs only on the server
export default async function TeaPage({ params }) {
  const { id } = await params
  const tea = await db.tea.find(id)              // directly, without an API
  return (
    <article>
      <h1>{tea.name}</h1>
      <Markdown text={tea.description} />        {/* 200 KB library: stays here */}
      <AddToCart teaId={tea.id} />               {/* interactive */}
    </article>
  )
}
```

```tsx
// add-to-cart.tsx
'use client'
export function AddToCart({ teaId }: { teaId: string }) {
  const [qty, setQty] = useState(1)
  return <button onClick={...}>Add</button>
}
```

:::compare
tabs:
  - label: Server component
    text: |
      Can: `await`, database, secrets, heavy libraries.

      Can't: `useState`, `useEffect`, `onClick`, `window`.

      The default in the Next.js App Router.
  - label: Client component
    text: |
      Can: state, effects, events, the browser.

      Can't: get at the database or secrets.

      Runs **on the server as well**, for the first HTML. The name is misleading: "also in the browser" would be more accurate.
:::

`'use client'` doesn't mean "this file" but "**from here on**". Everything that this file imports goes to the browser too. So put it as far out at the leaves as possible: not on the page, but on the button.

What passes the border as a prop must be able to travel: text, numbers, dates, arrays, simple objects, promises. No functions, except server functions. But a client component can receive server components as `children`. So an accordion is interactive, and its contents stay on the server.

:::sort
prompt: Server or client?
buckets: [Server, Client]
items:
  - {text: "Product description from the database", into: Server, why: "Data in, HTML out."}
  - {text: "A slider for pictures", into: Client, why: "Reacts to the finger."}
  - {text: "Highlighting source code with a large library", into: Server, why: "The result is only HTML. The library doesn't have to travel."}
  - {text: "A search field with suggestions while typing", into: Client, why: "State and events."}
:::

## In portions

The server doesn't have to wait until everything's there:

```tsx
<ProductInfo id={id} />
<Suspense fallback={<ReviewsSkeleton />}>
  <Reviews id={id} />       {/* slow */}
</Suspense>
```

The page comes at once, with a placeholder for the reviews. When they're ready, they're sent through the **same** connection (streaming). A slow query no longer holds up everything else.

## Server functions, and one warning

```tsx
'use server'
export async function deleteTea(id: string) {
  const user = await requireUser()              // never forget
  if (!user.isAdmin) throw new Error('Forbidden')
  await db.tea.delete(z.string().uuid().parse(id))
}
```

It looks like a function call, and is an **HTTP endpoint** that anyone can call with whatever arguments they like. So check login, permission and input, as with every API. A button that's only visible to admins protects nothing.

:::note
kind: warning
title: December 2025
text: |
  In React Server Components a flaw was found that allowed strangers to run **any code at all on the server**, without logging in (CVE-2025-55182, the highest severity, 10.0). Affected were 19.0, 19.1 and 19.2.0, and with them Next.js, even if you hadn't written any server functions of your own. Whoever still has such a version should update today. The lesson from it: with server components, your frontend is a server, and has to be patched like one.
:::

:::quiz
questions:
  - q: "What reaches the browser from a server component?"
    options: ["Its source code", "Its result, but not its code", "Nothing", "Its database query"]
    answer: 2
    why: So a heavy library used only there costs the user nothing.
  - q: "Where does 'use client' best go?"
    options: ["On the smallest interactive parts", "At the top of every page", "In the layout", "On all files, to be safe"]
    answer: 1
    why: Everything that's imported below it goes along to the browser.
  - q: "The server sends 14:03, the browser calculates 15:03. What's that?"
    options: ["A CORS error", "Streaming", "A hydration mismatch", "A stale closure"]
    answer: 3
    why: Different time zones. Both have to produce the same thing in the first render.
:::

:::read
title: Making Sense of React Server Components
url: https://www.joshwcomeau.com/react/server-components/
source: Josh W. Comeau
why: "If the border between server and client is still blurred, this makes it sharp."
:::

:::think
prompt: |
  Your team is running a React app with Vite and FastAPI, all behind a login. Someone wants to move it to Next.js "because of server components". Which questions do you ask?
answer: |
  **What bothers us today?** If the first view takes 1.2 seconds and people have the app open all day long, there's little to be gained. Search engines aren't interested in pages behind a login either. **What do we have already?** With FastAPI, there's a backend with logic and permissions. Next.js would be a **second** server that sits between them, wants to be run and patched, and through which each request would additionally go. **What does it cost?** Months in which nobody builds anything for the customers. What's right about the idea: too much JavaScript and stairs when loading are genuine problems. But they can be solved here as well, through code splitting per route, loaders in the router and one endpoint that delivers all the data for a page. My suggestion: measure, do these three things, measure again. If there's a public part some day, a shop or documentation, then that's a good place for server rendering, on its own.
:::
