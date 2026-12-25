---
title: Prefill, decode and the KV cache
level: advanced
minutes: 13
summary: The two phases of every request, and the memory that connects them. Understand this and the rest of the module follows.
outcomes:
  - Explain the two phases and what limits each
  - Work out the size of a KV cache
  - Connect a slow answer with the phase that causes it
key_points:
  - Prefill reads the prompt in one go and is limited by computing power.
  - Decode writes one token at a time and is limited by memory speed.
  - The KV cache saves the work on earlier tokens, and it takes up a lot of memory.
  - Often it's this memory, and not the computing power, that limits how many users fit on a GPU.
references:
  - {kind: article, title: Understanding and coding the KV cache from scratch, url: "https://magazine.sebastianraschka.com/p/coding-the-kv-cache-in-llms", source: Sebastian Raschka, minutes: 25, why: "Pictures and a few lines of code. Best read right after this lesson."}
  - {kind: article, title: "Mastering LLM techniques: inference optimization", url: "https://developer.nvidia.com/blog/mastering-llm-techniques-inference-optimization/", source: NVIDIA, minutes: 25, why: "An overview of everything in this module, with the formulas for memory."}
  - {kind: video, title: "The KV Cache: Memory Usage in Transformers", url: "https://www.youtube.com/watch?v=80bIUggRJf4", source: Efficient NLP, minutes: 8, why: "Eight clear minutes with a worked example."}
interview:
  - q: Why is the first token slow and the following ones quick?
    level: intermediate
    a: For the first one the model has to process the entire prompt, which is a lot of calculation at once. That's prefill, and it grows with the length of the prompt. After that, the intermediate results are in the KV cache, and for each further token only one new position has to be calculated. So a long prompt affects the time to first token, and a long answer affects the total time.
  - q: How much memory does the KV cache of a request need?
    level: advanced
    a: For each token and each layer it stores a key and a value for each KV head. So two times layers times KV heads times head size times bytes per number. For a 70B model of the Llama 3 kind, that's 2 × 80 × 8 × 128 × 2 bytes, about 320 kilobytes per token. A context of 10,000 tokens needs over 3 gigabytes. With 100 such users it's more than the weights themselves, so memory for the cache decides how many requests fit.
deeper: [inference/inference-basics, inference/kv-cache]
---
Up to now, the model was an address on the internet for us. Now we go to the other side. You run a model **yourself**, on your own graphics processors, and suddenly the bill for the GPUs is yours.

The good news: almost everything in this area follows from a single observation. **Reading and writing are two completely different kinds of work.**

## Reading and writing

Remember how a model writes an answer: it reads everything so far, and produces *one* token. Then again. And again.

**Phase 1: prefill.** The prompt is processed. All its tokens are known, so they can be calculated *at the same time*. The GPU is busy with thousands of calculations in parallel, just what it's built for. The result is the first token.

**Phase 2: decode.** Now comes one token after another. Each depends on the one before, so nothing can be done in parallel. For each token the entire model has to be fetched from memory once, for very little calculation.

:::slides
title: One request, two phases
nodes:
  p: doc 0,1.5 Prompt | 4,000 tokens
  g: gpu 5,1.5 GPU
  k: cache 5,4.4 KV cache
  a: doc 10,1.5 Answer
frames:
  - title: "Prefill: everything at once"
    text: The GPU calculates all 4,000 tokens in one step. It's working at full power, and computing speed sets the limit.
    links: ["p ~> g: 4,000 tokens"]
  - title: The intermediate results are kept
    text: For each token the model has calculated a key and a value (you know them from the lesson on attention). They're stored, because each later token will need them again.
    links: ["g ~> k: 4,000 entries"]
  - title: The first token
    text: Until here, the user has been looking at an empty screen. This time is called TTFT, time to first token.
    links: ["g ~> a: “The”"]
  - title: "Decode: one after another"
    text: For the next token, only one new position is calculated. Everything earlier comes from the cache. The GPU spends most of its time waiting for memory.
    links: ["k ~> g: everything earlier", "g ~> a: “helmet”"]
  - title: And so on
    text: Each new token adds an entry to the cache. The time between two tokens is called ITL, inter-token latency.
    links: ["g ~> k: +1", "g ~> a: “is”"]
:::

:::compare
title: Two phases, two bottlenecks
tabs:
  - label: Prefill
    text: |
      **Limited by:** computing power.

      **Grows with:** the length of the prompt.

      **The user notices:** the time to the first word.

      **What helps:** a shorter prompt, or a beginning that's already in the cache.
  - label: Decode
    text: |
      **Limited by:** the speed of the memory.

      **Grows with:** the length of the answer.

      **The user notices:** the speed at which the text runs.

      **What helps:** smaller weights, serving many users at once, or guessing several tokens (all in this module).
:::

## Why the cache is needed

Without it, the model would have to process everything from the beginning again for each new token. For the 500th token of an answer that would be 4,500 tokens, and for the next 4,501. An answer would take minutes.

The **KV cache** trades calculation for memory. Everything that has been calculated is kept. That's why writing is quick at all. And that's why the memory is full so soon.

## How big does it get?

You can work it out:

> **2 × layers × KV heads × head size × bytes per number**

(The 2 stands for key and value.) For a model such as Llama 3.1 with 70 billion parameters: 2 × 80 × 8 × 128 × 2 bytes = **320 kilobytes for each token**.

That sounds small. But a conversation with 10,000 tokens needs over 3 gigabytes. For *one* user.

:::bars
title: Memory for the KV cache of a 70B model
unit: GB
caption: "At 320 KB for each token. For comparison, the model's weights take up about 140 GB at 16 bits."
items:
  - {label: "1 user, 2,000 tokens", value: 0.7}
  - {label: "1 user, 10,000 tokens", value: 3.3}
  - {label: "50 users, 10,000 tokens", value: 164}
:::

Here's the most important consequence. In operation, it's often **not the computing power** that runs out first, but the space for the caches. The GPU could serve more users, but there's no room for their conversations.

:::quiz
questions:
  - q: "Users complain that the text appears fast, but only after four seconds. Which phase is it?"
    options: ["Decode", "Prefill", "Both equally", "The network"]
    answer: 2
    why: "Until the first token, the prompt is processed. Look for long prompts, for waiting time in the queue, or for a beginning that could be cached."
  - q: "You double the length of the context for all users. What happens to the number of users who fit on a GPU?"
    options: ["It stays the same", "It doubles", "It falls, to about half if memory is the limit", "It falls to a quarter"]
    answer: 3
    why: "The cache grows with the number of tokens. That's why long contexts are expensive to serve, even if nobody uses them fully."
:::

## Making room

Because this memory is so valuable, a lot of work goes into saving it:

- **Store it in small blocks.** Early systems reserved the maximum length for each request, and most of it stayed empty. The technique *PagedAttention* divides the memory into small pages, like an operating system. Hardly anything is wasted. That made the software vLLM famous.
- **Share heads.** Modern models use fewer keys and values for several questions (*grouped-query attention*). That's the 8 in the formula above. With older designs it would be 64, and the cache eight times as large.
- **Move it out.** What isn't needed right now goes to ordinary memory or a disk, and comes back when the user writes again.
- **Reuse it.** If many requests start the same way, the beginning is stored only once. You've met this as prompt caching. This is its technical basis.

:::sort
prompt: Which phase does it help above all?
buckets: [Prefill, Decode]
items:
  - {text: "Reuse the processed beginning of a prompt", into: Prefill, why: "What's already been read doesn't have to be read again."}
  - {text: "Memory with a higher speed", into: Decode, why: "For each token all the weights have to be fetched."}
  - {text: "Shorten the instructions", into: Prefill, why: "There's less to read."}
  - {text: "Ask for shorter answers", into: Decode, why: "Fewer rounds."}
:::

:::note
kind: insight
title: The key to everything else
text: "The coming lessons are all answers to these two bottlenecks. Batching makes better use of the waiting time in decode. Quantization makes the weights and the cache smaller. Speculation gets several tokens from one round. And disaggregation gives each phase its own hardware."
:::

:::video
youtube_id: 80bIUggRJf4
title: "The KV Cache: Memory Usage in Transformers"
channel: Efficient NLP
minutes: 8
why: "Shows with a small example what's stored and why it grows with each token."
:::

:::think
prompt: |
  You run a 70B model on GPUs with 192 GB of memory in total. The weights take up 140 GB, and 12 GB are reserved. How many users with 8,000 tokens each fit at the same time? And what would you do if there had to be 40?
answer: |
  40 GB remain for caches. One user needs 8,000 × 320 KB = 2.6 GB. So about 15. For 40 users you'd need 105 GB. There are several ways, and you can combine them. Store the weights with 8 bits rather than 16, and they need only 70 GB, so 110 GB are free: that's enough already. If the first 3,000 tokens are the same for everyone, they need to be stored only once. Not all 40 are writing at the same moment either. The caches of those who are just reading can be moved out. And the simplest question comes first: do you really need 8,000 tokens for each user, or is that the length of a history that nobody has shortened?
:::
