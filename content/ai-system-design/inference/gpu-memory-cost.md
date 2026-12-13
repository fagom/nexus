## Why this matters in interviews

AI system design questions at senior and staff level increasingly include "how many GPUs?" and "what does it cost per request?". You don't need exact numbers, but you need a method that gets within a factor of ~2 and shows you understand what drives cost.

## Step 1: does the model fit?

**Weights memory = parameters × bytes per parameter.**

| Model | BF16 (2 B) | FP8 (1 B) | INT4 (~0.55 B incl. scales) |
|---|---|---|---|
| 8B | 16 GB | 8 GB | ~4.5 GB |
| 70B | 140 GB | 70 GB | ~38 GB |
| 405B | 810 GB | 405 GB | ~220 GB |

Add ~10–20% for activations, CUDA graphs and framework overhead. Then the rest of GPU memory goes to the **KV cache** — which determines concurrency.

Common GPUs: 80 GB (A100/H100), 141 GB (H200), 192 GB (B200/MI300X class). A 70B model in BF16 needs at least two 80 GB GPUs (tensor parallelism); in FP8 it fits on one, but leaves limited room for KV cache — so production often still uses 2–8 GPUs per replica for concurrency and speed.

## Step 2: how many tokens per second per replica?

The quick bounds:

- **Decode at batch 1** ≈ memory bandwidth ÷ weight bytes. 70B in FP8 (70 GB) on 2 × H100 (2 × 3.35 TB/s) → ~6.7 TB/s ÷ 70 GB ≈ **~95 tokens/s per sequence** (real systems reach maybe 60–80% of this).
- **With batching**, total throughput rises nearly linearly until compute or KV memory limits it. In practice, **measure** with a benchmark at your prompt/output mix and SLO (see the batching lesson). Typical well-tuned numbers for a 70B-class model are in the range of a few thousand output tokens/s per 8-GPU node at interactive latencies.
- **Prefill** ≈ 2 × params FLOPs per input token ÷ (GPU FLOPS × utilisation). Input tokens are much cheaper per token than output tokens — often 5–20× — because they're processed in parallel.

## Step 3: size for the load

1. Estimate demand: requests/s at peak × output tokens per request = output tokens/s needed (and input tokens/s for prefill).
2. Divide by measured per-replica throughput at your latency SLO.
3. Add headroom: failures (N+1 or more), deploys, traffic spikes — often 30–50%.
4. Consider autoscaling limits: GPU replicas take minutes to start (model loading), and capacity may be hard to obtain on demand, so plan reserved baseline + burst.

## Step 4: cost per million tokens

**Cost per 1M output tokens = (GPU $/hour × GPUs) ÷ (output tokens/s × 3,600) × 10⁶**, at realistic utilisation.

Example: an 8 × H100 node at ~$2.50 per GPU-hour → $20/hour. Sustained 3,000 output tokens/s at the SLO = 10.8M tokens/hour → **~$1.85 per million output tokens** at 100% utilisation. With 50% average utilisation (diurnal traffic), **~$3.70**. Input tokens add a smaller amount.

Compare with API pricing for similar models; self-hosting wins only with high, steady utilisation, strong ops capability, or special requirements (data control, fine-tuned models, latency).

## Levers that change the cost

- **Smaller model** for the task (distillation, routing easy requests to small models) — often the largest lever, 5–20×.
- **Quantisation** (FP8/INT4) — fewer GPUs per replica, more KV room.
- **Batching and utilisation** — continuous batching; fill off-peak capacity with batch jobs.
- **Prompt length** — prefix caching, shorter system prompts, fewer retrieved chunks.
- **Output length** — concise answers, structured outputs, stop sequences.
- **Speculative decoding** — mainly latency, sometimes cost at low batch sizes.
- **Hardware choice** — newer GPUs cost more per hour but can be cheaper per token.

## Worked example: an internal assistant

- 20,000 employees, 15 requests per person per working day, peak 3× average over a 10-hour day.
- Requests: 300k/day → 8.3/s average in working hours → **25/s peak**.
- Tokens per request: 2,500 input (with RAG context), 350 output → peak **8,750 output tokens/s**, 62,500 input tokens/s.
- Model: 70B FP8, measured 3,000 output tokens/s per 8 × H100 node at ITL ≤ 40 ms → 3 nodes for peak, **4 with headroom** (32 GPUs).
- Cost: 32 GPUs × $2.50 × 24 h × 30 ≈ **$58k/month** if reserved around the clock; ~300k × 22 days ≈ 6.6M requests/month → ~**$0.009 per request**.
- Alternative: route 70% of simple requests to an 8B model on 1 node → total ~2 nodes for the 70B + 1 small node, roughly **halving cost**. Or use an API with prompt caching — compare at your volume.

## What interviewers probe

- **Senior:** weights memory by precision, KV cache as the concurrency limit, and rough GPU counts from tokens/s.
- **Staff:** a complete chain from demand to GPUs to $/1M tokens, utilisation and headroom assumptions, build-vs-buy against API prices, and the levers (routing, quantisation, caching, output length) ranked by impact.
