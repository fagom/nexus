---
title: Structured output
level: intermediate
minutes: 11
summary: Get data your program can rely on, and know what a schema can promise and what it can't.
outcomes:
  - Get a validated object back from Claude
  - Design a schema that leaves room for "I don't know"
  - Tell a correct format apart from a correct answer
key_points:
  - Use the API's structured output. Don't ask for JSON in the prompt and hope.
  - A schema guarantees the shape. It says nothing about whether the values are true.
  - Give the model a way to say that something is missing, or it will invent a value.
  - Check stop_reason first, because a cut-off or refused reply has no usable object.
references:
  - {kind: docs, title: Structured outputs, url: "https://platform.claude.com/docs/en/build-with-claude/structured-outputs", source: Claude docs, why: "Supported schema features and limits, with examples for each SDK."}
  - {kind: docs, title: Pydantic models, url: "https://docs.pydantic.dev/latest/concepts/models/", source: Pydantic docs, why: "The Python library used here to describe the shape."}
  - {kind: docs, title: Handling stop reasons, url: "https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons", source: Claude docs, why: "Why a successful response can still have no usable output."}
interview:
  - q: Your extraction returns valid JSON every time, yet customers complain about wrong invoice totals. How do you approach it?
    level: advanced
    a: The shape is guaranteed and the content isn't. I would add checks in code, such as whether the lines add up to the total and whether the currency is known, and send failures to a person. I would ask for the exact text the total was read from, to make checking quick. Then I would label a set of real invoices and measure accuracy per field, so that every change can be judged.
  - q: When would you use a strict tool and not structured output?
    level: intermediate
    a: Use structured output when the reply itself is the data. Use a strict tool when the model has to choose among actions, or act several times, and each call needs valid parameters. Both rely on the same mechanism.
---
A person can read "The total is about forty euros, I think." A program can't. As soon as code reads Claude's reply, you want data with a fixed shape. There is a reliable way to get it, and it still leaves one important question open.

## From hoping to knowing

The old way was a sentence in the prompt: "Answer only in JSON." It worked most of the time. Then one reply began with "Here is the JSON you asked for:" and the night job crashed.

With **structured output** you give the API a schema, and the output is held to it while it is being written. In Python, describe the shape as a class:

```python
from typing import Literal
from pydantic import BaseModel, Field
import anthropic

class Ticket(BaseModel):
    category: Literal["billing", "bug", "how_to", "other"]
    urgent: bool = Field(description="True only if the customer can't work at all")
    order_id: str | None = Field(description="Null if no order number is mentioned")
    summary: str = Field(description="One sentence, no customer names")

client = anthropic.Anthropic()
response = client.messages.parse(
    model="claude-opus-5-6",
    max_tokens=4000,
    messages=[{"role": "user", "content": f"Classify this email:\n\n{email}"}],
    output_format=Ticket,
)

if response.stop_reason != "end_turn":
    raise RuntimeError(f"no usable result: {response.stop_reason}")

ticket = response.parsed_output      # a real Ticket object
```

No text around it, no missing brackets, no surprising category.

:::slides
title: What happens to an email
nodes:
  mail: doc 0,1 Email
  c: llm 2.8,1 Claude | held to the schema
  chk: guardrail 5.8,1 Your checks | are the values plausible?
  db: db 8.8,0 Ticket system
  man: user 8.8,2 A person
frames:
  - title: The schema shapes the output
    text: While Claude writes, only text that fits the schema is possible. A category you didn't list can't appear.
    links: ["mail ~> c: text + schema"]
  - title: You get an object
    text: The right fields with the right types. This much is guaranteed if the reply finished normally.
    links: ["c ~> chk: Ticket"]
  - title: Your code checks the meaning
    text: Does the order number exist? Does it belong to this customer? The schema can't know that.
    links: ["chk ~> db: plausible"]
  - title: Doubtful cases go to a person
    text: It is better to look at five in a hundred than to have five wrong ones go through unnoticed.
    links: ["chk ~> man: odd or unsure"]
:::

## Right shape, wrong answer

This is the most important sentence in the lesson: **a schema guarantees the form and not the truth**. `{"total": 41.90}` is perfect JSON, even if the invoice says 419.00.

:::quiz
questions:
  - q: "What does structured output guarantee when the reply ended normally?"
    options: ["The values are correct", "The document was read completely", "The same result every time", "The fields and types match your schema"]
    answer: 4
    why: It's a promise about shape only. You have to check the content yourself.
  - q: "An email mentions no order number, and your schema has `order_id: str`. What happens?"
    options: ["The API returns an error", "The model has to put something there, and may invent a number", "The field is left out", "The reply is empty"]
    answer: 2
    why: The schema demands text, so text is what you get. Allow null, and say when to use it.
:::

## Leave room for "I don't know"

Most invented values come from a schema that forces an answer. Build in honest ways out:

| Instead of | Better |
|---|---|
| `order_id: str` | `order_id: str \| None`, with "null if not mentioned" |
| Categories A, B, C | A, B, C and `other` |
| `date: str` | `date: str \| None`, plus "never guess from the context" |
| Only the value | The value and `source_quote`, the exact words it came from |

The quote is a small trick with a large effect. Your code can check that the quoted words are really in the document, and a person can judge the result at a glance.

:::note
kind: tip
title: Order your fields like a train of thought
text: |
  The model writes the fields from top to bottom. Put the evidence before the verdict: first `source_quote`, then `reason`, and `category` last. That way the decision rests on what was just written, and not the other way round.
:::

## Two ways to use a schema

:::compare
tabs:
  - label: The reply is the data
    text: |
      Use **structured output**, as above.

      For extraction, classification, or filling in a form. One request, one object.
  - label: An action needs valid input
    text: |
      Set `strict: true` on a **tool**. Now the parameters are guaranteed to match its schema.

      For agents that choose among several actions. The current models can't be *forced* to call a certain tool, so tell them in the prompt when it's needed.
:::

Keep schemas simple. Deep nesting and dozens of optional fields make mistakes more likely. If a schema has grown past thirty fields, two smaller requests are often more accurate than one.

:::sort
prompt: Who should catch this problem?
buckets: [The schema, Your code, A person]
items:
  - {text: "The category is spelled “Biling”", into: The schema, why: "A fixed list of values rules it out."}
  - {text: "The invoice lines don't add up to the total", into: Your code, why: "Simple arithmetic, so check it every time."}
  - {text: "The contract has two clauses that contradict each other", into: A person, why: "It needs judgement, and a mistake would be expensive."}
  - {text: "The date is text and not a date", into: The schema, why: "Types and formats are exactly its job."}
  - {text: "The order number belongs to another customer", into: Your code, why: "Only your database knows."}
:::

## When there's no object

Three situations leave you without a usable result, and none of them looks like a network error:

- **`max_tokens`**: the reply was cut off. Set the limit at about twice the size you expect, and leave room for thinking.
- **`refusal`**: the request was declined.
- **`schema_enforcement_failed`**: the output never fitted the schema. Throw it away and try again.

Look at `stop_reason` before you touch `parsed_output`, and decide in advance what your program does then.

:::think
prompt: |
  You extract the notice period from rental contracts. Design three fields that make the result easy to trust.
answer: |
  For example: `source_quote`, the exact sentence, or null if there is none. Then `notice_period_days`, a whole number or null. And `needs_review`, true if there are several periods or the wording is unclear, with a short `review_reason`. In code, check that the quote appears in the contract word for word, and that the number lies between, say, 1 and 365. Whatever fails goes to a person, who sees the quote right away and needs ten seconds and not ten minutes.
:::
