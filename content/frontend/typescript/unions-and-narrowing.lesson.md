---
title: Either or
level: intermediate
minutes: 12
summary: The strongest idea in TypeScript is a type that says exactly which cases exist. Then impossible states can't be written down at all, and the compiler reminds you of the forgotten one.
outcomes:
  - Model states as a discriminated union
  - Narrow types with ordinary conditions
  - Have the compiler check that every case is handled
key_points:
  - A union says one of these, and nothing else.
  - A shared field with a fixed text tells the cases apart.
  - TypeScript reads your ifs and knows more afterwards.
  - never in the default case turns a forgotten case into an error.
references:
  - {kind: docs, title: Narrowing, url: "https://www.typescriptlang.org/docs/handbook/2/narrowing.html", source: The TypeScript team, minutes: 36, why: "Every way of narrowing, with the section on discriminated unions at the end."}
  - {kind: video, title: "Level Up Your TypeScript: Discriminated Unions Explained", url: "https://www.youtube.com/watch?v=5V-y911AO5c", source: Coder Foundry, minutes: 10, why: "From three booleans to a clean union, step by step."}
  - {kind: article, title: Choosing the State Structure, url: "https://react.dev/learn/choosing-the-state-structure", source: react.dev, minutes: 58, why: "The same idea from React's point of view. The section on contradictions in state."}
interview:
  - q: What's a discriminated union, and what's it good for?
    level: intermediate
    a: A union of object types that share a field with a different literal in each, such as status. When I check that field, TypeScript knows which of the others exist. That way I describe states like loading, error and success so that data is only there on success. Combinations that make no sense can't be written.
  - q: What do you use the type never for?
    level: intermediate
    a: It's the type without any value. If all cases of a union have been dealt with, never is what's left. If I assign the value to a variable of type never in the default branch, compiling fails as soon as somebody adds a new case. So the compiler shows me every place that has to be extended.
---
A traffic light has three switches in the cupboard: red, amber, green. Each on or off. That makes eight combinations. "Red and green at the same time" is one of them.

A better traffic light has **one** switch with three positions. The mistake isn't forbidden. It **can't be expressed**.

## The eight combinations

```ts
type State = {
  loading: boolean
  error?: string
  teas?: Tea[]
}
```

You see this type everywhere. And what does `{ loading: true, error: 'x', teas: [...] }` mean? Nobody knows. Every component guesses, each a little differently.

```ts
type State =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ok'; teas: Tea[] }
```

Three states. An error always has a message. Teas only exist when it's gone well. This is called a **discriminated union**. The field `status` is the switch.

:::slides
title: TypeScript reads along
nodes:
  s: doc 0,1.6 state | 3 possibilities
  l: doc 5,0 loading
  e: doc 5,1.6 error | message
  o: doc 5,3.2 ok | teas
  u: client 10.4,1.6 Display
frames:
  - title: Everything's still possible
    text: "state.teas gives an error: \"Property 'teas' does not exist on type { status: 'loading' }\". It might not be there."
    links: ["s -> l", "s -> e", "s -> o"]
    hot: [s]
  - title: "if (state.status === 'loading') return"
    text: "After this line, loading is ruled out. TypeScript remembers that, without your having to say anything."
    links: ["l ~> u: spinner", "s -> e", "s -> o"]
    hot: [l]
  - title: "if (state.status === 'error') return"
    text: "In here state.message exists, and is a string."
    links: ["e ~> u: message", "s -> o"]
    hot: [e]
  - title: What's left
    text: "Only ok can remain. state.teas is there, guaranteed, without a question mark or an exclamation mark."
    links: ["o ~> u: list"]
    hot: [o]
:::

This is called **narrowing**. You write ordinary JavaScript, and TypeScript draws conclusions from it.

## What it understands

:::cards
title: Ways of narrowing
items:
  - {front: "typeof x === 'string'", back: "For primitive values. Careful: typeof null is 'object'."}
  - {front: "if (x)", back: "Rules out null and undefined, but also 0 and ''. More precise: x !== undefined."}
  - {front: "'message' in x", back: "Does this field exist?"}
  - {front: "x instanceof Date", back: "For classes."}
  - {front: "Array.isArray(x)", back: "For arrays."}
  - {front: "Your own function", back: "function isTea(x: unknown): x is Tea { ... }. TypeScript believes whatever you return. So get it right."}
:::

It even knows this one: `teas.filter(t => t !== null)` returns `Tea[]`, and no longer `(Tea | null)[]` (since 5.5).

## The forgotten case

Three months later somebody adds a fourth: `{ status: 'empty' }`. Where does it have to be dealt with? Let the compiler answer that:

```ts
function view(state: State) {
  switch (state.status) {
    case 'loading': return <Spinner />
    case 'error':   return <Message text={state.message} />
    case 'ok':      return <List teas={state.teas} />
    default: {
      const forgotten: never = state
      return forgotten
    }
  }
}
```

If all the cases have been handled, `state` in the default case is of type `never`: "can't happen". If one's missing, it isn't `never`, and the line turns red, in **every** place that has this safeguard. So a search through the entire project becomes a list of errors that you work off.

## Fixed texts instead of enum

```ts
type Size = 'small' | 'medium' | 'large'
```

Your editor suggests all three, and `'smal'` is an error. TypeScript also has `enum`, but nowadays it's usually avoided. It creates code of its own at run time, and tools that only cut out the types (such as Node when it runs TypeScript directly) can't cope with it. If you need the list at run time as well:

```ts
const SIZES = ['small', 'medium', 'large'] as const
type Size = (typeof SIZES)[number]     // from the list to the type
```

One source, and both stay the same for ever.

:::sort
prompt: Which type fits better?
buckets: [One union, Separate fields]
items:
  - {text: "Payment by card (number) or by invoice (address)", into: One union, why: "Each kind has its own fields. Both at once makes no sense."}
  - {text: "Dark mode on or off, and language", into: Separate fields, why: "Independent of each other. All the combinations are valid."}
  - {text: "A dialogue that's closed, or open for a particular tea", into: One union, why: "Open without a tea shouldn't be possible."}
  - {text: "Name and optional phone number", into: Separate fields, why: "phone?: string is quite enough."}
:::

The test question: **can all the combinations really occur?** If yes, separate fields. If no, a union.

:::note
kind: tip
title: The exclamation mark
text: |
  `user!.name` says: "Trust me, it's not null." If you're wrong, it crashes, exactly as in JavaScript. Whenever you want to write one, ask yourself whether the type's telling the truth. Usually a union or an early `return` is the better answer.
:::

:::quiz
questions:
  - q: "What's wrong with { loading: boolean; error?: string; data?: T }?"
    options: ["It allows states that make no sense, such as loading and error at once", "It's too short", "Optional fields are forbidden", "boolean is slow"]
    answer: 1
    why: Everyone who uses it has to guess what counts then.
  - q: "In the default case it says const x: never = state. When does that give an error?"
    options: ["Always", "At run time, with an unknown status", "Never", "When building, if a case hasn't been dealt with"]
    answer: 4
    why: Then a type's left over that isn't never. That's exactly the reminder you want.
  - q: "if (count) { ... } with count?: number. What's the trap?"
    options: ["TypeScript doesn't understand it", "0 is treated like missing", "count becomes a string", "None"]
    answer: 2
    why: 0 counts as false. Better count !== undefined.
:::

:::video
youtube_id: 5V-y911AO5c
title: "Level Up Your TypeScript: Discriminated Unions Explained"
channel: Coder Foundry
minutes: 10
why: "The same rebuild as here, to watch and to write along with."
:::

:::think
prompt: |
  The server sends a new status `"archived"` that your frontend doesn't know yet. Your `switch` has the `never` safeguard. What happens at run time, and what should the default case therefore do?
answer: |
  The safeguard only protects when **building**, against forgetting your own cases. At run time there are no types, so `state` arrives in the default case with `status: 'archived'`. In the version above, the component returns the entire object, and React crashes with "Objects are not valid as a React child". And that happens to everybody who still has the old page open when the server's updated. So the default case should do both: `const _: never = state` for the compiler, and something **sensible** for reality, a neutral display such as "Unknown status" and a report to your error monitoring. For things coming from outside, always plan for a case that you don't know yet.
:::
