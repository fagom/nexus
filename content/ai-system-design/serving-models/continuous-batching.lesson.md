---
title: Continuous batching
level: advanced
minutes: 12
summary: One GPU, a hundred users at once. How requests travel together without the quick ones waiting for the slow ones.
outcomes:
  - Explain why batching saves so much
  - Compare static with continuous batching
  - Choose between throughput and response time
key_points:
  - Fetching the weights costs the same for one user as for fifty. So let many ride along.
  - Fixed groups wait for the longest answer. Continuous batching fills each free place at once.
  - More requests at a time means more throughput, and somewhat slower text for each user.
  - A long prompt can hold everyone up. Cut it into pieces.
references:
  - {kind: article, title: Continuous batching from first principles, url: "https://huggingface.co/blog/continuous_batching", source: Hugging Face, minutes: 20, why: "Builds the idea up step by step, with many drawings."}
  - {kind: article, title: How continuous batching enables 23x throughput, url: "https://www.anyscale.com/blog/continuous-batching-llm-inference", source: Anyscale, minutes: 15, why: "The article that made the method widely known, with measurements."}
  - {kind: article, title: "Inside vLLM: anatomy of a high-throughput inference system", url: "https://vllm.ai/blog/2025-09-05-anatomy-of-vllm", source: vLLM, minutes: 40, why: "How the scheduler really decides who takes part in the next step. For the curious."}
interview:
  - q: What does a scheduler in an inference server do?
    level: advanced
    a: Before each step it decides which requests take part. It looks at who has finished and frees their memory. It checks whether there is room in the KV cache for a waiting request, and starts its prefill, often in pieces so that the running ones aren't held up. If memory runs out, it interrupts one, either by moving its cache out or by calculating it again later. The trade-off is always the same, between accepting more requests and keeping the running ones fast.
  - q: You double the maximum batch size. Throughput goes up by 40%, and users complain. Why?
    level: advanced
    a: Each step now takes longer, because more requests are processed in it, so every user's text runs more slowly. And more prefills disturb the running answers. Throughput for the whole system and speed for each user pull in opposite directions. I set a target for the user, for example 95% of tokens within 40 milliseconds, and take the largest batch that still meets it.
deeper: [inference/batching, llm-platform/request-scheduling]
---
A bus drives the same route whether one person is on board or fifty. The fuel is nearly the same. So a ride with fifty passengers costs each a fiftieth.

A GPU works the same way when it writes. For each token, the entire model has to be fetched from memory, 140 gigabytes for a large one. If only one user is on board, all that effort is for a single word. With fifty, it's **the same trip for fifty words**.

## Riding together

Processing several requests at the same time is called **batching**. It's the greatest saving there is in operating models. Without it, no provider could offer today's prices.

In the last lesson you saw that the GPU mostly waits for memory during decode. Batching fills exactly this waiting time with useful work.

So where's the problem? With the bus, everybody gets off at the terminus. With language models, **each passenger wants to go a different distance**. One answer has 12 tokens, another 900.

:::slides
title: Four seats, two methods
nodes:
  w: queue 0,1.5 Waiting
  g: gpu 5.4,1.5 GPU | 4 seats
  a: doc 10.6,0 Short answer
  b: doc 10.6,3 Long answer
frames:
  - title: "Fixed group: everyone gets on"
    text: Four requests start together. Three want short answers and one wants a long one.
    links: ["w ~> g: 4 requests"]
  - title: "Fixed group: three seats are empty"
    text: After 20 tokens, three are done. But the bus drives on until the long one is finished too, for another 800 rounds with three empty seats. Meanwhile others are waiting outside.
    links: ["g ~> a: done after 20", "g ~> b: still writing"]
  - title: "Continuous: get off when you're done"
    text: The composition is decided anew at each step. Whoever has finished leaves at once.
    links: ["g ~> a: done, gone"]
  - title: "Continuous: the seat is taken immediately"
    text: In the very next step, a waiting request takes the free place. The long one isn't affected at all.
    links: ["w ~> g: next one", "g ~> b: still writing"]
:::

The second method is called **continuous batching**. The group isn't formed once, but newly **for each token**. It sounds like a detail. In early measurements by Anyscale it brought, together with better use of memory, up to **23 times** the throughput of simple batching.

Today every serious piece of serving software does it: vLLM, SGLang, TensorRT-LLM and others. You don't have to build it. But you have to understand it in order to set it up well.

:::quiz
questions:
  - q: "Why does a fixed group waste so much with language models?"
    options: ["Because answers differ greatly in length, and all wait for the longest", "Because the GPU is too small", "Because the prompts differ", "Because of the network"]
    answer: 1
    why: "If all the answers had the same length, a fixed group would be fine. With tasks such as short classifications, the difference is small."
  - q: "What limits how many can ride along in practice?"
    options: ["The number of processors", "The licence of the model", "The memory for their KV caches, and the speed that each user still needs", "Nothing"]
    answer: 3
    why: "Each passenger brings luggage, namely their cache. When the boot is full, nobody else gets on, even if there are seats left."
:::

## The heavy passenger

There's one more problem. A new request brings a prompt of 30,000 tokens. That's prefill, a lot of calculation at once. While the GPU does it, **all the others stand still**. Fifty users see their text freeze for a second.

The remedy is called **chunked prefill**. The long prompt is cut into pieces of, say, 512 tokens. In each step the GPU processes one piece *and* writes a token for everybody else. The new user waits a little longer, and nobody else notices anything.

:::bars
title: Longest pause in the running text while a 30,000-token prompt arrives (an example)
unit: ms
caption: "An invented example of a typical size. The new request gets its first token somewhat later, in return."
items:
  - {label: "Prompt in one piece", value: 1200}
  - {label: "In small pieces", value: 45}
:::

## Full bus or fast bus?

You can't have both. The more ride along, the more each step has to do, and the slower the text runs for each one.

:::compare
title: Three settings for three products
tabs:
  - label: Chat
    text: |
      People are reading along. Text must arrive faster than they read, and the first word soon.

      **Medium-sized groups.** A few free places for peaks.
  - label: Night work
    text: |
      A million documents by the morning. Nobody's watching.

      **As full as possible.** Only the total counts. That's why providers offer such batch processing at half price.
  - label: Code completion
    text: |
      A suggestion has to be there within 200 milliseconds, or the person has already typed on.

      **Small groups**, and often a smaller model.
:::

The usual mistake is to look at throughput alone. A better measure is **goodput**: how many requests a second do you manage *that also meet their time targets*? 100 a second, 60 of them too slow, is a goodput of 40.

:::sort
prompt: What matters more here?
buckets: [Response time, Throughput]
items:
  - {text: "Voice assistant on the phone", into: Response time, why: "Every pause feels like a dropped line."}
  - {text: "Sort 5 million old emails", into: Throughput, why: "It should be finished tomorrow, and cheap."}
  - {text: "Chat on a website", into: Response time, why: "At least until the first word. After that, faster than reading is enough."}
  - {text: "Nightly quality check by a model as a judge", into: Throughput, why: "Nobody's waiting."}
:::

## Setting it up

Two numbers do most of the work in serving software: the **maximum number** of requests at a time, and the **tokens per step**. Don't look for good values in forums. They depend on your model, your GPU and your traffic.

:::order
prompt: How do you find good settings?
items:
  - Define targets, such as the first token within one second for 95%
  - Record real traffic, with its lengths of prompt and answer
  - Replay it with increasing load
  - Find the point at which the targets are no longer met
  - Plan for a little less than that
why: "Tests with prompts of equal length are popular and misleading. The mixture of short and long is precisely what makes it difficult."
:::

:::note
kind: warning
title: When memory runs out
text: "Answers grow, and nobody knows in advance by how much. If the cache fills up, the scheduler has to throw someone off and calculate them again later. You'll see this as sudden, rare, very slow answers. Watch the number of such interruptions. If they pile up, allow fewer requests at a time."
:::

:::think
prompt: |
  Your chat and your nightly document processing run on the same GPUs. During the day the chat becomes slow, whenever someone starts a large job. What are your options?
answer: |
  The two have opposite needs, so separate them. The simplest way is by time: jobs only run at night, when the chat is quiet. If that's too rigid, give priorities. Chat requests always go first, and jobs fill only the places that are free and are interrupted when the chat needs them. The common serving programs support that. If the jobs are large and constant, separate GPUs are worth it, with different settings: small groups for the chat, full ones for the jobs. And check whether the jobs have to run on your GPUs at all. For work that has time, many providers' batch prices are lower than what you could achieve yourself.
:::
