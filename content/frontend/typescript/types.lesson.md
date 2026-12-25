---
title: Types that help instead of nagging
level: beginner
minutes: 11
summary: TypeScript is JavaScript with a spelling checker. It finds typos, forgotten cases and wrong arguments while you type, and disappears completely when the program runs.
outcomes:
  - Write the types that are needed, and leave out the others
  - Explain what structural typing means
  - Set up a strict project
key_points:
  - Types only exist while you're writing. At run time nobody checks anything.
  - Let TypeScript infer. Write types where functions begin and end.
  - What counts is the shape, not the name.
  - unknown instead of any, and strict from the first day.
references:
  - {kind: docs, title: The TypeScript Handbook, url: "https://www.typescriptlang.org/docs/handbook/intro.html", source: The TypeScript team, minutes: 19, why: "The official textbook. Read \"Everyday Types\" next."}
  - {kind: video, title: TypeScript in 100 Seconds, url: "https://www.youtube.com/watch?v=zQnBQ4tB3ZA", source: Fireship, minutes: 2, why: "What it is and what it's for."}
  - {kind: article, title: The TSConfig Cheat Sheet, url: "https://www.totaltypescript.com/tsconfig-cheat-sheet", source: Matt Pocock, why: "The settings you should copy, each with a reason."}
  - {kind: article, title: Announcing TypeScript 7.0, url: "https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/", source: Microsoft, why: "The compiler rewritten in Go, and why your editor is now so quick."}
interview:
  - q: What's the difference between any and unknown?
    level: beginner
    a: any switches off the checking, and it's infectious, since everything that comes out of it is any as well. unknown means that I don't know yet what it is, and TypeScript forces me to check before using it. For data from outside I take unknown, and any only as an emergency exit with a comment.
  - q: What's the difference between type and interface?
    level: beginner
    a: For objects they can do nearly the same. An interface can be extended and declared several times, and that gets merged. type can also name unions, tuples and derived types. I use type by default and interface where others are supposed to extend it. Within one project it should be uniform.
---
You write a letter by hand and send it off. Two days later somebody calls: "You wrote *Tuseday*." That's JavaScript.

With a spelling checker you see the red line straight away. The letter itself isn't changed by it. That's TypeScript.

## What it finds

```ts
type Tea = { name: string; price: number; soldOut?: boolean }

function label(tea: Tea): string {
  return `${tea.nmae}, ${tea.price}`
}
```

```text
Property 'nmae' does not exist on type 'Tea'. Did you mean 'name'?
```

Without TypeScript, the page would say "undefined, 450", and you'd find out from a customer.

The other half of the gain is quieter. Your editor **knows** what `tea.` can offer, takes you to the definition, and renames a field in 80 files without getting one wrong.

## Less writing than you think

:::compare
tabs:
  - label: Too much
    text: |
      ```ts
      const count: number = 5
      const names: string[] = teas.map((t: Tea): string => t.name)
      ```
      TypeScript knows all of that. You're only making reading harder.
  - label: Just right
    text: |
      ```ts
      const count = 5
      const names = teas.map(t => t.name)

      function total(teas: Tea[], discount = 0): number { ... }
      ```
      Types for what goes **into** a function, and usually for what comes out. The rest is inferred.
  - label: Too little
    text: |
      ```ts
      function total(teas: any, discount: any) { ... }
      ```
      Now nothing's checked, neither in here nor for those who use the result.
:::

The return type isn't strictly needed. It's worth it for exported functions, though: if you change something inside by mistake, the error's reported **here**, and not in the 30 places that call it.

## The shape counts

In Java or C#, a class has to say which interface it fulfils. In TypeScript it's enough if the **shape** fits:

```ts
type Named = { name: string }
const tea = { name: 'Assam', price: 450 }
const n: Named = tea       // fine, there's a name in it
```

:::slides
title: Does it fit through the hole?
nodes:
  a: doc 0,0 tea | name, price
  b: doc 0,1.7 user | name, email
  c: doc 0,3.4 box | price
  h: gateway 5.6,1.7 Named | needs name
  f: service 11,1.7 greet(x)
frames:
  - title: Having enough is enough
    text: "tea and user both have a name. The rest doesn't bother anybody."
    links: ["a ~> h", "b ~> h", "h ~> f"]
    hot: [h]
  - title: Something's missing
    text: "box has no name. \"Property 'name' is missing in type ...\""
    links: ["c ..> h: no name"]
    hot: [c]
  - title: One exception
    text: "If you write the object **directly** into the call, greet({ name: 'x', prise: 4 }), TypeScript complains about unknown fields as well. That's how it catches typos."
    links: ["h -> f"]
    hot: [f]
:::

The downside: a user ID and an order ID are both `string`, and so are interchangeable. In the lesson on typing an app you'll see how to prevent that.

## any and unknown

```ts
const data: any = JSON.parse(text)
data.user.adress.city.toUpperCase()     // no complaint. Crashes when it runs

const data: unknown = JSON.parse(text)
data.user                               // error: first check what it is
```

`any` spreads like damp: everything you take out of it is `any` again. `unknown` stops it at the door.

And now for the most important sentence of this lesson: **at run time there are no types any more.** `const user = await res.json() as User` checks **nothing**. It's a claim. If the server sends something else, TypeScript doesn't notice, and your program crashes in some quite different place. At the borders you need a genuine check, which also comes later on.

:::sort
prompt: Does TypeScript find it?
buckets: ["Yes, it finds it", "No"]
items:
  - {text: "A typo in a field name", into: "Yes, it finds it", why: "Its bread and butter."}
  - {text: "The server sends null although the type says string", into: "No", why: "That only happens at run time."}
  - {text: "An argument forgotten in a call", into: "Yes, it finds it", why: "Expected 2 arguments, but got 1."}
  - {text: "The discount is subtracted twice", into: "No", why: "number minus number is a number. That's what tests are for."}
  - {text: "A value that may be undefined is used without checking", into: "Yes, it finds it", why: "Provided that strict is on."}
:::

## Setting it up strictly

```json
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true
  }
}
```

`strict` is a must. Without it, `null` fits everywhere, and you lose half the benefit. The second is missing in many projects: it makes `teas[5]` a `Tea | undefined`, which is the truth. (Since TypeScript 6, `strict` is on by default.)

Since version **7** (2026) the compiler has been written in Go instead of TypeScript, and is about 8 to 12 times faster at complete builds. For you the language stays the same. Only the waiting has gone.

Tools such as Vite don't check types when building, but simply cut them out. So run `tsc --noEmit` in the pipeline too, or errors will only show in your editor.

:::quiz
questions:
  - q: "const user = await res.json() as User. What does as User do?"
    options: ["It checks the data", "It converts the data", "It only tells TypeScript to believe you", "It throws an error if it doesn't fit"]
    answer: 3
    why: When it runs, as User has disappeared. Nobody's checking.
  - q: "Where are written types worth most?"
    options: ["With parameters of functions", "With every variable", "In loops", "Nowhere, everything's inferred"]
    answer: 1
    why: TypeScript can't guess what will be passed in. From there it infers the rest.
  - q: "type Named = { name: string }. Which value doesn't fit?"
    options: ["{ name: 'x' }", "const t = { name: 'x', age: 3 }, then t", "A class with a field name of type string", "{ title: 'x' }"]
    answer: 4
    why: The name is missing. More fields in a variable are no problem.
:::

:::video
youtube_id: zQnBQ4tB3ZA
title: TypeScript in 100 Seconds
channel: Fireship
minutes: 2
why: "If you're starting from zero, two and a half minutes for an overview."
:::

:::think
prompt: |
  You're to convert a JavaScript project with 300 files. Someone suggests renaming everything to `.ts` over the weekend and writing `any` wherever it complains. What's your suggestion?
answer: |
  After that weekend there'd be 2,000 times `any`, the feeling of being "on TypeScript", and hardly any protection. And nobody ever clears up `any`. Better: allow both side by side (`allowJs`), and go file by file, beginning with those that **many others import**: types, API calls, helper functions. There every type pays off a hundred times. Everything new is written in TypeScript with `strict`. Use `unknown` or a comment `// @ts-expect-error reason` where it doesn't work yet, since the latter reports itself as soon as it's no longer needed. Count the remaining ones in the pipeline, and don't allow the number to rise. It takes longer than a weekend, and on every single day it's worth something already.
:::
