## Decisions and trade-offs

- **Layer 4 or layer 7:** routing connections is cheap and protocol-neutral; routing requests allows retries, path rules and per-request balance, at more cost.
- **Algorithm:** round robin assumes equal requests; least outstanding requests adapts to uneven ones.
- **Sticky sessions** keep local state usable and unbalance load and complicate draining.

## How it fails

A failing server that returns errors quickly looks like the least busy one and attracts more traffic. A health check that only asks whether the process answers keeps a broken server in rotation; one that checks every dependency can remove the whole fleet when a shared dependency blips. Long-lived connections stay where they were opened, so new servers receive nothing.

## In production

Drain before shutting down, add new instances gradually and set connection limits. Watch per-instance request rate and error rate, not only the total, since an average hides one bad server. Run the balancer itself redundantly, and test what happens when it loses a zone.

## At large companies

Amazon's Builders' Library article on health checks describes a server that began returning errors very quickly and drew more than its share of traffic as a result, and discusses failing open when all servers look unhealthy. It is worth reading before choosing what a health check should test.
