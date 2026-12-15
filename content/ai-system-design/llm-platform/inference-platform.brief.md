### What this is about
A platform serves several models to many teams. You work out how many copies of each model to run, which copy gets a request, and who is served first when there isn't room. All figures are invented.

### What you need to know
- A replica processes input and output tokens at different speeds; a mix needs `input_rate/input_tps + output_rate/output_tps` replicas.
- **Headroom** 0.7 means aim to use only 70%.
- Sending requests with the same prefix to the same replica reuses its cache, unless it is overloaded.
- **Quotas** per tenant and a priority for **interactive** users keep things fair.

### What you'll do
Run the first cell for model speeds and demand. Then do both tasks.

## Task 1
`demand[model]` is `(requests per second, input tokens, output tokens)`.

Write `replicas(model, headroom=0.7)`: the formula above divided by `headroom`, rounded up.

Write `route(prefix_hash, loads)`: the home replica is `prefix_hash % len(loads)`. Use it unless its load is more than 2 above the smallest; then use the least loaded (lowest index on a tie).

## Task 2
Write `admit(requests, quota, capacity)`, requests being `(id, tenant, tokens, interactive)`.

Consider all interactive requests first, then the others, each group in order. Admit one if the tenant's total stays within `quota` and everyone's within `capacity`. **Return** the admitted ids in the order admitted.
