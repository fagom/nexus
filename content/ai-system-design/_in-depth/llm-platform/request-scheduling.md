## Questions to ask first

What is the mix of prompt and output lengths, which latency matters to which users, and is the traffic interactive, batch or both? How steady is demand through the day?

## Requirements

"Your p99 time-to-first-token is bad and tokens stutter. Why, and what do you change?" This is the deeper follow-up to any serving design: **how requests are scheduled onto GPUs**.

**Goals:** meet targets for TTFT and time per output token (TPOT) at the highest request rate; fair sharing; efficient KV memory.

## The two phases conflict

**Prefill** processes the whole prompt in parallel: compute-bound, bursty, and it decides TTFT. **Decode** produces one token per step: memory-bandwidth-bound, and it decides TPOT.

If they share a GPU, a long prefill stalls every decoding user: that is the stutter. If decode takes priority, new requests wait: that is slow TTFT.

## Numbers

A 16k-token prompt at 40k tokens/s of prefill takes 400 ms. A decode step for a batch of 100 might take 25 ms. So one large prefill inserted into the schedule delays everyone's next token by 16 steps' worth of time.

## Option 1: chunked prefill

Split a long prompt into chunks (say 2k tokens) and run one chunk per iteration alongside decodes. Each step stays bounded, the GPU's compute is used during memory-bound decoding, and TPOT becomes smooth. TTFT for the long request rises a little. It needs no extra hardware and is usually the first fix.

## Option 2: disaggregation

Run prefill and decode on **different GPU pools** and transfer the KV cache between them. The DistServe paper shows that separating the phases removes their interference and lets each be sized and parallelised for its own target, reporting several times more requests served within latency goals.

Costs: moving the KV cache (gigabytes for long contexts) needs fast interconnect; two pools to balance; more failure paths. Worth it at large scale with strict targets, not for a small deployment.

Sizing the split: if prefill work grows (longer prompts) the prefill pool saturates first; make the ratio adjustable.

## Admission and preemption

The scheduler decides each iteration which sequences run. It admits a request only if KV blocks can be reserved for its growth. When memory runs out mid-generation, it must preempt: **swap** the cache to host memory, or **discard and recompute**. Recompute is often cheaper for short prompts.

Policy choices:

- **First come, first served:** fair, suffers when a huge request blocks the line.
- **Shortest first** using predicted length: better averages, can starve long requests.
- **Priority with ageing:** interactive ahead of batch, but nothing waits forever.

## Prefix-aware scheduling

Many requests share a system prompt, documents or chat history. SGLang's RadixAttention keeps cached prefixes so they can be reused across requests, reporting large throughput gains on such workloads. With a fleet, the router must know (or approximate) which replica holds which prefix, or hashing the first N tokens to pick a replica gets most of the benefit cheaply.

Design prompts for it: stable content first, per-request content last.

## Architecture

Router → per-replica queue → scheduler loop → engine. In a disaggregated design: router → prefill instance → KV transfer → decode instance → stream.

```
each iteration:
  keep running decodes (subject to memory)
  if token budget remains: add the next prefill chunk
  if KV blocks free: admit from the queue by policy
  execute one batch; emit tokens; free finished
```

The **token budget per iteration** is the main dial: larger gives more throughput and longer steps.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Long prompt burst | TPOT spikes | chunking, separate pool |
| Memory exhaustion | preemption storms | reserve more, admit less |
| Prefill node dies mid-transfer | request lost | retry from the prompt |
| Skewed routing | one replica saturated | cap affinity, rebalance |
| Starvation | long requests never run | ageing |

## Rollout, measurement and cost

Report percentiles of TTFT and TPOT **and** goodput: the request rate at which targets are still met. Throughput alone rewards making every user slow. Test with a recorded distribution of prompt and output lengths, since averages hide the interference. Change one scheduler knob at a time and compare.

Cost: better scheduling is free capacity; disaggregation can strand GPUs if the two pools are unbalanced.

## How to answer in an interview

State the phases and their bottlenecks, show the interference with numbers, offer chunked prefill, then disaggregation with its transfer cost, then prefix-aware routing. Finish with how you would measure it.

## Going deeper: predicting output length and fairness

Output length is unknown at admission, which makes memory reservation a guess. Reserving the maximum wastes most of it; reserving too little causes preemption. Practical schedulers reserve incrementally in blocks and keep a safety margin, or use a predicted length from a small model or per-client history.

Fairness should be measured in **work**, not requests: count input and output tokens against each tenant, and serve the tenant with the least recent consumption first, within priority class. Otherwise one tenant sending huge prompts takes most of the GPU while looking polite in request counts.

## Diagnosing in production

When TTFT rises, split it: queueing time, prefill time, and transfer time if disaggregated. Queueing means capacity or admission; prefill means prompt length or cache misses. When TPOT rises, look at batch size, preemptions and whether prefill is interleaved. A trace per request with these timestamps answers most incidents in minutes; without it teams guess and add GPUs.

## Debugging the scheduler

Scheduling bugs look like random latency. Record for every request when it arrived, when it was admitted, each preemption, time to first token and total time, along with the batch composition at each step for a sampled window. Then questions have answers: did a long prompt delay everyone's decoding, was a request preempted repeatedly, or did the queue grow while memory was free because of an overly cautious admission rule?

Preemption that recurs is the thing to watch. A request evicted to free memory and re-admitted must redo its prefill or reload its cache; under pressure the system can spend much of its time doing that. Make admission more conservative, give preempted requests priority to finish, and reserve memory for the growth of requests already running instead of filling it with new ones.

## Priorities and tiers

Not all requests have the same urgency. Interactive chat needs a fast first token; an overnight batch job needs only completion. Give tiers separate queues with weights, let batch work fill idle capacity and yield instantly, and set an age limit so low priority work is not starved for ever. Be careful with shortest-first scheduling: it improves average latency and can push long requests out indefinitely.

## What a simulator buys

Scheduling policies are hard to reason about and expensive to test on real hardware. Record a trace of arrival times, prompt lengths and output lengths, and replay it through a model of the engine's cost per step. Compare policies on the percentiles of first-token and per-token latency and on throughput. The absolute numbers will be approximate; the ranking of policies is usually informative, and every change can be tried in minutes before a canary.

## Arguing the alternatives

Disaggregating prefill and decode gives each phase hardware and batching suited to it and predictable latency, at the cost of moving cache between machines and two pools to balance, one of which may sit idle when the traffic mix shifts. Chunked prefill keeps one pool, is simpler, and shares capacity automatically, with more interference between phases. Start with chunking. Move to separate pools when measurements show that prefill interference breaks the latency target and the traffic is large and steady enough to keep both pools busy.

## Harder follow-ups, answered

**Time to first token is fine and tokens stream unevenly. Why?** Long prefills are interrupting decoding. Lower the chunk size, cap prefill tokens per step, or separate the pools. Measure the gap between tokens at the tail, not its average.

**How do you admit a request when output length is unknown?** Reserve for an estimate with headroom, stop admitting when projected memory is near the limit, and preempt the newest if the estimate was wrong.

## The two-minute answer

"Prefill is compute heavy and decoding is memory-bandwidth heavy, and mixing them naively makes token streaming stutter. I start with continuous batching and chunked prefill, admit requests only when their memory can be reserved, preempt rarely and fairly, and route requests with shared prefixes to the replica that cached them. Priority tiers let batch work fill idle capacity. I measure time to first token, gap between tokens and throughput at the tail, replay traces in a simulator to compare policies, and move to separate prefill and decode pools when interference breaks the target and traffic justifies two pools."

## Follow-up questions

**Why does batch size help decode so much?** The weights are read once per step and serve every sequence in the batch.

**Where does speculative decoding fit?** It trades spare compute for fewer weight reads; it helps most at small batch sizes.

**What if outputs are very long?** Decode capacity and KV memory dominate; limit maximum length per tier and consider preemption to keep short requests fast.
