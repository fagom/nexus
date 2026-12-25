---
title: Separating prefill from decode
level: advanced
minutes: 12
summary: Reading and writing get in each other's way. Large operators put them on different machines. When that pays off, and when it's too much.
outcomes:
  - Explain how the two phases disturb each other
  - Work out what the transfer of the cache costs
  - Decide if separation suits your traffic
key_points:
  - On a shared GPU, each long prompt interrupts everybody's running text.
  - With separate machines, each phase gets the hardware and the settings that suit it.
  - The price is the transfer of the KV cache, often several gigabytes for each request.
  - It pays off with long prompts, high load and strict time targets. Otherwise simpler means are enough.
references:
  - {kind: article, title: "Taking vLLM apart: a practical guide to disaggregated serving", url: "https://vllm.ai/blog/2026-09-29-disaggregated-serving-guide", source: vLLM, minutes: 25, why: "From September 2026, with commands, measurements and honest limits. The main source of this lesson."}
  - {kind: paper, title: "DistServe", url: "https://arxiv.org/abs/2401.09670", source: Zhong and others, minutes: 35, why: "The paper that introduced goodput as the yardstick and made the idea known."}
  - {kind: paper, title: "Mooncake", url: "https://arxiv.org/abs/2407.00079", source: Moonshot AI, minutes: 35, why: "Describes the system behind the assistant Kimi, built entirely around the cache."}
interview:
  - q: What does disaggregated serving improve, and what doesn't it?
    level: advanced
    a: It improves how evenly the text runs and lets me tune the time to first token and the speed of writing separately. That raises goodput, meaning the number of requests that meet both targets. It doesn't automatically raise the maximum throughput. Without time targets, the same GPUs in one shared pool may produce just as many tokens. It adds a transfer for each request, a second pool to size, and more things that can fail.
  - q: Your prompts have 500 tokens on average and answers 1,000. Would you disaggregate?
    level: advanced
    a: Probably not. The prefills are short and hardly disturb anyone, and most of the work is decode. I'd use continuous batching with chunked prefill on shared machines. Separation is interesting when prompts are long compared with answers, for example with agents or documents, and when I have enough load to keep two pools busy.
deeper: [llm-platform/inference-platform]
---
A kitchen with one cook. They're plating twenty dishes, one after another, in a steady rhythm. Then someone calls: "Butcher a whole pig!" For half an hour nothing leaves the kitchen.

Large restaurants separate the two. There's a room for preparing and one for serving. The largest operators of language models do the same.

## Two jobs that get in each other's way

You know the two phases. **Prefill** reads the prompt: a lot of calculation at once. **Decode** writes: one small step after another, which should be as regular as possible.

If both share a GPU, a long prompt interrupts everyone who's in the middle of an answer. With chunked prefill, from the lesson on batching, the disturbance gets smaller, but it doesn't go away.

:::slides
title: From one pool to two
nodes:
  u: crowd 0,1.5 Requests
  g: gpu 5,1.5 Shared GPUs
  p: gpu 5,0 Prefill pool
  d: gpu 10,3 Decode pool
  a: doc 14.4,1.5 Answers
frames:
  - title: Shared
    text: A prompt with 8,000 tokens arrives. While it's being read, the text of all the others stands still. They see a hiccup.
    links: ["u ~> g: 8,000 tokens", "g ~> a: pause…"]
    hot: [g]
  - title: "Separate: step 1, read"
    text: The request goes to a machine that does nothing but read.
    links: ["u ~> p: 8,000 tokens"]
  - title: "Step 2: hand over the cache"
    text: The finished KV cache moves to the second pool over a very fast network. For 10,000 tokens of a 70B model that's about 3 gigabytes.
    links: ["p ~> d: 3 GB of cache"]
  - title: "Step 3: write"
    text: This machine only ever writes. No long prompt can bring it to a standstill, so the text runs evenly.
    links: ["d ~> a: steady text"]
:::

This is called **disaggregated serving**, or P/D separation for short.

## What it brings

The vLLM project measured it in September 2026 with a small model on two GPUs, with prompts of around 8,000 tokens. Under light load, the *typical* pause between two tokens was the same in both arrangements, 21 to 24 milliseconds. The difference is in the **worst** one percent:

:::bars
title: Longest pauses between two tokens (99th percentile, at 2 requests per second)
unit: ms
caption: "Measured by vLLM with Qwen2.5-7B on two L40S. The authors note that a better-tuned shared setup might do somewhat better."
items:
  - {label: "Shared", value: 263}
  - {label: "Separate", value: 52}
:::

There's a second advantage. You can **size and set up each pool by itself**. If the prompts get longer, you add machines for reading. For reading, you need computing power, and for writing, memory speed, so you can even buy different GPUs.

What it does *not* automatically bring is more tokens per second in total. The benefit shows in **goodput**: how many requests can you handle *that meet their time targets*? If you have no targets, for example for night work, there's little to gain.

:::quiz
questions:
  - q: "What's the main benefit of separation?"
    options: ["The model gives better answers", "More tokens per second in every case", "Steady text and separate tuning, so more requests stay within the time targets", "Less memory is needed"]
    answer: 3
    why: "It's about evenness and predictability. The total throughput can stay the same."
  - q: "The transfer of the cache takes 200 ms. Who notices it?"
    options: ["Every user, before the first word appears", "Nobody", "Only users with long answers", "Only the operator"]
    answer: 1
    why: "It adds to the time to first token. So a fast network between the pools isn't a luxury."
:::

## What it costs

The cache has to move. Do the sum: 10,000 tokens of a 70B model are around 3 gigabytes.

- Over a line with 400 gigabits a second: about **65 milliseconds**
- Over one with 25 gigabits: about **one second**

The first is hardly noticeable. The second eats up the entire advantage. So you need a special network between the GPUs, or both pools in the same machine.

And there's the additional effort: two pools that have to match each other. If you have too many readers, they wait for writers with free space. If you have too few, the prompts pile up. The right ratio depends on your traffic, and it changes during the day.

:::compare
title: Is it worth it for you?
tabs:
  - label: Probably yes
    text: |
      - Long prompts, short answers: agents, documents, code
      - High and steady load on many GPUs
      - Strict targets for evenness
      - A fast network is there
  - label: Probably not
    text: |
      - A few GPUs
      - Short prompts
      - Night work without time targets
      - Most prompts come from the cache anyway, so hardly any reading is left
  - label: First try this
    text: |
      - Continuous batching with chunked prefill
      - Reuse of common beginnings
      - Routing to the cache

      These are settings, and not a new architecture. Often they're enough.
:::

The last point under "probably not" is easily overlooked. If 90% of a prompt is already in the cache, there's little to read and therefore little that disturbs.

:::sort
prompt: Separate or shared?
buckets: [Consider separating, Stay shared]
items:
  - {text: "A coding assistant with 300 GPUs and prompts of 40,000 tokens", into: Consider separating, why: "Long prompts, large scale, impatient users."}
  - {text: "An internal chat on two GPUs", into: Stay shared, why: "With two there's nothing to divide sensibly."}
  - {text: "Summaries of a million files overnight", into: Stay shared, why: "Nobody sees a pause at night."}
  - {text: "A voice service in which any hiccup is audible", into: Consider separating, why: "Evenness is the product here. But check first whether the prompts are long at all."}
:::

## Where it's heading

The idea of taking a server apart continues. Preparing the text runs on ordinary machines without GPUs. Images are processed in a pool of their own. The caches move to a shared store that all can reach. What used to be a single program becomes a small distributed system, with everything you know about those: queues, failures, sizing.

:::order
prompt: You're considering separation. What's a sensible order?
items:
  - Measure the pauses between tokens under real load
  - Use the settings of the shared setup to the full
  - Work out how long the transfer of the cache would take
  - Test two pools with recorded traffic
  - Compare goodput for the same money
why: "The last comparison decides. If the same GPUs in a shared, well-tuned setup do equally well, take the simpler one."
:::

:::video
youtube_id: Y2qc0UhDSnc
title: "Hacking the Inference Pareto Frontier"
channel: AI Engineer
minutes: 20
why: "Kyle Kranen of NVIDIA shows how these methods shift the balance between speed, price and quality, and which one is suitable when."
:::

:::note
kind: insight
title: Good to know, rarely needed
text: "Most teams will never build this. They rent a model from someone who does. But in interviews at companies with their own GPUs it's a favourite topic, because it shows whether you've really understood the difference between reading and writing."
:::

:::think
prompt: |
  In your separated system, the decode pool is full at midday, while the prefill pool is idle. In the evening it's the other way round. How do you deal with that?
answer: |
  First understand why. At midday people probably chat, with short prompts and long answers. In the evening documents are processed. So the ratio of reading to writing changes in the course of the day. The simplest solution is to let machines change roles. Both pools run the same software and the same weights, so a machine can stop accepting prefills, finish its work, and help with decode. That takes seconds to minutes, so you control it by the queues and with some foresight, and not nervously with each fluctuation. A second way is a small shared pool that can do both and absorbs the peaks. If even that isn't enough, look at the total: perhaps the documents could simply wait until night.
:::
