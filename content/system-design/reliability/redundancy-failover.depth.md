## Decisions and trade-offs

- **Active-passive** is simple and leaves hardware idle and the standby untested; **active-active** uses everything and must handle concurrent writes.
- **Failure detection:** short timeouts react fast and misfire during pauses.
- **Automatic or manual promotion** for stateful systems depends on how bad a wrong promotion is.

## How it fails

The standby has drifted: old configuration, expired certificate or too little capacity, discovered only when needed. Redundant copies share one dependency, such as a single DNS provider or one bad configuration push, and fail together. Failover itself causes the outage by flapping back and forth. Two nodes both act as primary.

## In production

Exercise failover on a schedule, in production if you can. Keep capacity so the survivors carry full load. Spread across zones and stagger changes, since software and configuration faults are correlated and redundancy does not help with them. Record time to detect and time to recover, and compare with the availability you promise.

## At large companies

Amazon's article on health checks discusses the risk that automation removes too many servers at once on a shared fault, and describes limiting how much of a fleet can be taken out, and failing open when everything looks unhealthy.
