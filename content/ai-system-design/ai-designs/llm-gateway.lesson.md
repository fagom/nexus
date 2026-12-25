---
title: "Design: an LLM gateway"
level: staff
minutes: 14
summary: Twenty teams, five providers, one bill that nobody understands. The common entrance that brings order, and how to keep it from becoming the bottleneck.
outcomes:
  - Say which tasks belong in a gateway and which don't
  - Design limits, failover and cost allocation
  - Keep the gateway quick and reliable
key_points:
  - One entrance for all model calls, with access, limits, logs and failover.
  - Limits count tokens and money, because one request can cost a thousand times as much as another.
  - Failover between models needs tests. The replacement answers differently.
  - If the gateway fails, everything fails. Keep it simple and have a way around it.
references:
  - {kind: docs, title: LiteLLM proxy, url: "https://docs.litellm.ai/docs/simple_proxy", source: LiteLLM, minutes: 15, why: "The best-known open gateway. The table of contents is a good list of requirements."}
  - {kind: article, title: "Building a generative AI platform", url: "https://huyenchip.com/2024/07/25/genai-platform.html", source: Chip Huyen, minutes: 35, why: "Places the gateway in the overall picture."}
  - {kind: video, title: "Gateways are All You Need", url: "https://www.youtube.com/watch?v=CD6R4Wf3jnY", source: AI Engineer, minutes: 17, why: "Why the same idea is useful for tools as well as models."}
  - {kind: article, title: AI Gateway, url: "https://blog.cloudflare.com/ai-gateway-aug-2025-refresh/", source: Cloudflare, minutes: 8, why: "What a commercial gateway offers. Good for the question of building or buying."}
interview:
  - q: Design a gateway for LLM calls for a company with 20 teams.
    level: staff
    a: A thin, stateless service in several copies that speaks the usual API, so that teams only change the address. Each request carries the key of an application. The gateway checks access and budget, chooses a target by an alias, forwards the stream, and records tokens and cost afterwards in the background. Limits are counted in tokens for each application, in a fast shared store. On errors it tries again briefly, then the same model at a second provider, and only after that a different model that the team has approved. If the store for limits is down, it lets requests through. Prompts, retrieval and business logic stay with the teams.
  - q: What are the dangers of automatic failover to another model?
    level: staff
    a: The second model interprets the prompt differently, may not support the same tools or formats, has different limits, and starts with an empty cache, so it's slow and expensive just when things are going wrong anyway. If all traffic moves at once, it may also overload the replacement. So I'd first use the same model at a different provider, run the teams' tests against the replacement regularly, send a small share of traffic there all the time, and mark in the logs which model answered.
deeper: [ai-case-studies/llm-gateway]
---
At Kite it began with one assistant. A year later:

- Twenty teams use models, with **37 keys** in various files.
- The bill was \$84,000 last month. Who used it? Nobody knows.
- One provider was down for two hours. Four products stood still, and one worked, because someone had thought of a reserve.
- An intern's test script ran over the weekend and used up the shared limit for everybody.

Each team would have to solve all of this by itself. Or you build **one common entrance**.

## The idea

A **gateway** stands between all applications and all models. Teams send their requests there, in the format they already know. Only the address changes.

:::slides
title: The path of a request through the gateway
nodes:
  a: client 0,1.6 Application
  g: gateway 4.6,1.6 Gateway
  k: cache 4.6,4.4 Limits
  p: llm 9.8,0 Provider A
  q: llm 9.8,3.2 Provider B
  l: db 14,1.6 Log and cost
frames:
  - title: Who are you, and may you?
    text: "The application identifies itself with its own key. The gateway checks: may this team use this model, and is there any budget left?"
    links: ["a ~> g: model “chat-standard”", "g ~> k: budget left?"]
  - title: Choose a target
    text: “chat-standard” is an alias. Which model is behind it is decided centrally. The keys to the providers are only here.
    links: ["g ~> p: with the real key"]
  - title: Pass the stream through
    text: The answer flows directly to the application, token by token. The gateway doesn't collect it first.
    links: ["p ~> g: tokens", "g ~> a: tokens"]
  - title: If A fails
    text: A short second attempt, and then the same model at provider B. The application hardly notices anything.
    links: ["g ~> q: same model", "q ~> g: tokens", "g ~> a: tokens"]
  - title: Record it afterwards
    text: Tokens, cost, time, team. This runs in the background, so that nobody waits for it.
    links: ["g ~> l: Search team, 1.2 cents", "g ~> k: update budget"]
:::

The numbers: suppose 200 requests a second. That isn't much for a web service. But each connection stays open for 5 to 60 seconds, because the answer is streamed. So there are **several thousand open connections** at a time. The design has to be made for that, and not for computing power.

## What belongs in it, and what doesn't

Gateways suffer from a disease. Everyone has a wish, and after a year it's a monster in which every change is dangerous.

:::sort
prompt: Does this belong in the gateway?
buckets: [In the gateway, With the team]
items:
  - {text: "Keys to the providers", into: In the gateway, why: "One place, and never in 37 files again."}
  - {text: "The support assistant's prompt", into: With the team, why: "It changes daily and belongs with its tests."}
  - {text: "Cost for each team", into: In the gateway, why: "Only here does everything come past."}
  - {text: "Search in the product documents", into: With the team, why: "Business logic. The gateway should know nothing about bicycles."}
  - {text: "Repeating after a short failure", into: In the gateway, why: "The same for everyone. Do it well once."}
:::

A good test: would **all** teams need it, in the same way? Then in. Otherwise out.

## Limits that fit

Ordinary limits count requests: 100 a minute. For models that's nearly useless, since one request may have 50 tokens and the next one 500,000.

So count **tokens and money**, on several levels: for each application, each team and in total. There's one difficulty. You only know at the end how many tokens an answer had. So you reserve an estimate at the start and correct it afterwards.

:::compare
title: What happens at the limit?
tabs:
  - label: Warn
    text: "At 50% and 80% of the monthly budget the team gets a message. Most problems are solved here already."
  - label: Slow down
    text: "Night jobs have to wait, while requests from customers go through. For this, each request says how urgent it is."
  - label: Stop
    text: "For test keys, hard and early. For customer products it's better to raise an alarm than to switch off. A person decides there."
:::

That would have stopped the intern's script on Saturday at \$20.

:::quiz
questions:
  - q: "Why doesn't a limit of 100 requests a minute protect you?"
    options: ["100 is too low", "Requests can't be counted", "It does protect you", "One hundred requests with 500,000 tokens each are 50 million tokens"]
    answer: 4
    why: "The effort lies in the tokens. That's how the providers' own limits work too."
  - q: "The store for the limits is unreachable. What should the gateway do?"
    options: ["Let requests through, raise an alarm, and count later", "Reject everything until it's back", "Restart itself", "Switch to another model"]
    answer: 1
    why: "The limits are there to protect against cost, not to bring all products to a standstill. A few minutes without counting are bearable. For access rights it's the other way round: in doubt, no."
:::

## Failover

There are three kinds of replacement, and they're not equally good:

1. **Try again**, after a short pause that gets longer. It helps with small disturbances.
2. **The same model at another provider.** Many models are available through several clouds. The answers stay the same.
3. **A different model.** It works, but it behaves differently: the prompt has a different effect, tools are used differently, the cache is empty.

The third only makes sense if the team has **tested** it. So the team decides for each application which replacement is allowed, and its tests run against that regularly. A replacement that nobody has ever used doesn't work in an emergency. It's best to send 1 to 5% of traffic there all the time.

And be careful with repetitions. If a provider is struggling and all your applications try again five times, they're making it worse. After several failures in a row, the gateway stops for a while and goes directly to the replacement. This is called a **circuit breaker**.

:::bars
title: Last month's cost by team, once it became visible (an example)
unit: $
caption: "The largest item was a forgotten job that summarised the same 40,000 documents every night. Two days later it had been switched off."
items:
  - {label: "Forgotten night job", value: 31000}
  - {label: "Support assistant", value: 22000}
  - {label: "Search", value: 14000}
  - {label: "Coding assistants", value: 12000}
  - {label: "Other 16 teams", value: 5000}
:::

Making costs visible is often the feature that pays for the whole gateway, and in the first month.

## Quick and reliable

The gateway is now in the way of **everything**. If it goes down, all twenty products do.

- **Several copies without a state** of their own. If one fails, the others carry on.
- **Little additional time**, at most 10 to 20 milliseconds. Everything that can wait happens afterwards.
- **Changes in small steps.** First one copy, then all of them. An error in the settings affects everybody at once.
- **An emergency exit.** The most important applications can call the provider directly if necessary, with a sealed key.

:::order
prompt: How do you introduce the gateway?
items:
  - Only pass requests through and record them, without limits
  - Win over two teams who want to know their costs
  - Move the keys and block the old ones
  - Switch on limits, first only as warnings
  - Add failover, with tested replacements
why: "In the beginning it has to be useful and must not annoy anyone. If the first thing that people notice is a rejection, they'll look for ways around it."
:::

## Build or buy?

There are open and commercial gateways that do most of this. For almost every company it's right to **start with a ready one**, and only build your own if a special requirement demands it. In an interview, you design it anyway, because that shows whether you understand the reasons.

Look closely at one thing with ready ones too: **all** requests pass through, with everything that customers write. So where are the logs, who can read them, and are contents stored or only the figures? The sensible default is figures always, and contents only when a team switches it on knowingly.

## Weak points

- **The lowest common denominator.** If the gateway forces all models into one format, special features such as caching or thinking settings get lost. Pass unknown fields through and don't delete them.
- **New models.** Teams want to try them on the first day. If adding one takes three weeks, they'll go around the gateway.
- **The shared limit.** All teams share the quota at the provider. One can crowd out the others if there are no shares.

:::video
youtube_id: zrZ1amZBSPw
title: "Productionizing LLM Gateways"
channel: AI Engineer
minutes: 16
why: "Twilio's experience with a gateway in operation, including what they'd do differently."
:::

:::note
kind: insight
title: The end of the course
text: "Look back at the first lesson. There you had a box labelled “AI”. Now you know what's in it and, more importantly, what has to be around it: goals, evidence, limits, tests, people. The models will be different in a year. Most of this will stay."
:::

:::think
prompt: |
  A team wants a shared cache in the gateway: “If two users ask the same question, we give the stored answer.” It would save 15%. Do you build it in?
answer: |
  Be careful, because this is where convenience meets privacy. The same words don't mean the same question. “Where's my order?” has a different answer for each customer. If the gateway returns a stored one, you're showing someone else's data. The gateway sees only text and can't tell which answers are general. So at most as an offer: the *application* says for each request whether the answer may be shared, for how long and for whom, for example only within one customer. By default it's off. “Similar” questions are even riskier than identical ones: “Can I return it after 30 days?” and “Can I return it after 31 days?” are nearly the same and have opposite answers. And check the benefit first. The providers' prompt caching saves on long beginnings without any of these dangers. Perhaps most of the 15% can be had that way.
:::
