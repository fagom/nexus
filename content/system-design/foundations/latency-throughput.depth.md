## Decisions and trade-offs

- **Batching** raises throughput and adds waiting time to each item. Cap the wait, not only the batch size.
- **Utilisation target:** running near 100% looks efficient and makes queueing delay grow steeply. Capacity held in reserve is what keeps latency predictable.
- **Parallelism** shortens a request and multiplies the load it creates.

## How it fails

A service meets its average and fails its users, because the slowest one percent is ten times slower and a page that makes many calls almost always meets one of them. Load tests that send the next request only after the previous reply hide this: when the server stalls, the tool stops sending. Queues hide overload until the delay exceeds what callers will wait, after which the server works hard on abandoned requests.

## In production

Set targets as percentiles over a time window, and measure from the caller's side. Export queue depth and waiting time, since they rise before errors do. Use Little's law (in flight = arrival rate × time) to size threads and connections, and load test beyond the expected peak with a fixed arrival rate. When latency rises, check what changed in time-in-system for each dependency before adding servers.
