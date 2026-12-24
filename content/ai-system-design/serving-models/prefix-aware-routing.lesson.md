---
title: Prefix-aware routing
level: advanced
minutes: 12
summary: With ten servers, the cache is on one of them. Sending each request to the right one can matter more than buying the eleventh.
outcomes:
  - Explain why ordinary load balancing destroys the cache
  - Weigh up cache hits against an even load
  - Describe what a router needs to know
key_points:
  - The KV cache lives on one server. Another one has to start from scratch.
  - Round robin spreads conversations out, so that nobody finds their cache again.
  - Send requests to where their beginning is, unless that server is overloaded.
  - A shared cache behind all servers relaxes the problem, and costs transfer time.
references:
  - {kind: article, title: KV-cache wins you can see, url: "https://llm-d.ai/blog/kvcache-wins-you-can-see", source: llm-d, minutes: 18, why: "Clear explanation with measurements. The numbers in this lesson come from there."}
  - {kind: article, title: "Fast and expressive LLM inference with RadixAttention and SGLang", url: "https://www.lmsys.org/blog/2024-01-17-sglang/", source: LMSYS, minutes: 12, why: "How a server finds common beginnings at all, with a tree."}
  - {kind: video, title: "KV Cache-Aware Routing and P/D Disaggregation on Kubernetes", url: "https://www.youtube.com/watch?v=YXowceUKYJI", source: AI Engineer, minutes: 21, why: "Two engineers from Red Hat show the technology in operation. August 2026."}
interview:
  - q: How would you route LLM requests across 20 replicas?
    level: advanced
    a: With a score for each replica that combines two things. How much of this prompt is already in its cache, and how busy is it, measured by the queue and the free cache memory. The cache counts for a lot, since a hit saves most of the prefill, but a full server loses its advantage. If I can't get the exact contents of the caches, I start with hashing on the conversation or the system prompt, with a limit on the load of each replica. Then I watch the hit rate and the 95th percentile of time to first token.
  - q: What goes wrong with pure session affinity?
    level: advanced
    a: Hot spots. A few very active customers land on the same server, which gets slow while others are idle. When a server goes down, all its sessions start again without a cache. And it misses what different sessions share, such as the same long system prompt. So I treat affinity as a preference with an upper limit on the load, and not as a rule.
---
You have a regular hairdresser. They know how you like your hair, and you don't have to explain anything. One day you're sent to a different one, because "all chairs are equal". You start from the beginning.

That's exactly what an ordinary load balancer does to a language model.

## All servers are equal, aren't they?

For ordinary web servers, that's the case. They keep no state. Whoever is free gets the next request. This is called *round robin*, and it's been the standard for decades.

A server for language models **does have a state**: the KV cache with everything it has read recently. If the next message of a conversation lands on the same server, only the new part has to be processed. If it lands somewhere else, everything has to be read again.

:::slides
title: The third message of a conversation
nodes:
  u: user 0,1.5 Ana
  r: gateway 4.4,1.5 Router
  a: gpu 9,0 Server A | knows Ana's conversation
  b: gpu 9,3 Server B | knows nothing
frames:
  - title: In turn
    text: It's B's turn. B has never seen this conversation and processes all 10,000 tokens. Ana waits over four seconds for the first word.
    links: ["u ~> r: message 3", "r ~> b: 10,000 tokens, all new"]
  - title: To where the cache is
    text: The router knows that A has the beginning. A reads only the 80 new tokens and answers within less than a second.
    links: ["u ~> r: message 3", "r ~> a: 80 new"]
  - title: But A is overloaded
    text: Twenty others are waiting at A. Now it would be quicker at B, in spite of the additional work. A good router can tell.
    links: ["r ~> b: B is faster today"]
:::

The project llm-d measured this with a 32B model. For a prompt of about 10,000 tokens, the time to the first token fell from **4.3 seconds to 0.6** when the beginning was already in the cache.

:::bars
title: Time to first token for a 10,000-token prompt
unit: s
caption: "Measured by llm-d with Qwen3-32B on vLLM. The hardware is the same, and the only difference is whether the beginning is already there."
items:
  - {label: "Without a cache", value: 4.3}
  - {label: "With a cache", value: 0.6}
:::

And there's a second effect. A GPU that doesn't read has time to write. So the hit rate improves not only the waiting time but also **the number of users** you can serve with the same machines.

## Who has the same beginning?

It's not only the same conversation that shares a beginning:

- **Everybody** using your assistant has the same instructions at the front.
- All users of **one customer** share its rules and documents.
- All the steps of **one agent** share the entire history so far.

For agents, the effect is greatest. They call the model dozens of times, each time with nearly the same text. Without good routing, you pay for the entire history with every step.

:::quiz
questions:
  - q: "You add servers 11 to 20 and distribute requests in turn. Why might the time to the first token get *worse*?"
    options: ["Each conversation now has a chance of only one in twenty to find its cache", "More servers need more electricity", "The router gets slower", "The model has to be loaded twenty times"]
    answer: 1
    why: "With ten, it was one in ten. More machines and less luck. With routing by cache this effect disappears."
  - q: "Which kind of request benefits least?"
    options: ["Steps of a coding agent", "A long chat", "Questions about the same long document", "Single, short questions without shared instructions"]
    answer: 4
    why: "Where nothing is repeated, there's nothing to reuse. Ordinary load balancing is fine here."
:::

## How does the router know?

:::compare
title: Three levels of precision
tabs:
  - label: By name
    text: |
      The same conversation always goes to the same server, by its ID or by a hash of the beginning.

      **Pro:** done in an hour with an ordinary load balancer. **Con:** some servers get too much, and nobody notices if the cache has long been deleted.
  - label: By memory
    text: |
      The router remembers what it has sent where, and guesses what is probably still there.

      **Pro:** good hits without help from the servers. **Con:** it's sometimes wrong.
  - label: By report
    text: |
      The servers report what they store and delete. The router really knows.

      **Pro:** the best results under high load. **Con:** more moving parts.
:::

In every case, the load has to be taken into account. A typical decision looks like this:

> **points = share of the prompt that's already there − how busy the server is**

The server with the most points gets the request. How much each side counts depends on your traffic, so try it out.

:::sort
prompt: Where should this request go?
buckets: [To the cache, To the free server]
items:
  - {text: "Step 31 of an agent with 60,000 tokens of history, and its server is moderately busy", into: To the cache, why: "60,000 tokens would have to be read again. It's worth waiting briefly."}
  - {text: "A new question with 200 tokens, and the servers are unevenly busy", into: To the free server, why: "There's nothing to save."}
  - {text: "A conversation with 1,500 tokens, whose server has a queue of 40", into: To the free server, why: "Reading 1,500 tokens takes less time than the queue."}
  - {text: "Ten questions in a row about the same 200-page document", into: To the cache, why: "Read it once, use it ten times."}
:::

## A shared cache

There's another way: bring the cache to the server and not the request to the cache. The processed beginnings are stored in ordinary memory or on fast disks that **all servers can reach**. If a server needs one, it fetches it.

Fetching takes time, since the amounts are large. From the lesson on the KV cache you know that 10,000 tokens of a 70B model are over 3 gigabytes. Over a fast network that's still much quicker than calculating again. Over a slow one it isn't.

In practice you combine them. The router prefers the server that already has it, and the shared store catches the rest, for example when a server fails or a user comes back after an hour.

:::order
prompt: You run eight servers and the time to first token is too high. What do you try, in order?
items:
  - Check whether prompts begin in the same way at all, and reorder them
  - Switch on the cache in the serving software and measure the hit rate
  - Send the same conversation to the same server, with a limit on load
  - Use a router that knows the caches
  - Add a shared cache store
why: "The first step costs nothing. If a timestamp stands at the top of the prompt, the best router won't help you."
:::

:::note
kind: insight
title: Hidden from you, but noticeable
text: "If you use a provider, they do all this for you. But it explains what you see: why the cache is sometimes missed although nothing changed, why some providers let you send a key for the conversation, and why it's worth keeping the beginning of your prompts stable."
:::

:::video
youtube_id: sOB3HSiG8vo
title: "Routing LLM Inference in Production: From Engine Signals to Policy"
channel: AI Engineer
minutes: 18
why: "Two engineers from OpenAI on which signals a router really uses. September 2026."
:::

:::think
prompt: |
  You use session affinity. One large customer runs 500 agents at the same time, all with the same 20,000 tokens of instructions. One server is glowing, and the other nine are bored. What do you change?
answer: |
  The affinity uses the wrong key. It probably hashes the beginning of the prompt, and that's the same for all 500, so they all land in the same place. The common beginning should exist on **several** servers, for example on four of ten. It takes up memory four times, but only 20,000 tokens each, and then the load can spread. Add a hard limit: if a server has more than a certain number in its queue, the next request goes elsewhere, and the beginning is processed there too. From then on, there are two places. After that, use the ID of the individual agent as a second key, so that each finds its own long history again. And consider whether a single customer may occupy the whole system at all. A limit for each customer protects the others.
:::
