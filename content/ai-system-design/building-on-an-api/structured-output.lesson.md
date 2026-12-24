---
title: Structured output
level: beginner
minutes: 12
summary: How to get data from a model that your program can rely on, and what a perfect format doesn't tell you.
outcomes:
  - Define a schema that helps the model to answer well
  - Explain how a format can be guaranteed
  - Check what a schema can't check
key_points:
  - Ask for data through a schema, and not through a sentence in the prompt.
  - The format can be guaranteed. The content can't.
  - Names, descriptions and an explicit "unknown" make the answers better.
  - Validate the values in code, and send a clear error back once if they're wrong.
references:
  - {kind: docs, title: Structured outputs, url: "https://platform.claude.com/docs/en/build-with-claude/structured-outputs", source: Claude docs, minutes: 15, why: "How to switch it on, which schemas work, and what the limits are."}
  - {kind: docs, title: Instructor, url: "https://python.useinstructor.com/", source: Instructor, minutes: 10, why: "A small library that does schema, validation and retry for many providers. Good code to learn from."}
  - {kind: docs, title: Creating your first schema, url: "https://json-schema.org/learn/getting-started-step-by-step", source: JSON Schema, minutes: 12, why: "If JSON Schema is new to you, start here."}
interview:
  - q: How can a provider guarantee that the output matches a schema?
    level: advanced
    a: With constrained decoding. The schema is turned into a kind of grammar. At each step it says which tokens may come next, and all others get a probability of zero before sampling. So text that breaks the schema can't be produced. It can still be cut off by the length limit or by a refusal, so I check the stop reason before I parse.
  - q: Your extraction returns valid JSON every time, but the amounts are sometimes wrong. What do you do?
    level: intermediate
    a: The schema has done its job, so now I check the meaning. Do the items add up to the total? Is the date in the past? Does the invoice number occur in the text? I ask for the exact quote for each value, which I can search for in the document. If a check fails, I send the error back once, and then to a person. The failures go into my test set.
---
A supplier's invoice arrives as a PDF. Your program needs a date, a total and a list of items. The first version asks nicely: *"Please answer in JSON."*

It works on Monday. On Tuesday the answer begins with "Sure! Here's the JSON:". On Wednesday the total is `"approx. 1,200"`. Each time the program crashes, someone adds a line to the prompt.

There's a better way, and today every large provider offers it.

## Ask with a schema

A **schema** describes the form that you expect: which fields there are and what type each one has. You send it with the request, and the answer comes back in exactly that form.

```json
{
  "type": "object",
  "properties": {
    "invoice_number": { "type": ["string", "null"], "description": "As printed. Null if there is none." },
    "issued_on":      { "type": ["string", "null"], "description": "Date of issue, YYYY-MM-DD. Not the due date." },
    "currency":       { "enum": ["EUR", "GBP", "USD", "other"] },
    "total":          { "type": ["number", "null"], "description": "The final amount to pay, including tax." },
    "problems":       { "type": "array", "items": { "type": "string" }, "description": "Anything unreadable or contradictory." }
  },
  "required": ["invoice_number", "issued_on", "currency", "total", "problems"]
}
```

How can they promise the form? Remember that a model gives odds for each next token, and then one is picked. With a schema, the system **removes every token that would break the form** before picking. After `"total":` only a number or `null` can follow. The word "approx." is no longer possible.

:::slides
title: Why the form can't break
nodes:
  m: llm 0,1.5 Model
  o: queue 4.6,1.5 Odds
  g: guardrail 9,1.5 Schema
  r: doc 13,1.5 Output
frames:
  - title: The model hands out odds
    text: "The output so far is `\"total\": `. The model likes *approx.* 40%, *1200* 35%, *\"* 20%."
    links: ["m ~> o: next token?"]
  - title: The schema crosses out
    text: Only a number or null is allowed here. All other tokens drop to zero, however likely they were.
    links: ["o ~> g: approx.? not allowed"]
  - title: Only the allowed ones are left
    text: "*1200* wins. The form is right, not because the model tried hard, but because nothing else was possible."
    links: ["g ~> r: 1200"]
:::

:::note
kind: insight
title: Form and truth are two different things
text: "The schema guarantees that `total` is a number. It doesn't guarantee that it's the right number. After a while people forget this, because the output looks so tidy."
:::

## A schema is also a prompt

The model reads your field names and descriptions. So a good schema makes the *content* better too.

:::compare
title: Small changes, better answers
tabs:
  - label: Say which one
    text: |
      **Weak:** `date`

      **Better:** `issued_on`, "Date of issue. Not the due date."

      An invoice has three dates. Without a hint you'll get any of them.
  - label: Allow “unknown”
    text: |
      **Weak:** `total` must be a number.

      **Better:** `total` may be `null`.

      If a number is demanded, you'll get one, invented if need be. **Forcing an answer means forcing a guess.**
  - label: Choices, not free text
    text: |
      **Weak:** `category` is a text.

      **Better:** `category` is one of six values, among them `other`.

      Then your reports don't fill up with "billing", "Billing" and "payments".
  - label: Reasons first
    text: |
      **Weak:** `is_fraud`, then `reason`.

      **Better:** `observations`, then `is_fraud`.

      The model writes from top to bottom. If the verdict comes first, the reasons are made up to fit it.
:::

:::quiz
questions:
  - q: "The field `delivery_date` is required, but some documents don't have one. What will you get?"
    options: ["An error", "An empty answer", "The model asks back", "An invented date, in the correct format"]
    answer: 4
    why: "The schema leaves no other way. Allow `null`, and say in the description when to use it."
  - q: "Why should `reasoning` come before `verdict` in a schema?"
    options: ["It's easier to read", "It saves tokens", "The model writes in order, so the verdict can build on the reasons", "Schemas are sorted by the alphabet"]
    answer: 3
    why: "In the opposite order, the verdict is a quick guess, and the reasons defend it afterwards."
:::

## Then check the meaning

What the schema can't do is a job for ordinary code. For an invoice there are plenty of simple checks:

- Do the items add up to the total?
- Is the date a real day, and not in the future?
- Does the invoice number actually occur in the text?

That last kind is powerful. Let the model return the **exact quote** for each value, and search for the quote in the document. If it isn't there, it was invented.

:::order
prompt: An invoice arrives. Put a robust way of processing it in order.
items:
  - The model extracts the fields into the schema
  - Check that the answer is complete and wasn't cut off
  - Code checks sums, dates and quotes
  - If a check fails, ask again once with the exact error
  - What still fails goes to a person
why: "One retry with a precise error repairs a good share of the failures. More than one or two rarely helps, and it costs money."
:::

The error message for the retry should say what's wrong: *"The items add up to 1,180 and total is 1,200. Check whether shipping is missing."* "Invalid" isn't something that anyone can learn from, a model included.

:::note
kind: warning
title: Three ways to still get broken output
text: "The answer reached the **length limit** and stops in the middle. The model **declined** to answer. Or your schema uses a feature that the provider doesn't support. Look at the stop reason before you parse, and treat these cases separately."
:::

## When not to use it

Structure isn't always better. If you want a good **text**, let the model write text. Squeezing an essay into fields makes it stiff. And for a hard question, let the model think freely first and convert the result in a second step, or put a free text field in front.

:::sort
prompt: Schema or free text?
buckets: [Schema, Free text]
items:
  - {text: "Read the order number and the problem from an email", into: Schema, why: "Your program continues with these values."}
  - {text: "A reply to an upset customer", into: Free text, why: "A person reads it. Form isn't the point."}
  - {text: "Which of our five teams should handle this?", into: Schema, why: "One of five values. Nothing else is useful."}
  - {text: "A one-page summary for the management", into: Free text, why: "At most a heading for each section, as a wish in the prompt."}
:::

:::think
prompt: |
  You extract data from 10,000 old contracts, and there is no list of correct answers. How do you find out how good the extraction is, without reading 10,000 contracts?
answer: |
  Use several weak signals together. Automatic checks for all of them: does each quote occur in the document, are the dates plausible, does the end lie after the start? Then run a second extraction with another model or another prompt and compare. Where both agree, the value is probably right. Where they differ, someone should look. Then draw 200 contracts at random and check them by hand, field by field. That gives you an honest error rate for the whole pile, for each field. You'll probably find that most fields are excellent and one or two are bad. Those need a better description, or a person.
:::
