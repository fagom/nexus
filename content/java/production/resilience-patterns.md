## Patterns

- **Circuit breaker:** after enough failures, fail immediately for a while, then allow a probe.
- **Bulkhead:** a separate limit (semaphore or pool) per dependency.
- **Load shedding:** reject work you cannot finish in time.
- **Fallback:** a cached or reduced answer.

Libraries such as Resilience4j implement these; knowing the state machine lets you configure them sensibly.

## Decisions and trade-offs

- A breaker that trips too readily causes its own outage. Base it on a failure rate over a window with a minimum number of calls.
- Fallbacks are code that runs rarely and is often broken when needed. Test them, or do without.

## How it fails

- Cascading failure: instances crash under load, their share moves to the rest, which crash faster.
- A health check that fails under load removes capacity exactly when it is needed.
- An unbounded queue in front of a limit moves the problem rather than solving it.

## At large companies

Amazon's article on load shedding separates throughput from **goodput**, the requests answered successfully and in time, and recommends load testing well past the point of failure to see which way goodput goes. Google's SRE book treats load shedding, graceful degradation and retry limits as the defences against cascading failure.

## In production

Expose breaker state and shed counts. Practise: inject latency into a dependency in staging and confirm the service stays up and recovers without a restart.
