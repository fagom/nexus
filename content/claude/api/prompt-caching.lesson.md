---
title: Prompt caching
level: intermediate
minutes: 12
summary: Pay a fraction of the price for text you send again and again. It takes one line to turn on, and one careless timestamp to lose.
outcomes:
  - Explain why caching works on the beginning of a prompt only
  - Order a prompt so that the cache survives
  - Find out why a cache isn't being used
key_points:
  - A cache hit needs an identical beginning. One changed character ends the match right there.
  - Put stable things first and changing things last.
  - The order is always tools, then system, then messages.
  - Look at cache_read_input_tokens. If it stays at zero, something at the front is changing.
references:
  - {kind: docs, title: Prompt caching, url: "https://platform.claude.com/docs/en/build-with-claude/prompt-caching", source: Claude docs, why: "Prices, minimum sizes and lifetimes for each model."}
  - {kind: docs, title: Pricing, url: "https://platform.claude.com/docs/en/about-claude/pricing", source: Claude docs, why: "Current prices for normal, cached and batch tokens."}
  - {kind: docs, title: How Claude Code uses prompt caching, url: "https://code.claude.com/docs/en/prompt-caching", source: Claude Code docs, why: "A real product built around the cache, and what breaks it."}
interview:
  - q: Your cache hit rate is zero although you added cache_control. How do you find the cause?
    level: advanced
    a: Log two full requests in a row and compare them from the start. The first difference is the cause. Usual suspects are a date in the system prompt, tools in a changing order, JSON with unsorted keys, a user's name near the top, or a prefix that is too short. If the requests are identical, check whether they are too far apart in time or use different models.
  - q: Why is changing the tool list in the middle of a conversation so expensive?
    level: intermediate
    a: Tools come first in the rendered prompt. Any change there alters the beginning, so the cache for the system prompt and the whole conversation is lost and everything is processed at the full price again. Keep the list fixed, or use tool search, which adds definitions at the end.
---
An assistant with a ten-page instruction reads those ten pages again for every message, and you pay for it each time. **Prompt caching** lets the API keep the work it has already done. Reading from the cache costs a **twentieth** of the normal input price on Opus 5.6, and replies start sooner.

## What a cache hit costs

Suppose your instructions and tools come to 20,000 tokens, and you make 100 requests within a few minutes on Opus 5.6:

:::bars
title: Cost of the repeated 20,000 tokens over 100 requests
unit: "$"
caption: "Our arithmetic with Opus 5.6 prices per million tokens: $4 normal input, $5 to write the cache, $0.20 to read it. New input and output come on top."
items:
  - {label: Without caching, value: 8, note: "100 × 20,000 at $4"}
  - {label: With caching, value: 0.5, note: "1 write at $5, 99 reads at $0.20"}
:::

Writing costs a little more than normal input: 1.25 times for a cache that lives five minutes, and twice as much for one that lives an hour. Each read refreshes the short one. So with the five-minute cache, you are already ahead on the **second** request.

## Only the beginning counts

A cache isn't a search for similar text. The API compares your prompt with an earlier one **from the first character on** and stops at the first difference. Everything before that point is read from the cache. Everything after it is processed as new.

:::slides
title: Where the match ends
nodes:
  t: tool 0,1 Tools | 6,000
  s: doc 2.8,1 System | 14,000
  h: note 5.6,1 History | 9,000
  n: user 8.4,1 New message | 50
frames:
  - title: Request 1 fills the cache
    text: Nothing is stored yet. Tools, system prompt and messages are processed in this order and saved up to your marker.
    links: ["t -> s", "s -> h", "h -> n"]
    all: true
  - title: Request 2 has the same beginning
    text: Tools, system prompt and history are identical, so they are read from the cache. Only the new message is processed at the normal price.
    hot: [n]
    links: ["t -> s: cached", "s -> h: cached"]
    all: true
  - title: Now someone adds the time to the system prompt
    text: "“It is 14:03:27.” The match ends inside the system prompt. The rest of it, the history and the new message are all processed again."
    hot: [s, h, n]
    links: ["t -> s: cached"]
    all: true
  - title: Changing a tool is the worst case
    text: Tools are at the very front. Add one, remove one or shuffle the order, and nothing after it can be used.
    hot: [t, s, h, n]
    all: true
:::

From this follows the only design rule you need: **stable things first, changing things last**.

:::order
prompt: Arrange these parts of a prompt so the cache helps as much as possible.
items:
  - Tool definitions, sorted by name
  - Company rules, the same for everyone
  - The customer's profile, the same during this conversation
  - The conversation so far
  - The new message, with the current time
why: Each part changes more often than the one before it, so a change disturbs as little as possible of what comes after.
:::

## Turning it on

For most applications one line will do. It puts the marker on the last part that can be cached, and moves along as the conversation grows:

```python
response = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=16000,
    cache_control={"type": "ephemeral"},
    system=COMPANY_RULES,
    tools=TOOLS,
    messages=history,
)
```

If many users share the same long instructions, set a marker there yourself. Then all of them use one cache, even though their conversations differ:

```python
system=[{
    "type": "text",
    "text": COMPANY_RULES,
    "cache_control": {"type": "ephemeral", "ttl": "1h"},
}]
```

You can set up to four markers per request. Very short prompts aren't cached at all. On the current models the minimum is 512 tokens.

:::note
kind: tip
title: Which lifetime?
text: "Five minutes is right for a busy service or an active chat, since each read starts the clock again. Choose an hour if requests come every ten or twenty minutes, or if people take breaks between messages."
:::

## What quietly breaks it

A lost cache causes no error. The answers stay correct, and only the bill changes. Look out for these:

| At the front of the prompt | What to do |
|---|---|
| The current date and time | Move it to the last message. Often the day is enough |
| A request id or random number | Leave it out, and log it in your own system |
| JSON with keys in changing order | Sort the keys |
| The user's name in the system prompt | Put it in the messages |
| Tools that differ per user | Send everyone the same list, and check permissions in code |
| Switching the model halfway | Each model has its own cache. Give side jobs a separate conversation |

:::quiz
questions:
  - q: "A system prompt begins with “Hello {name}, today is {date}.” followed by 15,000 tokens of rules. What does caching save across all users?"
    options: ["Almost nothing", "About 95%", "Exactly half", "Everything except the name"]
    answer: 1
    why: The match ends at the name, in the first line. Move both to the end, and the 15,000 tokens can be shared.
  - q: "You need to tell the model halfway through that the user has upgraded to a paid plan. How do you keep the cache?"
    options: ["Edit the system prompt", "Start a new conversation", "Add a system message at the end of the messages", "Add a new tool"]
    answer: 3
    why: Appending leaves the beginning untouched. The current models accept a message with the role system in the conversation.
:::

## Check that it works

Each response tells you what happened:

```python
u = response.usage
print("from cache:", u.cache_read_input_tokens)
print("written:   ", u.cache_creation_input_tokens)
print("new:       ", u.input_tokens)
```

`input_tokens` counts only what was **neither read from nor written to** the cache. The full size of the prompt is all three together. Put the share of cached tokens on a dashboard and set an alert. A drop usually means that someone changed the front of the prompt in the last release.

:::compare
title: Reading the numbers
tabs:
  - label: Read is high
    text: "Healthy. A long conversation usually gets more than 90% of its input from the cache."
  - label: Written is high every time
    text: "You keep paying for writes and never read them. Something before the marker differs in each request. Compare two requests."
  - label: Both are zero
    text: "Nothing is cached. Either there is no marker, or the prompt is shorter than the minimum."
:::

:::think
prompt: |
  A nightly job asks 40 different questions about the same 200-page document. It sends the question first and then the document. What would you change?
answer: |
  Swap them: **the document first**, with a marker at its end, and the question last. As it stands, the prompt differs from the first word, so the document is processed 40 times. Send the first request, wait until its reply begins, and then send the rest, because parallel requests can't read a cache that isn't written yet. As the job runs at night, also look at the Batch API, which halves the price.
:::
