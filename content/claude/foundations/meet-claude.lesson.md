---
title: Meet Claude
level: beginner
minutes: 12
summary: What a language model does with your words, which Claude models exist today, and the four places you can use them.
outcomes:
  - Explain tokens and the context window to a colleague
  - Pick a sensible Claude model for a task
  - Tell the Claude app, Claude Code, the API and the Agent SDK apart
key_points:
  - A model reads tokens and writes tokens. It only knows its training data and what is in the context window right now.
  - The API keeps no memory between calls. Anything that looks like memory was put back into the context by software around the model.
  - Start with Opus 5.6, move down to Sonnet 5.6 or Haiku 5.5 when you have measured that the quality holds.
  - The app, Claude Code and the Agent SDK are software built around the same models.
references:
  - {kind: video, title: "Intro to Large Language Models", url: "https://www.youtube.com/watch?v=zjkBMFhNj_g", source: Andrej Karpathy, minutes: 60, why: "The best single hour on what a language model is, with no maths needed."}
  - {kind: video, title: "Transformers, the tech behind LLMs", url: "https://www.youtube.com/watch?v=wjZofJX0v4M", source: 3Blue1Brown, minutes: 27, why: "Watch this if you want to see what happens inside, with excellent animation."}
  - {kind: docs, title: Models overview, url: "https://platform.claude.com/docs/en/about-claude/models/overview", source: Claude docs, why: "The live table of models, prices and limits. Check it before you quote a number from this lesson."}
  - {kind: video, title: How I use LLMs, url: "https://www.youtube.com/watch?v=EWvNQjAaOHw", source: Andrej Karpathy, minutes: 131, why: "A long, practical tour of everyday use, once you know the basics."}
interview:
  - q: A colleague says "Claude remembered what I told it yesterday". What probably happened?
    level: beginner
    a: The model itself kept nothing. Either the old conversation was sent again, or the product saved a note and loaded it into the new context. In Claude Code that note could be CLAUDE.md or auto memory. This matters because you can inspect, edit and delete that text.
  - q: How would you choose between Opus, Sonnet and Haiku for a new feature?
    level: intermediate
    a: Start with the strongest model that fits the budget, get the feature working, and write down real examples with expected results. Then run the same examples on the cheaper models and compare the cost per finished task, including retries. Move down only where the results hold.
---
You type a sentence, and a few seconds later there is working code on your screen. It is easy to treat that as magic, and just as easy to be let down when it goes wrong. A small, accurate picture of what happens in between will make every later lesson in this course easier.

## A model reads tokens and writes tokens

Claude is a **large language model**. It takes in text and produces the text most fitting to come next, one small piece at a time. Those pieces are called **tokens**. A token is a short word, part of a longer word, or a punctuation mark. As a rough guide, 100 English words come to somewhere around 130 to 150 tokens, and code uses more.

Tokens matter for three practical reasons:

- **Price.** API usage is billed per token, with output costing more than input.
- **Speed.** Output is written token by token, so a longer answer takes longer.
- **Room.** The model can only consider so many tokens at once.

That last limit is the **context window**. Everything the model can see for this one reply has to fit in it: your question, earlier messages, files, instructions, and the reply itself.

:::slides
title: One reply, step by step
nodes:
  you: user 0,1 You
  app: service 2.6,1 The product | app or Claude Code
  ctx: doc 5.2,2.8 Context | all the text so far
  llm: llm 7.8,1 Claude
frames:
  - title: You write a message
    text: Your message goes to a product, not straight to the model. The product might be the Claude app, Claude Code or something you built.
    links: ["you ~> app: message"]
  - title: The product builds the context
    text: It gathers the instructions, the conversation so far, any files, and your new message into one long piece of text.
    links: ["app ~> ctx: assemble"]
  - title: The model reads all of it
    text: Claude reads the whole context from the start on every reply. It has no other knowledge of you or your project.
    links: ["ctx ~> llm: tokens"]
  - title: The reply comes back
    text: The model writes tokens until it is done. The product shows them to you and adds them to the conversation, ready for next time.
    links: ["llm ~> app: tokens", "app -> you: reply"]
:::

## What it knows, and what it doesn't

Claude has two sources of knowledge. The first is **training**: patterns learned from a huge amount of text, frozen at a cutoff date. The second is **the context**: whatever is in front of it now.

So Claude knows Python well, and knows nothing about the function you wrote this morning until someone shows it. When it lacks a fact it may still produce a confident sentence, because producing plausible text is what it does. The cure is rarely a sterner instruction. It is to put the missing fact in the context, or to give the model a tool to look it up.

:::note
kind: insight
title: The model has no memory of its own
text: |
  Each API call starts from nothing. If a product seems to remember you, software saved some text earlier and put it back into the context. That is good news: you can read that text, correct it and delete it.
:::

:::quiz
title: Where did that come from?
questions:
  - q: Claude calls a function `formatPrice()` that does not exist in your project. What is the most useful fix?
    options:
      - Tell it to be more careful
      - Let it read the module where the price helpers live
      - Start again and hope for a different answer
      - Ask it to think step by step
    answer: 2
    why: The function was a plausible guess made without the facts. Showing the real module removes the need to guess.
  - q: You close a chat and open a new one. What does the model itself carry over?
    options:
      - A summary of the old chat
      - Your preferences
      - Nothing
      - The last few messages
    answer: 3
    why: The model carries over nothing. A product may load saved notes into the new context, but that is the product at work.
:::

## The models you can choose

As of December 2026 there are four current models in everyday use. Prices are for the API, per million tokens.

| Model | Good for | Input | Output |
|---|---|---|---|
| **Haiku 5.5** | High volume, simple steps, fast replies | $0.10 | $0.50 |
| **Sonnet 5.6** | A strong balance of cost and quality | $2 | $10 |
| **Opus 5.6** | The default for serious work and coding | $4 | $20 |
| **Fable 5.2** | The hardest reasoning and the longest tasks | $8 | $40 |

All four have a context window of 1 million tokens and can write up to 128,000 tokens in one reply. Haiku's price goes up five times for prompts longer than 100,000 tokens.

A second control sits beside the model choice: **effort**. It sets how much thinking the model puts into each step, from `low` to `max`. Raising the effort on one model and moving to a larger model are two different ways to buy quality. We compare them in [Models, effort and cost](/learn/claude/working-well/models-effort-and-cost).

:::note
kind: tip
title: A default that rarely disappoints
text: Begin with Opus 5.6 at its default effort. Once the work succeeds, try the same work on a cheaper model. Going down from something that works is much easier than debugging a weak result and wondering whether the model or your prompt is to blame.
:::

:::video
youtube_id: zjkBMFhNj_g
title: "[1hr Talk] Intro to Large Language Models"
channel: Andrej Karpathy
minutes: 60
why: "Watch the first 25 minutes now: what a model file is, how training works, and why models make things up. It was recorded in 2023, so skip any talk of which model is best."
:::

## Four ways to use Claude

The same models sit behind several products. What changes is the software around the model, often called the **harness**: which tools it has, what it puts in the context, and who runs it.

:::compare
title: Who is it for?
tabs:
  - label: Claude app
    text: |
      A chat product on the web, desktop and phone. You ask, read, and ask again. It can search the web, work with your files and connect to services such as your calendar.

      **Use it for** thinking, writing, research and one-off questions.
  - label: Claude Code
    text: |
      A coding agent that works inside your project. It reads files, edits them, runs commands and checks its own results. You can use it in a terminal, an editor, the desktop app or a browser.

      **Use it for** real changes to real codebases. Modules 2 to 5 of this course are about it.
  - label: Claude API
    text: |
      A web endpoint you call from your own program: messages in, a message out. You decide everything around it.

      **Use it for** building Claude into your product. Module 6 covers it.
  - label: Agent SDK
    text: |
      Claude Code's own engine as a Python or TypeScript library, with its file, shell and search tools included.

      **Use it for** your own agents that work with files and commands on machines you run. Module 7 compares it with the other ways to build agents.
:::

:::sort
prompt: Which one fits best?
buckets: [Claude app, Claude Code, Claude API, Agent SDK]
items:
  - {text: "Fix a failing test in your repository", into: Claude Code, why: "It needs to read files, run the test and edit code."}
  - {text: "Label 200,000 support tickets every night", into: Claude API, why: "One well-defined call per ticket, started by your own program."}
  - {text: "Compare three job offers with you", into: Claude app, why: "A conversation, with no code to run."}
  - {text: "Ship a tool that repairs customers' config files on your servers", into: Agent SDK, why: "Your program needs an agent that edits files and runs commands."}
:::

Next we look at the skill that pays off in all four: writing a prompt that gets what you want.
