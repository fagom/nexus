## What happens when you call an LLM

An LLM generates text **one token at a time**. Each new token depends on all the previous ones, so generation is inherently sequential. A request goes through two very different phases:

**1. Prefill.** The model processes the whole prompt — system prompt, conversation history, retrieved documents — in **one parallel forward pass**. For every prompt token it computes the attention keys and values at every layer (stored in the KV cache), and produces the distribution for the first output token.

**2. Decode.** The model then generates output tokens one at a time. Each step runs a forward pass for **just one new token per sequence**, attending to all previous tokens through the KV cache, samples the next token, appends it, and repeats until a stop token or length limit.

These phases have opposite performance characteristics, and nearly every LLM serving technique exists to manage that difference.

## The user-facing metrics

- **TTFT (time to first token)**: queueing + prefill. Grows with prompt length. Dominates perceived responsiveness in chat.
- **TPOT / ITL (time per output token, inter-token latency)**: the decode step time. Determines streaming speed; 20–50 ms per token (20–50 tokens/s) reads comfortably faster than people read.
- **End-to-end latency** ≈ TTFT + output_tokens × TPOT. A 500-token answer at 30 ms/token takes 15 s after the first token — **output length usually dominates total latency**.
- **Throughput**: total tokens per second per GPU across all requests — what determines cost.

## Prefill is compute-bound

A forward pass costs roughly **2 × parameters FLOPs per token**. For a 70B-parameter model that's ~140 GFLOPs per token. Prefill processes all prompt tokens together as large matrix multiplications, which keeps the GPU's arithmetic units busy.

Example: a 2,000-token prompt on a 70B model ≈ 2,000 × 140 GFLOPs = **280 TFLOPs**. An H100 offers ~1,000 dense BF16 TFLOPS peak; at a realistic ~40–50% utilisation that's ~0.6 s on one GPU, ~0.15 s across 4 GPUs with tensor parallelism. Longer prompts mean proportionally longer prefill (plus attention's quadratic term at long context).

## Decode is memory-bandwidth-bound

At each decode step, the GPU must **read every weight from memory** to produce one token per sequence. With 70B parameters in 16-bit precision, that's 140 GB read per step. An H100 has ~3.35 TB/s of HBM bandwidth:

140 GB ÷ 3.35 TB/s ≈ **42 ms per step** on one GPU (if it fit), regardless of how little arithmetic is needed.

The arithmetic per byte read is tiny for a single sequence, so the compute units mostly sit idle waiting on memory. This leads to the key insight: **batching many sequences into the same decode step is nearly free** — the weights are read once and used for all of them. With 64 sequences in the batch, the step takes only somewhat longer than with 1, but produces 64 tokens. That's why serving systems batch aggressively (see the batching lesson), and why techniques that reduce bytes read — quantisation, smaller models, speculative decoding — speed up decode.

## The KV cache

Without caching, each decode step would recompute keys and values for the entire prefix. Instead, they're stored per layer per token in the **KV cache** and reused. That cache grows with sequence length and batch size and often becomes the limit on how many requests fit on a GPU (next lesson).

## What this means for system design

- **Long prompts** cost prefill compute and TTFT; **long outputs** cost decode time and are usually the bigger latency and cost driver. Ask for concise outputs, cap `max_tokens`, use structured formats.
- **Prompt caching / prefix caching**: if many requests share a long prefix (system prompt, tool definitions, a document), its KV cache can be reused, cutting TTFT and cost. API providers discount cached input tokens heavily.
- **Pricing reflects the asymmetry**: API output tokens typically cost 3–5× input tokens.
- **Streaming** hides decode time; users see progress after TTFT.
- **Disaggregated serving**: some large deployments run prefill and decode on separate GPU pools, since they want different hardware trade-offs and interfere with each other's latency when mixed.

## Worked example: latency budget for a support bot

- Prompt: 3,000 tokens (system prompt 1,200 cached + history + retrieved docs). Output: ~250 tokens.
- TTFT: queue 50 ms + prefill of 1,800 uncached tokens ≈ 200 ms → **~250 ms**.
- Decode: 250 tokens × 25 ms ≈ **6.3 s** to finish, streaming from 250 ms.
- Halving output length (tighter instructions) saves ~3 s; caching the system prompt saved ~100 ms of TTFT and ~40% of input cost.

## What interviewers probe

- **Senior:** prefill vs decode, TTFT vs TPOT, why output length dominates, streaming and prompt caching.
- **Staff:** memory-bound decode arithmetic, why batching is the main throughput lever, the latency–throughput trade-off, disaggregated prefill/decode, and translating these into GPU counts and cost per request.
