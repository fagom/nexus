## Requirements

"Design an inference platform that serves many models to many teams." The most common AI infrastructure question, and it rewards anyone who can turn latency targets into hardware.

**Functional:** deploy a model version; call it with streaming; route between versions; quotas per team; fine-tuned variants; batch jobs.

**Non-functional:** interactive p95 time to first token (TTFT) under 500 ms and steady time per token; high GPU utilisation; isolation between tenants; survive node loss; control cost.

## Numbers

Work in tokens, not requests. Suppose 500 requests/s, 2,000 input and 400 output tokens: 1M input and 200k output tokens a second. If one replica of the model sustains 4k output tokens/s while meeting latency (measure this; never guess), you need 50 replicas, plus headroom for failures and peaks, say 65. A replica needing 4 GPUs makes that 260 GPUs, which at a few dollars per GPU-hour is millions per year. **A 20% efficiency gain is worth a team.**

## API and data model

```
POST /v1/chat {model, messages, max_tokens, stream, priority, metadata}
POST /v1/batches {input_file, completion_window}
model(name) → versions[{weights_uri, engine, gpu_type, replicas, traffic_weight}]
quota(tenant, tokens_per_min, concurrency, priority_class)
usage(tenant, model, input_tokens, output_tokens, cached_tokens)
```

Expose **logical model names** so weights and hardware can change behind them.

## Architecture

- **Gateway:** auth, quota, metering, logical-to-version routing.
- **Router:** picks a replica using load and cache information.
- **Replicas:** an inference engine with continuous batching on one or more GPUs.
- **Controller:** deploys, scales and replaces replicas.
- **Model store:** weights in object storage with a node-local cache.
- **Batch queue:** fills idle capacity.

## Deep dive 1: the engine

Two ideas explain most of the efficiency.

**Continuous batching.** The Orca paper schedules at the level of one model iteration: finished sequences leave and new ones join between steps, instead of waiting for the whole batch. It reports very large throughput gains at equal latency.

**Paged KV cache.** The attention cache grows unpredictably per request. vLLM manages it in blocks, like virtual memory, which nearly removes fragmentation and lets identical prefixes share blocks, fitting more concurrent requests.

## Deep dive 2: routing

Round-robin wastes both the cache and the batch. Route on: queue depth in tokens rather than requests, free KV memory, and **prefix affinity** so requests sharing a system prompt or conversation land where that prefix is cached. Balance affinity against load: stickiness without a ceiling creates hot replicas.

## Deep dive 3: scaling and cold starts

Loading tens or hundreds of gigabytes of weights takes minutes, so reactive autoscaling is too slow for spikes. Keep warm spare replicas, scale on **queued tokens and KV usage** rather than CPU, predict daily cycles, cache weights on local NVMe, and stream weights into GPU memory. Scale-to-zero suits rarely used models if the first request can wait.

## Deep dive 4: isolation and overload

One tenant's 100k-token prompts must not ruin another's latency. Use per-tenant token budgets and concurrency limits, priority classes, and separate pools for latency-sensitive and batch traffic. Admit by estimated cost (input plus maximum output). Under overload: reject early with `429`, shorten maximum output, route to a smaller model, pause batch.

Adapters let many fine-tuned variants share one base model in a replica, which is far cheaper than a deployment each.

## A request, end to end

1. Gateway authenticates, checks the token budget, resolves the model version.
2. Router chooses a replica with the best mix of prefix hit and load.
3. The engine admits the request when KV blocks are available, runs prefill, then decodes inside the running batch.
4. Tokens stream back; a client disconnect cancels generation and frees memory.
5. Usage is recorded, including cached tokens.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| GPU or node error | in-flight requests lost | health checks, retry before first token |
| Out of KV memory | requests preempted | admission control, recompute or swap |
| Bad model version | quality or crash | canary with evals, instant weight rollback |
| Hot replica | tail latency | load ceiling on affinity |
| Capacity exhausted | queueing | shed by priority, fallback model |

A retry after tokens were already sent gives the user a different continuation; decide what the client does.

## Rollout, cost and measurement

Ship a new model or engine as a shadow, then a small traffic share, comparing latency percentiles, output quality on an eval set and error rate. Watch TTFT, time per output token, goodput (requests meeting their target), GPU memory and utilisation, and **cost per million tokens per tenant**.

Cost levers in order of typical effect: smaller or distilled model where it passes evals, quantisation, prefix caching, batching tuned to the latency target, speculative decoding, filling troughs with batch work.

## Interview pacing

Turn the targets into token throughput first, then draw gateway, router and replicas, then go deep on batching and memory. Interviewers push on cold start, noisy neighbours and what happens when demand doubles in a minute.

## Going deeper: capacity planning worked through

Start from a measured curve, not a spec sheet: for one replica, plot time per output token and time to first token against request rate, using your real distribution of prompt and output lengths. The point where the p95 target breaks is that replica's **goodput**. Divide peak demand by it, then add headroom for one node failure per pool, deployment surge (old and new versions coexist) and forecast error.

Re-measure when anything changes: a new model, engine version, context length or GPU type can move goodput by large factors. Prompt growth is the usual silent capacity leak: a team adds 3,000 tokens to a system prompt and the fleet is suddenly short.

## Multi-model sharing

Large popular models get dedicated replicas. The long tail can share: several small models on one GPU, adapters on a shared base, or load-on-demand with eviction of the least recently used, accepting a slow first request. Publish which tier a model is in, with its latency promise, so teams do not discover cold starts in production.

## Reliability across regions

GPU capacity is scarce, so failover to another region only works if capacity is reserved there. Decide in advance which workloads move, which degrade and which stop.

## Debugging high latency

Split the latency before guessing. Queueing time, time to first token and time per output token point to different causes. Long queueing means too little capacity or a batch limit set too low. Slow first token means long prompts, a prefix cache miss, or prefill competing with decoding. Slow tokens mean batches that are too large for the latency target, memory pressure causing preemption, or a hardware or thermal problem on particular hosts. Compare the slow replicas with the fast ones first, since a single bad node is common.

## Safe model rollouts

A new model version is a risky deployment even when the code is unchanged: different quality, different output length (which changes capacity), different tokenizer behaviour and memory needs. Load it alongside the old one, run the evaluation suite against the deployed artefact rather than the research checkpoint, then shift a small share of traffic while watching latency, error rate, refusal rate and output length. Keep the old version loaded until the new one has seen a full daily cycle. Pin versions for customers who need reproducibility, and announce retirement well ahead.

## Protecting shared capacity

One customer sending very long prompts or asking for very long outputs can degrade everyone. Enforce limits on tokens per minute as well as requests per minute, cap output length, and give batch or offline work a lower priority that only fills idle capacity. Under overload, shed early with a clear error and a retry hint; a request queued for a minute and then abandoned wastes capacity twice. Cancel generation promptly when the client disconnects.

## Where the money goes

Cost per million tokens is hardware cost divided by achieved throughput. The levers, roughly in order: batch well, keep utilisation high by mixing interactive with batch traffic, cache shared prefixes, quantise where evaluation shows quality holds, use speculative decoding for latency-sensitive single streams, and route simple requests to smaller models. Each lever should be introduced with a measured before and after, since their effects overlap and do not add up.

## Arguing build against buy

A hosted API is the right answer at low or unpredictable volume, or when the best available model matters most. Self-hosting pays off with steady high volume, data residency or privacy constraints, a custom fine-tuned model, or latency requirements you must control. It brings capacity planning, hardware failures and a continuing engine upgrade effort. Give the break-even reasoning in tokens per day and engineer time rather than asserting one side.

## Follow-up questions

**Why is GPU utilisation a misleading metric?** A GPU can read busy while running tiny batches. Measure tokens per second per dollar at your latency target.

**One giant shared pool or a pool per model?** Pool per model is simple; sharing GPUs across small models saves money but adds load and unload latency.

**How do you guarantee reproducible outputs?** Mostly you cannot across batch sizes and hardware; fix version, sampling settings and log outputs.
