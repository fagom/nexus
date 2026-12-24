---
title: Estimating tokens, latency and cost
level: beginner
minutes: 13
summary: Four small calculations on the back of an envelope that tell you if an idea is affordable, and where the money goes.
outcomes:
  - Turn words and pages into tokens
  - Estimate the cost of a feature for a month
  - Estimate how long a user waits, and what to change if it's too long
key_points:
  - A token is roughly three quarters of an English word.
  - Output tokens cost several times more than input tokens, and take most of the time.
  - In a long chat the history is sent again with every message. That's usually the largest cost.
  - Multiply before you build. Being right within a factor of two is enough.
references:
  - {kind: docs, title: Claude API pricing, url: "https://platform.claude.com/docs/en/about-claude/pricing", source: Claude docs, minutes: 10, why: "Real prices to calculate with. Compare them with those of other providers."}
  - {kind: docs, title: Token counting, url: "https://platform.claude.com/docs/en/build-with-claude/token-counting", source: Claude docs, minutes: 6, why: "How to count exactly instead of guessing, before you send anything."}
  - {kind: docs, title: Reducing latency, url: "https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency", source: Claude docs, minutes: 8, why: "The standard list of ways to make an answer arrive sooner."}
interview:
  - q: Estimate the monthly cost of a support assistant with 20,000 conversations a day.
    level: intermediate
    a: I state assumptions first. Six turns for each conversation, a 2,000-token prompt with instructions and sources, a history that grows by about 300 tokens a turn, and 200 tokens of output. That is about 16,500 input and 1,200 output tokens for each conversation. At 2 dollars and 10 dollars per million, it's 3.3 cents and 1.2 cents, so 4.5 cents. Times 20,000 is 900 dollars a day, or 27,000 a month. Caching the fixed part would remove much of that. I'd also ask what a human conversation costs, since that is the number to compare with.
  - q: An answer takes nine seconds. How do you find out why?
    level: intermediate
    a: I split it into the time before the model starts, the time to the first token, and the time for writing. If the writing dominates, I shorten the answer or choose a faster model. If the first token is late, I look at a long prompt without caching, or at a lot of thinking. If neither, it's my own code, often several lookups in a row that could run at the same time.
---
"How much will this cost?" is the first question from every manager, and the usual reply is "it depends". It does depend. But you can work out the answer in two minutes, well enough to decide.

You need four numbers: tokens in, tokens out, price and speed.

## From words to tokens

A model reads and writes **tokens**, which are pieces of words. For ordinary English text, a good rule is:

- 1 token is about **¾ of a word**, so 1,000 tokens are about 750 words
- a printed page is about **600 tokens**
- code, tables and many other languages need **more** tokens for the same content

So a ten-page policy is around 6,000 tokens. A short reply is 150.

## What it costs

Prices are given per **million** tokens, separately for input and output. Output costs more, often five times as much. As an example, let's take a model at \$2 per million tokens in and \$10 per million out, which is what Claude Sonnet 5.6 costs in December 2026.

One question to Kite's assistant, with instructions and a few looked-up passages:

| | Tokens | Price per million | Cost |
|---|---|---|---|
| Input: instructions, passages, question | 3,000 | \$2 | \$0.0060 |
| Output: the answer | 200 | \$10 | \$0.0020 |
| **Together** | | | **\$0.0080** |

Not quite one cent. With 10,000 questions a day, that's \$80 a day or about \$2,400 a month. Now you have something to discuss. Is an answered question worth a cent? If the alternative is a call to a person, clearly yes.

:::quiz
questions:
  - q: "You want to summarise 50,000 documents of 5 pages each, at $2 per million input tokens. What's the input cost, roughly?"
    options: ["About $3", "About $300", "About $3,000", "About $30,000"]
    answer: 2
    why: "50,000 × 5 pages × 600 tokens = 150 million tokens. Times $2 is $300. The short summaries add a little more."
  - q: "Where would you look first to make this cheaper: the 3,000 input tokens or the 200 output tokens in the table above?"
    options: ["The input, since it's three quarters of the cost", "The output, since it's dearer per token", "It makes no difference", "Neither, change the model at once"]
    answer: 1
    why: "Multiply before you optimise. Output has the higher price, but here there's fifteen times more input."
:::

## The surprise: conversations

A model has no memory of its own. With each new message, your system sends **the whole conversation again**. So a chat doesn't cost the same for each message. It gets dearer as it goes on.

:::bars
title: Input tokens sent with each message
unit: tokens
caption: "2,000 tokens of instructions, plus a history that grows by 500 tokens with each round."
items:
  - {label: "Message 1", value: 2000}
  - {label: "Message 5", value: 4000}
  - {label: "Message 10", value: 6500}
  - {label: "Message 20", value: 11500}
:::

Added up, the twenty messages cost about 135,000 input tokens. Not 20 × 2,000 = 40,000, as people often guess. Agents are the extreme case. They may call the model a hundred times for one task, each time with everything that happened so far.

There are two remedies, and both get their own lesson. **Prompt caching** makes the repeated part much cheaper, in this example a twentieth of the price. And **summarising** the older part keeps the history short.

## How long it takes

A user's waiting time has three parts:

:::slides
title: Where the seconds go
nodes:
  u: user 0,1.5 User
  s: service 3.6,1.5 Your code
  d: db 3.6,4 Lookups
  m: llm 8,1.5 Model
frames:
  - title: "1. Before the model"
    text: Your own code checks who is asking and looks things up. Often 100 to 500 milliseconds, and more if the lookups run one after another.
    links: ["u ~> s: question", "s <-> d: 300 ms"]
  - title: "2. Until the first token"
    text: The model reads the entire input before it writes anything. A longer prompt means a longer wait. If the model thinks first, that adds seconds.
    links: ["s ~> m: 3,000 tokens"]
  - title: "3. Writing"
    text: Tokens arrive one after another, for example 80 per second. An answer of 400 tokens takes five seconds, whatever you do about the rest.
    links: ["m ~> s: 80 tokens/s", "s ~> u: word by word"]
:::

So the simple formula is:

> **waiting time = lookups + time to first token + (output tokens ÷ speed)**

With 0.3 s, 0.8 s and 400 ÷ 80 = 5 s, that's about 6 seconds. And you can see at once what would help. A cleverer lookup saves 0.2 seconds. **Asking for a shorter answer saves 2.5.**

If you stream the text, the user sees something after 1.1 seconds. The total is the same, and it feels completely different.

:::sort
prompt: "The answer takes six seconds, and five of them are writing. What helps?"
buckets: [Helps a lot, Hardly helps]
items:
  - {text: "Ask for three sentences and not three paragraphs", into: Helps a lot, why: "Half the tokens take half the time."}
  - {text: "Show the words as they arrive", into: Helps a lot, why: "The total stays the same, but the wait before the first word is all that people feel."}
  - {text: "A faster database", into: Hardly helps, why: "It improves the 0.3 seconds."}
  - {text: "A shorter list of instructions", into: Hardly helps, why: "It speeds up the reading, which wasn't the problem."}
:::

## Think in cases, not in averages

One more warning about your estimate. **Averages hide the expensive users.** If most questions are short and one in a hundred comes with a 300-page PDF, that one costs as much as many of the others together. Estimate the ordinary case *and* the worst one. Then set a limit: a maximum size, a maximum for each user and day, and an alert on the total.

:::order
prompt: Your manager asks for the monthly cost of an idea. How do you get there?
items:
  - Write down the tokens for one typical request
  - Multiply by the price for input and for output
  - Multiply by the requests in a month
  - Repeat it for the most expensive kind of request
  - Compare the result with what the work costs today
why: "The last step turns a number into a decision. $2,400 a month is a lot for a toy, and nothing at all if it answers half of the support calls."
:::

:::note
kind: tip
title: Then measure
text: "An estimate is for deciding whether to start. Every response from the API tells you the exact number of tokens that were used. Log it from the first day, together with the feature and the user, and compare it with your envelope after a week."
:::

:::think
prompt: |
  A coding agent makes 60 model calls for one task. The context starts at 20,000 tokens and grows by 1,500 with each call. Each call writes 300 tokens. At $2 and $10 per million tokens, what does a task cost without caching? What would caching change, if reading cached tokens costs a twentieth?
answer: |
  Input: the average context is about 20,000 + 1,500 × 30 = 65,000 tokens. Times 60 calls is 3.9 million tokens, or $7.80. Output: 60 × 300 = 18,000 tokens, or $0.18. So about $8, and nearly all of it is reading the same text again and again. With caching, almost everything in each call has been read before. Those 3.8 million tokens cost $0.38 rather than $7.60. The new part, about 110,000 tokens in total, is written to the cache for slightly more than the normal price, roughly $0.28. Together with the output that's below $1. Without caching, agents like this wouldn't be affordable, which is why it has its own lesson.
:::
