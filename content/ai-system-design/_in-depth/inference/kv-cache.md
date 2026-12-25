## Why a cache

In a transformer, each token attends to all previous tokens using their **keys (K)** and **values (V)**, computed at every layer. During generation, the prefix doesn't change — so instead of recomputing K and V for every previous token at every step (quadratic work), we compute them **once** and keep them in GPU memory. Each decode step then computes K and V only for the newest token, appends them, and attends over the cached entries.

That turns generation from quadratic to linear work per token — but the cache itself is large, and **managing KV cache memory is the central problem of LLM serving**.

## How big is it?

Per token:

**KV bytes per token = 2 (K and V) × layers × KV heads × head dimension × bytes per value**

For a Llama-3-70B-style model: 80 layers, 8 KV heads (grouped-query attention), head dimension 128, 16-bit values:

2 × 80 × 8 × 128 × 2 bytes = **~320 KB per token**.

- One 8,000-token conversation: 8,000 × 320 KB ≈ **2.6 GB**.
- 64 such concurrent sequences: **~168 GB** — more than the model's own weights (~140 GB in 16-bit).

The model weights are fixed; the KV cache scales with **batch size × sequence length**. Whatever memory is left after the weights determines how many requests you can serve concurrently, and therefore throughput and cost.

## Shrinking it: architecture choices

- **Multi-query and grouped-query attention (MQA/GQA)**: many query heads share fewer K/V heads. With 64 query heads but 8 KV heads, the cache is **8× smaller** than full multi-head attention, with little quality loss. Most modern open models use GQA.
- **Multi-head latent attention (MLA)**, used by DeepSeek models, compresses K/V into a smaller latent vector per token, shrinking the cache further.
- **Sliding-window or local attention** in some layers keeps only the last W tokens for those layers.
- **KV cache quantisation**: store K/V in 8-bit (or lower) instead of 16-bit, halving memory with small quality impact if done carefully.

## Managing it: PagedAttention

Early serving systems reserved a contiguous block per request for the **maximum** possible length. Since most requests are much shorter, 60–80% of KV memory was wasted through over-reservation and fragmentation.

**PagedAttention** (introduced by vLLM) borrows the idea of virtual memory: the KV cache is split into fixed-size **blocks** (e.g. 16 tokens). Each sequence has a block table mapping logical positions to physical blocks allocated on demand. Waste drops to under one block per sequence, so many more sequences fit — the vLLM paper reported 2–4× higher throughput than prior systems. Blocks can also be **shared**, which enables the next technique.

## Prefix caching

Many requests start with the same tokens: a long system prompt, tool definitions, few-shot examples, a shared document, or the earlier turns of the same conversation. With **prefix (prompt) caching**, the KV blocks for a shared prefix are computed once and reused by later requests that start with the exact same tokens.

- TTFT drops, since that part of prefill is skipped.
- Cost drops: API providers charge cached input tokens at a large discount.
- Design implication: **put stable content first** (system prompt, tools, documents), variable content last (the user's latest message). Even a small change early in the prompt (a timestamp in the system prompt) breaks the cache for everything after it.
- Routing matters: send requests with the same prefix to the same replica (prefix-aware load balancing) so the cache is actually hit.

## When memory runs out

When the KV cache is full, the scheduler must **queue** new requests, or **preempt** running ones — swapping their blocks to CPU memory, or discarding and recomputing them later. Both raise latency. Admission control based on expected KV usage prevents thrashing.

## Worked example: how many users per GPU node?

- 8 × 80 GB GPUs (640 GB). 70B model in FP8 weights: ~70 GB, plus ~30 GB for activations and overhead, leaving **~540 GB** for KV cache.
- KV per token: 320 KB in 16-bit; quantise KV to 8-bit → **160 KB**.
- Average active context: 6,000 tokens → ~1 GB per sequence → **~540 concurrent sequences**.
- With full multi-head attention (8× larger KV) the same node would hold only ~65 sequences — the reason GQA matters so much for serving cost.
- A 2,000-token shared system prompt with prefix caching saves ~33% of each request's prefill.

## What interviewers probe

- **Senior:** what the KV cache stores and why; that it grows with context × batch; prefix caching and prompt ordering.
- **Staff:** compute KV size from model dimensions, its effect on concurrency and cost per token, GQA/MLA/quantisation trade-offs, PagedAttention, prefix-aware routing, and admission control under memory pressure.
