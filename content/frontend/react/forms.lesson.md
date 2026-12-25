---
title: Forms
level: advanced
minutes: 11
summary: Forms are where users give you something, so that's where it hurts most if it goes wrong. How much the browser already does, what React 19 adds, and when a library is worthwhile.
outcomes:
  - Choose between controlled and uncontrolled fields
  - Send a form with an action, including errors and the waiting state
  - Show error messages at the right moment and in the right place
key_points:
  - A real form element gives you Enter, autofill and validation for free.
  - Most fields don't need state.
  - Validate in the browser for the user, and on the server for safety.
  - Never throw away what somebody's typed.
references:
  - {kind: docs, title: useActionState, url: "https://react.dev/reference/react/useActionState", source: react.dev, minutes: 44, why: "The reference with examples, including errors and several fields."}
  - {kind: video, title: Learn useActionState In 8 Minutes, url: "https://www.youtube.com/watch?v=-aBKrvK5Vn8", source: Web Dev Simplified, minutes: 9, why: "The quickest introduction to form actions."}
  - {kind: docs, title: ARIA Authoring Practices Guide, url: "https://www.w3.org/WAI/ARIA/apg/", source: W3C, why: "For when you do need a field that HTML doesn't have, such as a combobox."}
interview:
  - q: What's the difference between a controlled and an uncontrolled component?
    level: beginner
    a: With a controlled field, React state is the truth, with value and onChange, and it renders with each letter. With an uncontrolled one the DOM holds the value, and I read it when sending, usually with FormData. I use controlled if something has to react while typing, such as a live preview, and otherwise uncontrolled.
  - q: How do you prevent something from being ordered twice?
    level: intermediate
    a: In the browser I disable the button while the request is running, and useActionState and useFormStatus give me the pending state for that. But that's only convenience, since the network can lose an answer and people reload. So the server also needs an idempotency key per order that recognises the repetition.
---
At the counter of an office. You fill in a form with 14 fields and hand it over. The clerk: "Field 9 is wrong." And gives you back an **empty** form.

Nobody would accept that. On the web it happens every day.

## The browser can do a lot

```tsx
<form action={subscribe}>
  <label htmlFor="email">Email</label>
  <input id="email" name="email" type="email" required autoComplete="email" />
  <button>Subscribe</button>
</form>
```

Without a line of logic: Enter sends it off. The phone shows a keyboard with @. The password manager fills it in. Empty or without an @, it isn't sent. `inputMode="numeric"` brings up the digits, and `autoComplete="one-time-code"` suggests the code from the SMS.

All of that is lost if you take `<div>` with an `onClick` instead of `<form>`.

## State for each letter?

:::compare
tabs:
  - label: Uncontrolled
    text: |
      ```tsx
      <input name="name" defaultValue={tea.name} />
      ```
      The DOM remembers the value. When sending you read everything with `FormData`. Nothing renders while typing.

      **The normal case.**
  - label: Controlled
    text: |
      ```tsx
      <input value={name} onChange={e => setName(e.target.value)} />
      ```
      React holds the value. Necessary if something **reacts** while typing: a counter, a preview, a field that depends on another.
:::

The classic warning "changing an uncontrolled input to be controlled" means that `value` was `undefined` at first and then had a value. Begin with `''`.

## Actions

Since React 19 you can give a form a function:

```tsx
type State = { errors: Record<string, string>; values: { name: string; price: string } }

function TeaForm({ tea }: { tea: Tea }) {
  const [state, action, isPending] = useActionState(save, {
    errors: {}, values: { name: tea.name, price: String(tea.price) },
  })

  return (
    <form action={action}>
      <Field label="Name" name="name" defaultValue={state.values.name} error={state.errors.name} />
      <Field label="Price in cents" name="price" defaultValue={state.values.price} error={state.errors.price} />
      <button disabled={isPending}>{isPending ? 'Saving…' : 'Save'}</button>
    </form>
  )
}

async function save(prev: State, form: FormData): Promise<State> {
  const values = { name: String(form.get('name')), price: String(form.get('price')) }
  const parsed = TeaInput.safeParse(values)
  if (!parsed.success) return { errors: toFieldErrors(parsed.error), values }
  await api.saveTea(parsed.data)
  return { errors: {}, values }
}
```

:::slides
title: One trip of a form
nodes:
  f: client 0,1.4 Form
  a: service 5.2,1.4 Action
  v: guardrail 10.4,0 Schema
  s: server 10.4,2.8 Server
frames:
  - title: Sending
    text: "React collects the fields in a FormData and calls your function. isPending becomes true, the button is locked."
    links: ["f ~> a: FormData"]
    hot: [a]
  - title: Checking
    text: "The same schema as in the lesson on types. If something's wrong, the errors go back, **together with the values**."
    links: ["a ~> v", "v ..> a: errors", "a ..> f: errors + values"]
    hot: [v]
  - title: Saving
    text: "The server checks again. It may know more: \"This name's already taken.\" That's an error for a field as well."
    links: ["a ~> s"]
    hot: [s]
  - title: Done
    text: "The new state is displayed, isPending is false again."
    links: ["s -> a", "a ~> f"]
    hot: [f]
:::

:::note
kind: warning
title: React empties the form
text: |
  After an action has run, React resets uncontrolled fields to their `defaultValue`, **after an error as well**. That's why the example returns `values` and uses them as `defaultValue`. If you forget that, you're the clerk with the empty form.
:::

A button further down in the tree finds out with `useFormStatus()` whether its form is being sent, without a prop.

## When does an error appear?

:::sort
prompt: When does the message come?
buckets: [When leaving the field, When sending, Immediately while typing]
items:
  - {text: "There's an @ missing in the email", into: When leaving the field, why: "While typing it's always missing at first. Nobody wants to be scolded for the first letter."}
  - {text: "A required field was never touched", into: When sending, why: "Perhaps they're coming to it."}
  - {text: "The error's been shown, and is now being corrected", into: Immediately while typing, why: "As soon as it's right, the red goes away. That feels good."}
  - {text: "Password has at least 12 characters (a hint that ticks itself off)", into: Immediately while typing, why: "It's help and not a reproach."}
:::

Four things for the message itself: it's **at the field**, connected with `aria-describedby`. It says **what to do** ("Please enter the price without a currency symbol") and not "Invalid value". After a failed sending, the focus jumps to the first faulty field. And don't lock the send button because the form isn't complete: then nobody finds out what's missing.

## With a library?

For login, contact and settings: no. For 40 fields, lists that grow (add an item), dependent fields and several steps: **yes**. React Hook Form is widespread and fast, since it works uncontrolled. TanStack Form has very precise types. Both understand Zod schemas.

:::cards
title: Things that annoy users
items:
  - {front: "Pasting is forbidden", back: "Makes password managers useless, and so passwords worse."}
  - {front: "\"No spaces\" with a card number", back: "Remove them yourself. That's one line for you, and work for a million people."}
  - {front: "The page's been reloaded, everything's gone", back: "Save long forms as a draft, in localStorage or on the server."}
  - {front: "Date of birth with a calendar that starts today", back: "Three fields. Nobody clicks back 480 months."}
:::

:::quiz
questions:
  - q: "A contact form with three fields. How do you hold the values?"
    options: ["In a global store", "Uncontrolled, and read with FormData when sending", "In the URL", "One effect per field"]
    answer: 2
    why: Nothing reacts while typing, so no state is needed.
  - q: "You've checked everything with Zod in the browser. Does the server need to check again?"
    options: ["No, that would be double work", "Only for admins", "Only the email", "Yes, as anybody can send the request without your form"]
    answer: 4
    why: The check in the browser is for convenience. Ideally both use the same schema.
  - q: "The action returns an error, and all the fields are empty. Why?"
    options: ["React resets uncontrolled fields to defaultValue after the action", "A bug in the browser", "useActionState deletes state", "disabled fields are emptied"]
    answer: 1
    why: Return the values as well, and use them as defaultValue.
:::

:::video
youtube_id: -aBKrvK5Vn8
title: Learn useActionState In 8 Minutes - React Hooks Simplified
channel: Web Dev Simplified
minutes: 9
why: "Builds up a form with an action step by step."
:::

:::think
prompt: |
  An address form in four steps loses 30 percent of users in step 3. The team wants to use a more modern form library. What would you look at first?
answer: |
  A library alters nothing about what people experience. First look at **step 3**: which field do they stop at? Which error message is seen most often? Measure that, without recording the contents. Typical finds: a phone number is required, and nobody says what for. The postcode only accepts your own country's format. "State" is compulsory, though it doesn't exist there. On the phone, the wrong keyboard comes up. Someone goes back, and step 2 is empty. Then try it yourself, on an old phone, with a long double-barrelled name. The most effective improvement is usually **leaving out**: every field that isn't there can't be filled in wrongly. And ask whether it needs four steps at all, if six fields would be enough. Only once the content's right does it make sense to talk about the technology.
:::
