---
title: Choosing and routing between models
level: intermediate
minutes: 12
summary: The strongest model for everything is expensive, and the smallest one isn't good enough. How to choose, and when to mix.
outcomes:
  - Choose a model with your own tests and not with a ranking
  - Compare routing, cascading and simply using less effort
  - Plan for a provider that is down or a model that disappears
key_points:
  - Start with a strong model to find out what's possible. Then look for a cheaper one that passes your tests.
  - Compare the cost of a finished task, not of a token.
  - Before you build a router, try one good model with less effort.
  - Keep the model's name in configuration. You'll change it more often than you think.
references:
  - {kind: video, title: "The State of Model Routing", url: "https://www.youtube.com/watch?v=QHBjufYK8TA", source: AI Engineer, minutes: 48, why: "NVIDIA, Cognition and OpenRouter discuss what works, in August 2026."}
  - {kind: paper, title: "RouteLLM", url: "https://arxiv.org/abs/2406.18665", source: Ong and others, minutes: 30, why: "Trains a router on human preferences and shows the trade between cost and quality."}
  - {kind: paper, title: "FrugalGPT", url: "https://arxiv.org/abs/2305.05176", source: Chen and others, minutes: 30, why: "The early paper on cascades. The idea has aged well, even though the models haven't."}
interview:
  - q: Your LLM bill is too high. Would you build a router?
    level: advanced
    a: Not first. I'd check caching, the length of prompts and answers, and the effort level, because those often save more with no risk to quality. Then I'd look at which kinds of request cause the cost. If one simple kind dominates, I move that kind to a small model with a fixed rule, which isn't really a router at all. A learned router comes last, since it can be wrong, needs its own evals, and splits the cache between models.
  - q: How do you prepare for a model being retired by the provider?
    level: intermediate
    a: The name is in one place in the configuration. I have a test set that runs against any model, and I run it against new versions when they come out, not on the last day. The prompts avoid tricks that depend on one model. Then a change is a week of comparison and not a crisis. I also subscribe to the provider's deprecation notices.
---
Kite's assistant handles three kinds of messages. "Where's my parcel?" A question about which fork fits which frame. And now and then a furious email with four problems in it.

The strongest model does all three very well. It also costs twenty times as much as the smallest, and two thirds of the messages are about parcels.

## Choosing one model

Begin with **one** model, and choose it by experiment. Public rankings tell you which models are worth a try. They don't tell you which one is good at *your* task.

:::order
prompt: How do you choose a model for a new feature?
items:
  - Collect 50 real tasks and a way to judge the result
  - Try a strong model, to learn what's possible
  - Improve the prompt until you're satisfied
  - Run the same tasks on smaller models
  - Take the cheapest one that's still good enough
why: "If you start with the small one and it fails, you won't know whether the model or the prompt is to blame. Starting at the top answers that first."
:::

When you compare, count the **cost of a finished task**. A cheap model that needs three attempts, or whose mistakes are cleaned up by a person, isn't cheap. A strong model sometimes finishes in 8 steps what a weak one does in 30.

:::bars
title: Cost of one solved task (an example)
unit: cents
caption: "Invented but typical. The model with the lowest price per token isn't the cheapest, once failed attempts and human repairs are counted."
items:
  - {label: "Small model", value: 41, note: "4 cents of tokens, 37 for repairs by people"}
  - {label: "Medium model", value: 16, note: "11 and 5"}
  - {label: "Large model", value: 27, note: "26 and 1"}
:::

## Three ways to mix

Some products really do need more than one. There are three patterns.

:::slides
title: Three ways to use two models
nodes:
  q: user 0,1.5 Message
  r: gateway 4,1.5 Decision
  s: llm 8.4,0 Small model
  l: llm 8.4,3 Large model
  c: guardrail 12.4,0 Good enough?
frames:
  - title: "1. Fixed: by feature"
    text: The button “track parcel” always goes to the small model, and the chat to the large one. No intelligence is needed, only configuration. Start here.
    links: ["q ~> s: track parcel", "q ~> l: chat"]
  - title: "2. Router: decide first"
    text: A quick step looks at the message and picks a model. It costs a few milliseconds. If it misjudges a message, a difficult case ends up with the small model.
    links: ["q ~> r: message", "r ~> s: easy", "r ~> l: hard"]
  - title: "3. Cascade: try the cheap one first"
    text: The small model answers, and a check decides whether that's enough. If not, the large one does it again.
    links: ["q ~> s: message", "s ~> c: answer"]
  - title: The weak point of a cascade
    text: The hard cases pay twice and wait twice. And it stands or falls with the check. If you can't tell a good answer from a bad one, you can't build a cascade.
    links: ["c ~> l: not good enough", "l ~> q: better answer"]
:::

A cascade is excellent where a check is **cheap and reliable**. Code either passes its tests or it doesn't. An invoice adds up or it doesn't. For "is this advice sensible?" there's no such check.

## Before you build one

A router sounds elegant, and engineers love building them. Ask three questions first.

**Would less effort do?** Many models have an effort setting. The same strong model at low effort often comes close to the price of a medium one, and you keep one prompt, one set of tests and one cache.

**What does it do to the cache?** Each model has its own. If a conversation moves from one model to the other, everything has to be read again at full price. So decide **once for each conversation** and not for each message.

**Who tests the router?** It makes mistakes too, and they're hard to see. An easy question that goes to the large model only costs money. A hard one that goes to the small model costs a customer.

:::quiz
questions:
  - q: "In which case does a cascade work best?"
    options: ["Writing poems", "Giving career advice", "Generating SQL that a test database can run and compare", "Summarising meetings"]
    answer: 3
    why: "There's a cheap and reliable check. The others need a judgement as difficult as the task itself."
  - q: "You route each *message* of a chat separately, to save money. Why might the bill go up?"
    options: ["Routers are expensive to buy", "Small models write longer answers", "It can't go up", "Every change of model loses the cache, and the entire history is read again at full price"]
    answer: 4
    why: "In a long conversation, the history is the main cost. Choose once and stay."
:::

:::sort
prompt: Which approach would you try first?
buckets: [Fixed rule, Less effort, Cascade]
items:
  - {text: "Nightly tagging of a million products", into: Fixed rule, why: "It's one known job. Test the small model on it and assign it."}
  - {text: "One chat with easy and hard questions mixed", into: Less effort, why: "One model that thinks more only when it needs to. No router to maintain."}
  - {text: "Repairing code until the tests pass", into: Cascade, why: "The tests say whether the cheap attempt was enough."}
:::

## Plan for change

You will change models. A better one appears every few months, prices fall, and old versions are switched off on a date that the provider sets. Three simple habits turn that from a crisis into a routine:

- **The model's name is in the configuration**, in one place.
- **Your tests run against any model.** Then the answer to "should we switch?" is an afternoon and not a debate.
- **You have a second provider** that you've tried. If the first is down, you send the traffic there. Expect different answers, though. A prompt tuned for one model behaves differently with another, so test this way *before* you need it.

:::video
youtube_id: QHBjufYK8TA
title: "The State of Model Routing"
channel: AI Engineer
minutes: 48
why: "Three teams that route at large scale. Listen for how much of the discussion is about evaluation and not about routing."
:::

:::note
kind: insight
title: Prices fall. Your logic stays.
text: "Before you spend a month on a clever router, look at how prices have developed over the last year. Often the cheap model of next spring is as good as the expensive one of today. A month spent on a good test set keeps its value."
:::

:::think
prompt: |
  The strong model costs Kite $9,000 a month. A router would send 60% of messages to a small model at a twentieth of the price. How much would that save, and what would you want to know before saying yes?
answer: |
  At first glance 60% of the cost, minus a twentieth, so about $5,100 a month. But are those 60% of messages also 60% of the *cost*? Parcel questions are short, and may cause only 20% of it. Then you'd save about $1,700. So measure the cost by kind of message first. Then ask how many hard messages the router would send the wrong way, and what an upset customer costs. And compare it with the simple alternatives: parcel questions could go to a fixed form with a lookup and need no large model at all, and caching may cut the rest in half. If a week of simple work gives you $5,000 and the router another $1,000, you have your answer.
:::
