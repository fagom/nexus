## Decisions and trade-offs

- **Block, buffer or drop:** blocking pushes the problem upstream, buffering delays it, dropping loses it now and visibly.
- **What to shed first:** background and retryable work before user actions.
- **Where:** as early and cheaply as possible.

## How it fails

Unbounded queues turn overload into minutes of latency and then memory exhaustion. Rejection is so expensive that rejecting is itself the overload. Health checks fail under load and remove capacity. Retries from shed requests return at once. Priorities set by clients all become "critical".

## In production

Bound every queue and in-flight count, attach deadlines and discard expired work. Return a clear overload status with advice on when to retry. Export shed counts by priority. Load test beyond capacity and confirm that successful throughput stays level instead of collapsing.

## At large companies

Amazon's article on load shedding stresses goodput, the requests answered in time, and testing past the breaking point. Google's SRE book describes clients throttling themselves when rejections rise, and tagging requests by criticality.
