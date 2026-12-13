## Why redundancy

Everything fails eventually: disks, servers, racks, network links, whole data centres, and, most often, deployments. A **single point of failure (SPOF)** is any component whose failure takes the system down. Redundancy means having more than one of everything that matters, plus a way to **shift traffic** away from what broke, fast enough that users barely notice.

## What availability numbers mean

Availability is usually stated in "nines" over a period:

| Availability | Downtime per year | Downtime per 30 days |
|---|---|---|
| 99% | 3.65 days | 7.2 hours |
| 99.9% | 8.8 hours | 43 minutes |
| 99.95% | 4.4 hours | 22 minutes |
| 99.99% | 53 minutes | 4.3 minutes |
| 99.999% | 5.3 minutes | 26 seconds |

Two rules of thumb follow.

**Serial dependencies multiply.** If a request needs the API (99.95%), the database (99.95%) and the payment provider (99.9%) all to work, best-case availability is 0.9995 × 0.9995 × 0.999 ≈ **99.8%**. That's worse than any single part. Every hard dependency you add lowers the ceiling.

**Redundant copies combine.** Two independent replicas, each 99% available, are both down only 0.01 × 0.01 = 0.01% of the time, giving **99.99%**. The word "independent" carries a lot of weight: two servers on the same power feed, the same bad config, or the same buggy release fail together.

Also, four or five nines are impossible if failover requires a human. With 4.3 minutes a month, detection and recovery must be automatic.

## Active-passive vs active-active

**Active-passive (primary/standby).** One copy serves traffic; a standby is kept in sync and **promoted** when the primary fails. It's common for databases and stateful systems.

- Simple consistency, because there's one writer.
- Failover takes time: detect (10–30 s of missed health checks), promote, redirect clients. The standby's capacity is idle most of the time.
- Risk of **split brain** if the old primary isn't fenced off. Use a lease or consensus-based leader election.

**Active-active.** All copies serve traffic at once, behind a load balancer or DNS. It's natural for stateless tiers, and harder for data.

- Failure just removes a member, so recovery is near-instant, and all capacity is in use.
- With stateful data, concurrent writes in two places need conflict handling (partitioning by key, CRDTs, or a consensus store). Each copy must keep **headroom** to absorb a failed peer's load: two regions at 50% each, not 80%.

## Health checks that tell the truth

- **Liveness**: is the process up? A failure means restart it.
- **Readiness**: can it serve right now (warmed up, dependencies reachable)? A failure means stop sending traffic, but don't kill it.
- Shallow checks miss real failures (the process is up, but the database connection pool is exhausted). Deep checks can **cascade**: if every instance checks the database, and the database blips, the load balancer marks *everything* unhealthy at once. A common compromise is readiness checks that test local health and critical dependencies with short timeouts, plus "fail open" behaviour in the load balancer when everything looks unhealthy at once.

## Failure domains

Spread replicas so that one event can't take them all out:

- **Instance → rack → availability zone → region.** Most cloud designs run across 3 zones in one region; zones have independent power and networking but sub-2 ms latency between them.
- **Regions** protect against regional outages but add 30–150 ms latency between copies, so synchronous replication across regions is expensive.
- **Software is a failure domain too.** Roll out changes gradually (canary 1% → 10% → 100%), one zone or cell at a time, because bad deploys and config pushes cause more outages than hardware.

## Worked example: a 99.95% checkout API

- Stateless API on 9 instances across 3 zones behind a regional load balancer. Any zone can be lost, and the remaining 6 instances must handle peak, so size each zone for **50% of peak**.
- Database: primary in zone A, synchronous standby in zone B, asynchronous replica in zone C. Automated failover in ~30 s with fencing. **RPO = 0, RTO ≈ 30–60 s.**
- Payment provider: two providers with a circuit breaker and automatic switch, because one provider at 99.9% alone would eat the entire error budget.
- Error budget: 22 minutes a month. One 60 s database failover a month is affordable; a 30-minute manual intervention is not.

## What interviewers probe

- **Mid level:** spot SPOFs and add replicas and a load balancer.
- **Senior:** compute composite availability, choose active-active or active-passive for each tier, design health checks and failover with fencing, and state RPO and RTO.
- **Staff:** correlated failures (deploys, config, dependencies), cell-based isolation, regional evacuation drills, capacity headroom policy and its cost, and making availability targets explicit with the business.
