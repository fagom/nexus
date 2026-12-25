---
title: Types from the border inwards
level: advanced
minutes: 12
summary: In a real application, types are only as good as the check at the border. With schemas for what comes in, types that can't be confused, and errors as values.
outcomes:
  - Check data from outside with a schema and derive the type from it
  - Prevent mix-ups between IDs
  - Type props, events and hooks in React
key_points:
  - Check once at the border, and then trust.
  - One schema, from which both the check and the type come.
  - Make wrong things impossible to write down, instead of checking them everywhere.
  - Every as is a small promise. Count them.
references:
  - {kind: docs, title: Zod, url: "https://zod.dev/", source: Zod, minutes: 10, why: "The best-known library for schemas. The introduction is enough to begin with."}
  - {kind: docs, title: React TypeScript Cheatsheet, url: "https://react-typescript-cheatsheet.netlify.app/", source: The community, why: "How do you type children, events, refs? The answers for looking up."}
  - {kind: article, title: The TSConfig Cheat Sheet, url: "https://www.totaltypescript.com/tsconfig-cheat-sheet", source: Matt Pocock, why: "For the settings of a larger project."}
interview:
  - q: TypeScript says it's a string, and at run time it's undefined. How does that happen?
    level: intermediate
    a: Types disappear on compiling. So the wrong thing came in at a border, through an as after JSON.parse, an API that's changed, localStorage or an any from a library. An array access without noUncheckedIndexedAccess is another. The solution is to check at the border with a schema, and to get rid of the casts.
  - q: What are branded types?
    level: advanced
    a: A trick for telling apart types that have the same shape. I combine string with a marker field that only exists in the type system, for example UserId and OrderId. Then the compiler refuses to accept one for the other. They're created in one place, usually together with a check.
---
At an airport, everyone's checked **once**, at security. Behind it they can move about freely. Nobody searches your bag again at the duty-free shop.

Without this one check, each shop would have to do its own. Or nobody does, and everyone hopes. Many TypeScript projects are in the second state.

## Where are the borders?

:::slides
title: Everything from outside is unknown
nodes:
  a: server 0,0 API
  l: db 0,1.7 localStorage
  u: client 0,3.4 URL and forms
  g: guardrail 5.4,1.7 Schema
  i: service 10.8,1.7 Your app | exact types
frames:
  - title: Claims
    text: "`await res.json() as Tea[]`. Goes through without a check. If something's wrong, it crashes far inside, in some component that can't help it."
    links: ["a ..> i: as Tea[]", "u ..> i: as Filter"]
    hot: [i]
  - title: One check
    text: "Everything goes through a schema. What doesn't fit is reported **here**, with the name of the field."
    links: ["a ~> g", "l ~> g", "u ~> g"]
    hot: [g]
  - title: Free inside
    text: "Behind it the types are true. No ?., no as, no defensive ifs that nobody understands any more."
    links: ["g ~> i: Tea[]"]
    hot: [i]
:::

```ts
import { z } from 'zod'

const Tea = z.object({
  id: z.string(),
  name: z.string().min(1),
  price: z.number().int().nonnegative(),
  origin: z.string().optional(),
})
type Tea = z.infer<typeof Tea>          // the type comes from the schema

async function getTea(id: string): Promise<Tea> {
  const res = await fetch(`/api/teas/${encodeURIComponent(id)}`)
  if (!res.ok) throw new ApiError(res.status)
  return Tea.parse(await res.json())
}
```

**One** source, two uses. If the server suddenly sends `price: "450"`, the error is: "price: expected number, received string", in `getTea`. Without a schema it would be `"450" + 50 = "45050"`, on some invoice.

Does every answer have to be checked? If types and backend come from the **same** source and are deployed together (generated from OpenAPI, tRPC), you can leave it out for your own API. For other people's, for `localStorage` (where last year's data's lying), for the URL and for the output of language models: always.

:::note
kind: tip
title: parse or safeParse?
text: |
  `parse` throws. Good if you can't do anything without the data anyway. `safeParse` returns `{ success: true, data }` or `{ success: false, error }`, so a discriminated union. Good for forms, where an error is a normal case.
:::

## IDs that can't be confused

```ts
type UserId = string & { readonly __brand: 'UserId' }
type TeaId = string & { readonly __brand: 'TeaId' }

function order(user: UserId, tea: TeaId) { ... }
order(teaId, userId)      // error
order('abc', teaId)       // error: a string isn't a UserId yet
```

`__brand` doesn't exist at run time. It's a stamp that only the compiler sees. It's issued at the border: `z.string().brand<'UserId'>()`. The same trick is worthwhile for `Cents` versus `Euros`, or for `SafeHtml`.

Don't do it with everything. Two or three kinds of ID that often appear next to each other are the right place.

## React, briefly

```tsx
type ButtonProps = {
  variant?: 'primary' | 'ghost'
  children: React.ReactNode
} & React.ComponentProps<'button'>

function Button({ variant = 'primary', className, ...rest }: ButtonProps) {
  return <button className={cx(styles[variant], className)} {...rest} />
}
```

:::cards
title: What everyone looks up
items:
  - {front: "Everything that a button can do", back: "React.ComponentProps<'button'>. So onClick, disabled and aria-* come for free."}
  - {front: "Children", back: "React.ReactNode. That includes text, null and lists."}
  - {front: "An event", back: "(e: React.ChangeEvent<HTMLInputElement>) => ... Written directly in the JSX, it's inferred, and you write nothing."}
  - {front: "A ref", back: "useRef<HTMLInputElement>(null). Since React 19, ref is an ordinary prop."}
  - {front: "Context", back: "createContext<Cart | null>(null), and a hook useCart() that throws if it's null. Then nobody else has to check."}
:::

Props can be a union as well. That turns "either `href` or `onClick`" into a rule that the compiler enforces:

```ts
type LinkProps = { href: string; onClick?: never } | { onClick: () => void; href?: never }
```

## Errors belong to the type

`throw` doesn't appear in any signature. TypeScript doesn't know what can fly out of `placeOrder`, and in a `catch (e)`, `e` is `unknown`. For errors that you **expect**, a return value is better:

```ts
type OrderResult =
  | { ok: true; order: Order }
  | { ok: false; reason: 'sold-out' | 'card-declined' }
```

Now nobody can overlook that it might be sold out. Keep throwing for what you **don't** expect.

:::sort
prompt: Result or throw?
buckets: [As a return value, throw]
items:
  - {text: "Voucher has expired", into: As a return value, why: "Happens every day, and the page has to react to it."}
  - {text: "A configuration value is missing at the start", into: throw, why: "Nothing can go on without it."}
  - {text: "Username already taken", into: As a return value, why: "An ordinary answer in the form."}
  - {text: "A switch reaches a case that can't exist", into: throw, why: "A bug. Loud, please."}
:::

## Keeping score

A project's type safety is as good as its weakest places. You can count them: `any`, `as`, `!`, `@ts-ignore`. The linter `typescript-eslint` reports them, and with `no-floating-promises` it also finds forgotten `await`s, which TypeScript itself doesn't. An `as const` is harmless, of course. An `as unknown as X` is a confession.

:::quiz
questions:
  - q: "Where should data from someone else's API be checked?"
    options: ["In every component that uses it", "Nowhere, TypeScript does that", "Once, straight after receiving it", "Only in tests"]
    answer: 3
    why: After that the types are true, and nobody inside has to be suspicious any more.
  - q: "What does type Tea = z.infer<typeof Tea> achieve?"
    options: ["Check and type can't drift apart", "It's checked faster", "It saves the check", "It makes all fields optional"]
    answer: 1
    why: Both come from the same definition.
  - q: "function transfer(from: string, to: string). Which mistake doesn't TypeScript find, and what helps?"
    options: ["A missing argument, an optional one", "A number as an argument, any", "None, it finds everything", "Swapped arguments, an object with names or branded types"]
    answer: 4
    why: Both are strings. transfer({ from, to }) is often the simplest cure.
:::

:::read
title: React TypeScript Cheatsheet
url: https://react-typescript-cheatsheet.netlify.app/
source: The community
why: "Keep it open beside you for the first few weeks. After that you'll know most of it."
:::

:::think
prompt: |
  You introduce schema checks for all the answers. The next day the page is white for some customers: "origin: expected string, received null". Before that it ran without problems. Did you do something wrong?
answer: |
  The check has uncovered a **lie** in your types: `origin` can be `null`, and always could. Until now it was harmless, because the display happened to cope with it. What was wrong was the strictness of the reaction, a white page because of a minor field. Three lessons. Introduce checks in **reporting mode** first: `safeParse`, send the error to your monitoring, and carry on using the data. After a week, you know what really comes. Second: correct the schema to fit reality, `z.string().nullable()`. And third: decide field by field what's **indispensable**. Without a price you can't sell, and without an origin you can. For lists, throw out the one broken entry rather than the whole list.
:::
