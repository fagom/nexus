### What this is about
A serving system in miniature. Requests arrive over time, need both a slot and cache memory, and users judge you on latency. You simulate it and find which limit actually matters.

### What you need to know
- Each request is `(arrival step, output tokens, cache blocks needed)`.
- **Continuous batching** admits new requests whenever there is room.
- Admitting strictly in order is fair but means one large request can hold up others.
- **p50 / p95** latency: `np.percentile(values, 50)` and `95`.

### What you'll do
Run the first cell for 60 requests. Do tasks 1 and 2, compare the settings in the next cell, then task 3.

## Task 1
Write `serve(requests, slots, blocks)`. Steps count from 0. In each step:
1. Requests that have arrived join the queue.
2. Admit from the front while a slot is free **and** its blocks fit; stop at the first that does not.
3. Every running request produces one token; one that produced its last finishes on this step and frees its blocks.

**Return** each request's finish step, in input order.

## Task 2
Write `report(requests, finish)` returning `{"p50": ..., "p95": ..., "tokens_per_step": ...}`. Latency is `finish - arrival + 1`. Throughput is all output tokens divided by `max(finish) + 1`.

## Task 3
A variant: write `simulate(requests, capacity)`, where each is `(id, prompt_tokens, output_tokens)` and holds `prompt + output` of cache while running.
- All requests are waiting at the start; admit in order while they fit.
- Each step, every running request produces one token; finished ones free their cache.
- Reject any request larger than `capacity`.

**Return** `(ids in the order they finished, rejected ids)`.
