---
title: Making types out of types
level: intermediate
minutes: 11
summary: Partial, Pick, Omit and friends derive new types from existing ones. So there's one source, and everything else follows when it changes.
outcomes:
  - Use the ten most common utility types
  - Read and write a simple mapped type
  - Know when cleverness costs more than it's worth
key_points:
  - Derive instead of copying. Then a change can't be forgotten.
  - typeof gets a type from a value. satisfies checks without forgetting.
  - A mapped type is a loop over field names.
  - If nobody understands the type, it's a bug in waiting.
references:
  - {kind: docs, title: Utility Types, url: "https://www.typescriptlang.org/docs/handbook/utility-types.html", source: The TypeScript team, minutes: 31, why: "The complete list with examples. A page for your bookmarks."}
  - {kind: docs, title: Mapped Types, url: "https://www.typescriptlang.org/docs/handbook/2/mapped-types.html", source: The TypeScript team, minutes: 20, why: "How the utility types are built inside."}
  - {kind: video, title: "TypeScript's Utility Types... Blazing fast", url: "https://www.youtube.com/watch?v=EU0TB_8KHpY", source: Matt Pocock, minutes: 3, why: "All of them in three minutes. Watch it twice."}
  - {kind: video, title: "Mapped Types Explained: Keep Your Types in Sync Automatically", url: "https://www.youtube.com/watch?v=iCEJY9XpfG8", source: Typed Rocks, minutes: 7, why: "A practical case from the first line to the finished type."}
interview:
  - q: Implement Partial yourself.
    level: intermediate
    a: "type MyPartial<T> = { [K in keyof T]?: T[K] }. It goes through all the field names of T, adds a question mark to each and keeps the type. With -? instead of ? it would be Required, and with readonly in front it would be Readonly."
  - q: What's the difference between satisfies and a type annotation?
    level: advanced
    a: With an annotation, the variable has exactly that type from then on and forgets anything more precise. satisfies only checks that the value fits, and keeps what was inferred. For a configuration such as routes, I then get both, an error for a wrong value and the exact keys afterwards.
---
You move house. If your address is in twelve places, you forget one. If it's in **one**, and the others say "see there", you can't.

Types are often copied out: `Tea`, `NewTea` without an ID, `TeaPatch` with everything optional. Then somebody adds a field, and of the three only two get to know about it.

## One source

```ts
type Tea = {
  id: string
  name: string
  price: number
  origin: string
}

type NewTea = Omit<Tea, 'id'>
type TeaPatch = Partial<NewTea>
type TeaCard = Pick<Tea, 'id' | 'name'>
```

Whoever adds `organic: boolean` to `Tea` has added it to `NewTea` and `TeaPatch` as well. And forms that forget the field become red.

:::cards
title: The most important tools
items:
  - {front: "Partial<T>", back: "All fields optional. For changes."}
  - {front: "Required<T>", back: "The opposite."}
  - {front: "Pick<T, 'a' | 'b'>", back: "Only these."}
  - {front: "Omit<T, 'a'>", back: "All except these. Careful: a typo in the name isn't reported."}
  - {front: "Record<K, V>", back: "An object with these keys. Record<Size, string> demands an entry for every size."}
  - {front: "ReturnType<typeof f>", back: "What does the function return?"}
  - {front: "Awaited<T>", back: "What's in the promise?"}
  - {front: "NonNullable<T>", back: "Without null and undefined."}
  - {front: "Extract / Exclude", back: "Pick cases out of a union, or take them out."}
  - {front: "Parameters<typeof f>", back: "The arguments as a tuple."}
:::

`Record` with a union is a hidden gem. `const LABELS: Record<Status, string> = { ... }` becomes red as soon as somebody adds a new status and forgets its label.

## From value to type

```ts
const routes = {
  home: '/',
  tea: '/teas',
} as const satisfies Record<string, `/${string}`>

type Route = (typeof routes)[keyof typeof routes]     // '/' | '/teas'
```

:::slides
title: Four words in one line
frames:
  - title: Without anything
    text: "TypeScript infers something general. A route is any string at all."
    viz:
      - type: table
        cols: [written, type of routes.tea]
        cells: [["nothing", "string"]]
        tones: {"0,1": amber}
  - title: as const
    text: "\"Nothing in here changes any more.\" Now the exact text is known."
    viz:
      - type: table
        cols: [written, type of routes.tea]
        cells: [["nothing", "string"], ["as const", "'/teas'"]]
        tones: {"1,1": found}
  - title: "With an annotation : Record<string, string>"
    text: "Checks the value, but **forgets** the details. routes.tee is accepted, though it doesn't exist."
    viz:
      - type: table
        cols: [written, type of routes.tea]
        cells: [["nothing", "string"], ["as const", "'/teas'"], [": Record<...>", "string"]]
        tones: {"2,1": bad}
  - title: satisfies
    text: "Checks **and** remembers. A route without a slash is an error, routes.tee is an error, and routes.tea is exactly '/teas'."
    viz:
      - type: table
        cols: [written, type of routes.tea]
        cells: [["nothing", "string"], ["as const", "'/teas'"], [": Record<...>", "string"], ["both together", "'/teas', checked"]]
        tones: {"3,1": found}
:::

## A loop over fields

The utility types aren't magic. `Partial` is one line:

```ts
type Partial<T> = { [K in keyof T]?: T[K] }
```

Read it as: "for every field name K in T, an optional field with the same type." You can build your own with it:

```ts
type Errors<T> = { [K in keyof T]?: string }        // for a form
type Handlers<T> = { [K in keyof T as `on${Capitalize<K & string>}Change`]: (v: T[K]) => void }
```

The second one turns `{ price: number }` into `{ onPriceChange: (v: number) => void }`. Names are put together as in a template string.

There are also conditions: `T extends string ? A : B`. And with `infer`, you can take out a part: `T extends Promise<infer V> ? V : T`. That's how `Awaited` works, more or less. You should be able to **read** this. You'll rarely have to write it, unless you're building a library.

:::sort
prompt: Derive it or write it out?
buckets: [Derive, Write it out separately]
items:
  - {text: "The form for creating a tea, exactly the fields of Tea without id", into: Derive, why: "Omit<Tea, 'id'>. They belong together."}
  - {text: "The public API's answer and the database row, which look the same today", into: Write it out separately, why: "They change for different reasons. If you derive, a new internal field ends up outside."}
  - {text: "Error messages per form field", into: Derive, why: "The same keys, guaranteed."}
  - {text: "Two types that both happen to have name and price", into: Write it out separately, why: "Coincidence isn't a connection."}
:::

## Too clever

:::compare
tabs:
  - label: Clever
    text: |
      ```ts
      type DeepPartialExcept<T, K extends Paths<T>> =
        T extends object ? { [P in keyof T]... } : T
      ```
      Saves twelve lines in one place. The error message for a typo is 40 lines long, and nobody dares to change it.
  - label: Simple
    text: |
      ```ts
      type TeaFilter = {
        name?: string
        origin?: string
        maxPrice?: number
      }
      ```
      Four lines, and everybody understands them immediately. A little repetition isn't a mistake.
:::

A useful measure: hover over the type in the editor. Does it show something readable? Do error messages say what's wrong? If not, it's harming more than it helps.

:::note
kind: tip
title: Generated instead of written
text: |
  The best source is often outside. From an OpenAPI file, a Prisma schema or a GraphQL schema, tools generate the types. Then backend and frontend can't drift apart. FastAPI, for instance, delivers the OpenAPI file for free.
:::

:::quiz
questions:
  - q: "You want an object with a colour for each Status, and an error if one's missing. Which type?"
    options: ["Partial<Status>", "Record<Status, string>", "Map<Status, string>", "Status[]"]
    answer: 2
    why: Record demands every key. A Map can't be checked for completeness.
  - q: "What's { [K in keyof T]: boolean } for T = { name: string; age: number }?"
    options: ["{ name: string; age: boolean }", "boolean[]", "{ name: boolean; age: boolean }", "{ K: boolean }"]
    answer: 3
    why: Each field name stays, and each type becomes boolean.
  - q: "Why satisfies instead of : Config?"
    options: ["It checks, and keeps the exact inferred type", "It's checked at run time", "It's shorter", "It allows any"]
    answer: 1
    why: An annotation would replace the exact type by the more general one.
:::

:::video
youtube_id: EU0TB_8KHpY
title: TypeScript's Utility Types... Blazing fast
channel: Matt Pocock
minutes: 3
why: "Three minutes, all the tools. Keep the documentation open beside it."
:::

:::think
prompt: |
  `updateUser(id: string, patch: Partial<User>)`. `User` has the fields `id`, `email`, `name`, `role` and `createdAt`. What's allowed here that shouldn't be?
answer: |
  `updateUser(id, { id: 'other' })`, `{ createdAt: ... }` and above all `{ role: 'admin' }`. `Partial` says "any part of it", and that's too much here. Better: name what may be changed, `Partial<Pick<User, 'name' | 'email'>>`. **Pick** is safer here than **Omit**: if somebody adds a field `credit` to `User` tomorrow, it's automatically allowed with Omit, and with Pick it isn't. And then there's the second trap: `{ name: undefined }` is accepted by `Partial` as well. Does that mean "delete" or "leave alone"? With `exactOptionalPropertyTypes` in the tsconfig, TypeScript distinguishes the two. In any case the **server** has to check all of this again. The type only protects against your own mistakes, and not against people who send something themselves.
:::
