---
title: Generics
level: intermediate
minutes: 12
summary: A generic is a parameter for types. It passes on what you put in, so that something exact comes out again and not "anything".
outcomes:
  - Write generic functions that keep the type
  - Limit type parameters with extends
  - Recognise when a generic isn't needed
key_points:
  - A type parameter connects places. If it's used only once, it's superfluous.
  - You hardly ever have to give it yourself. TypeScript infers it from the call.
  - extends says what the type has to be able to do at least.
  - keyof and T[K] make access to fields safe.
references:
  - {kind: docs, title: Generics, url: "https://www.typescriptlang.org/docs/handbook/2/generics.html", source: The TypeScript team, minutes: 36, why: "The official chapter, beginning with the simplest function there is."}
  - {kind: video, title: "Generics: The most intimidating TypeScript feature", url: "https://www.youtube.com/watch?v=dLPgQRbVquo", source: Matt Pocock, minutes: 18, why: "Takes away the fear. Six examples, from easy to useful."}
  - {kind: video, title: Learn TypeScript Generics In 13 Minutes, url: "https://www.youtube.com/watch?v=EcCTIExsqmI", source: Web Dev Simplified, minutes: 13, why: "A second voice, if the first hasn't convinced you."}
interview:
  - q: What's a generic good for? Why not just use any?
    level: beginner
    a: "any loses the information. A function first(arr: any[]) returns any, and after that nothing's checked. With first<T>(arr: T[]), TypeScript knows that a list of teas gives a tea. A generic links input and output."
  - q: Explain K extends keyof T.
    level: intermediate
    a: K may only be one of the field names of T. So in a function get(obj, key), an invalid name is an error, and the return type is T[K], which is exactly the type of that field. That's how you write safe helpers like pick, groupBy or a table with columns.
---
A coat check. You hand in **your** coat and get a number. Later you hand over the number, and get exactly your coat back. The cloakroom doesn't need to know anything about coats. It only has to **keep the connection**.

`any` would be a cloakroom that at the end gives you "some garment or other".

## Keeping the connection

```ts
function first(items: any[]): any {
  return items[0]
}
const t = first(teas)       // any. t.nmae is accepted

function first<T>(items: T[]): T | undefined {
  return items[0]
}
const t = first(teas)       // Tea | undefined
const n = first([1, 2])     // number | undefined
```

`<T>` is a parameter, only for types. You choose the name. When you call it, TypeScript looks at what you've put in, and fills in `T` by itself.

:::slides
title: How T gets its value
nodes:
  c: user 0,1.4 first(teas)
  t: gateway 5,1.4 T | ?
  r: doc 10,1.4 Result
frames:
  - title: Looking at the argument
    text: "teas is a Tea[]. The function wants T[]. So T must be Tea."
    links: ["c ~> t: Tea[]"]
    hot: [t]
  - title: Putting it in everywhere
    text: "From now on T means Tea throughout, for this one call."
    links: ["c -> t", "t ~> r: Tea"]
    hot: [r]
  - title: Next call, next value
    text: "With first(['a', 'b']) it's string. One function, and any number of exact types."
    links: ["c ~> t: string[]", "t ~> r: string"]
:::

## Asking for a minimum

In a function with `T`, you may do hardly anything with it, since it could be anything at all. With `extends` you ask for something:

```ts
function newest<T extends { createdAt: Date }>(items: T[]): T | undefined {
  return items.toSorted((a, b) => +b.createdAt - +a.createdAt)[0]
}
```

It works with orders, users and comments. And back comes an `Order`, not merely "something with createdAt". That's the difference from an ordinary parameter `items: { createdAt: Date }[]`, which would forget the rest.

## Fields by name

```ts
function groupBy<T, K extends keyof T>(items: T[], key: K): Map<T[K], T[]> { ... }

groupBy(teas, 'origin')    // Map<string, Tea[]>
groupBy(teas, 'orgin')     // error: did you mean 'origin'?
```

- `keyof Tea` is `'name' | 'price' | 'origin'`, a union of all the names.
- `T[K]` is the type of the field with this name.

The error arrives as you type, and your editor suggests the valid names.

:::cards
title: You've been using them all along
items:
  - {front: "Array<Tea>", back: "The same as Tea[]."}
  - {front: "Promise<Tea>", back: "A receipt for a tea."}
  - {front: "Map<string, Tea>", back: "From an ID to a tea."}
  - {front: "useState<Tea | null>(null)", back: "Here you have to help, as TypeScript can't guess from null what else will come later."}
  - {front: "Record<Size, number>", back: "An object with exactly these keys. If one's missing, it's an error."}
:::

## A real example: a table

```tsx
type Column<T> = {
  title: string
  render: (row: T) => ReactNode
}

function Table<T extends { id: string }>({ rows, columns }: { rows: T[]; columns: Column<T>[] }) {
  return (
    <table>
      <thead><tr>{columns.map(c => <th key={c.title}>{c.title}</th>)}</tr></thead>
      <tbody>
        {rows.map(row => (
          <tr key={row.id}>{columns.map(c => <td key={c.title}>{c.render(row)}</td>)}</tr>
        ))}
      </tbody>
    </table>
  )
}

<Table rows={teas} columns={[{ title: 'Price', render: t => formatPrice(t.price) }]} />
```

`t` is a `Tea`, although nobody wrote it there. The table knows nothing about teas, and still everything's checked.

## When not to

The simplest test: **is `T` used at least twice?** If it only occurs once, it connects nothing.

:::compare
tabs:
  - label: Superfluous
    text: |
      ```ts
      function log<T>(value: T): void { console.log(value) }
      ```
      `T` appears once. `value: unknown` says the same.
  - label: Dangerous
    text: |
      ```ts
      function load<T>(url: string): Promise<T> {
        return fetch(url).then(r => r.json())
      }
      load<Tea>('/api/users/1')     // accepted
      ```
      `T` only occurs in the return value. The caller simply **claims** something, and nobody checks it. That's an `as` in disguise.
  - label: Right
    text: |
      ```ts
      async function load<T>(url: string, schema: Schema<T>): Promise<T> {
        return schema.parse(await (await fetch(url)).json())
      }
      ```
      Now `T` comes from the schema, and that really checks when running.
:::

:::sort
prompt: Generic or not?
buckets: [Generic, An ordinary type is enough]
items:
  - {text: "shuffle(list) returns the same kind of list", into: Generic, why: "Input and output are connected."}
  - {text: "formatPrice(cents)", into: An ordinary type is enough, why: "number in, string out."}
  - {text: "A Select component with options and an onChange of the same type", into: Generic, why: "What's in the options must come out in onChange."}
  - {text: "printNames(people), needs only the name", into: An ordinary type is enough, why: "{ name: string }[] will do, as nothing's returned."}
:::

:::quiz
questions:
  - q: "function last<T>(xs: T[]): T | undefined. What does last(['a']) return?"
    options: ["any", "unknown", "string[]", "string | undefined"]
    answer: 4
    why: T is inferred as string, and an empty list gives undefined.
  - q: "Why is function load<T>(url: string): Promise<T> deceptive?"
    options: ["It's too slow", "T is claimed by the caller, and never checked", "Promise doesn't allow generics", "It only works with strings"]
    answer: 2
    why: T only occurs once. It looks safe, but it's the same as as T.
  - q: "What's keyof { id: string; price: number }?"
    options: ["'id' | 'price'", "string | number", "['id', 'price']", "object"]
    answer: 1
    why: A union of the field names. The types of the fields you'd get with T[keyof T].
:::

:::video
youtube_id: dLPgQRbVquo
title: "Generics: The most intimidating TypeScript feature"
channel: Matt Pocock
minutes: 18
why: "By the author of Total TypeScript. Stop before each solution, and try it yourself first."
:::

:::think
prompt: |
  In `<Select options={['s', 'm', 'l']} value={size} onChange={setSize} />`, where `size` is of type `'s' | 'm' | 'l'`, the component is typed with `options: string[]` and `onChange: (v: string) => void`. TypeScript complains. A colleague writes `onChange={v => setSize(v as Size)}`. What's better?
answer: |
  The cast silences the messenger. If somebody adds `'xl'` to the options tomorrow, nobody will notice. Make the component generic: `function Select<T extends string>(props: { options: readonly T[]; value: T; onChange: (value: T) => void })`. Now `T` occurs three times and connects all three: what's offered, what's selected and what comes back. `extends string` also helps TypeScript to infer the exact texts instead of just `string`. After that, `onChange={setSize}` works without a cast, and an unknown option is an error immediately. A good sign that you need a generic is exactly this: somebody has to write `as` in order to restore something that was known already.
:::
