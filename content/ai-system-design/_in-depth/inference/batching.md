## Why batch

Decode is memory-bandwidth-bound: each step reads all the model's weights to produce one token per sequence. If the batch contains 1 sequence, you read 140 GB to make 1 token; with 64 sequences, you read the same 140 GB and make 64 tokens. **Batching is the single biggest lever on GPU throughput and cost per token** — often 10–50× versus serving one request at a time.

The catch: bigger batches make each step a bit slower and requests may wait to join, so latency per request rises. Serving is a constant negotiation between **throughput (cost)** and **latency (user experience)**.

## Static batching and its problem

The naive approach: collect N requests, run them together until **all** finish, then start the next batch.

Generation lengths vary wildly — one answer is 20 tokens, another 2,000. With static batching:

- Short requests finish early, but their slots sit **idle** until the longest finishes.
- New requests **wait** for the whole batch to end, inflating TTFT.

GPU utilisation is poor and tail latency is bad.

## Continuous (in-flight) batching

Modern servers (vLLM, TensorRT-LLM, SGLang, TGI) schedule at the granularity of **one decode step**:

- After every step, finished sequences leave the batch and **new requests join immediately**.
- The batch stays full; no request waits for unrelated long generations.

Combined with paged KV memory, continuous batching typically yields several-fold higher throughput than static batching at the same or better latency. It's the default in any serious LLM serving stack.

## Mixing prefill and decode: chunked prefill

A new request needs a prefill pass — compute-heavy and potentially long (a 30,000-token document). If the scheduler runs a big prefill as one step, every decoding request in the batch **stalls** for that duration, causing visible stutters in streams (inter-token latency spikes).

**Chunked prefill** splits long prefills into chunks (e.g. 512–2,048 tokens) and mixes one chunk with the ongoing decode tokens in each step. Decode streams stay smooth, and the GPU is better utilised because compute-heavy prefill chunks fill the arithmetic units that memory-bound decode leaves idle.

At larger scale, some systems go further and **disaggregate**: prefill runs on one pool of GPUs, decode on another, with KV caches transferred between them, so each pool can be sized and tuned independently.

## The scheduler's knobs

- **Max batch size / max tokens per step**: higher → more throughput, slower steps.
- **KV memory admission**: only admit requests whose KV cache will fit; otherwise queue (or preempt).
- **Priorities**: interactive chat ahead of batch jobs; short requests ahead of long ones to cut average latency (but watch starvation).
- **SLO-aware scheduling**: keep TTFT under, say, 1 s and ITL under 50 ms; shed or queue when the limits would be breached.

## The latency–throughput curve

Plot throughput (tokens/s per GPU) against per-request latency for increasing load. At low load, latency is minimal but GPUs are underused (expensive per token). As load rises, throughput climbs steeply while latency rises slowly — the sweet spot. Past a point, the KV cache fills, queues form, and latency shoots up with little throughput gain.

**Pick your operating point from your SLOs**: interactive products run below the knee; offline workloads (summarising a million documents) run at maximum throughput, and should use **batch APIs** (often ~50% cheaper) or dedicated off-peak capacity.

## Worked example: sizing for an SLO

A 70B model on an 8-GPU node, measured with a realistic prompt/output mix (1,500 in, 300 out):

| Concurrent sequences | Output tokens/s (node) | ITL (ms) | TTFT p95 (ms) |
|---|---|---|---|
| 8 | 400 | 20 | 250 |
| 64 | 2,400 | 27 | 450 |
| 160 | 4,000 | 40 | 900 |
| 256 | 4,400 | 58 | 2,600 |

With an SLO of ITL ≤ 40 ms and TTFT p95 ≤ 1 s, run at ~160 concurrent sequences → ~4,000 output tokens/s per node. Peak demand of 60,000 output tokens/s needs **15 nodes**, plus headroom for failures → ~18. Running at 256 would need fewer nodes but breaks the SLO.

## What interviewers probe

- **Senior:** why batching helps, continuous vs static batching, and the throughput–latency trade-off.
- **Staff:** chunked prefill and prefill/decode disaggregation, KV-aware admission and preemption, priority classes, choosing operating points from SLOs, and translating measured curves into node counts and cost.
