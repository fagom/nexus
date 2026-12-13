## Why run in more than one region

A single cloud region (several zones in one metro area) already survives the loss of a data centre. Teams go multi-region for three different reasons, and the design depends heavily on which ones apply:

1. **Latency**: a round trip from Sydney to Virginia is ~200 ms. Interactive apps feel sluggish when every request crosses an ocean.
2. **Availability**: whole-region outages are rare but real (control-plane failures, bad deploys, power events). Some businesses need to survive them.
3. **Data residency**: laws or contracts require EU users' data to stay in the EU, and so on.

Multi-region is one of the most expensive architectural choices you can make: in infrastructure (often ~2× or more), in engineering complexity, and in the consistency guarantees you can offer. Staff-level answers start by asking which of the three goals actually matters.

## Patterns, from simple to hard

**Backup and restore / pilot light.** Run in one region; replicate backups and data asynchronously to a second, with minimal or no live compute. Recovery takes hours, and recent writes may be lost. It's cheap, and enough for many internal systems.

**Active-passive (warm standby).** A second region runs a scaled-down copy with asynchronously replicated data. On failure, promote the replica databases, scale up, and switch DNS or global load balancing. **RTO** of minutes; **RPO** of seconds of lost writes (replication lag). Failover must be rehearsed; untested failovers usually fail.

**Active-active, partitioned by user ("home region").** Each user, tenant or account has a **home region** that owns its data; all regions serve traffic, and requests are routed to the user's home. Most requests stay local, so writes are fast and consistent. Cross-region interactions (a US user messaging an EU user) need explicit handling. This is how many large SaaS and social products scale, and it also solves residency.

**Active-active, globally replicated data.** Any region can write any record. Either:

- **Synchronous consensus across regions** (Spanner, CockroachDB, multi-region DynamoDB with strong consistency features): every write pays a cross-region quorum round trip (50–150 ms) but stays strongly consistent; or
- **Asynchronous multi-master** (Cassandra, DynamoDB global tables): writes are local and fast, and replicate in under a second or so, but concurrent writes to the same item in two regions **conflict**. Resolution is typically last-writer-wins by timestamp (silently dropping one write), or CRDTs, or application-level merges.

## Routing users

- **GeoDNS or anycast** sends users to the nearest healthy region.
- Then route to the **home region** for writes: the edge looks up the user's home (from a token claim or a small global directory) and forwards if necessary.
- **Health-based failover** at the global load balancer pulls a failing region out of rotation, but only works if the remaining regions have **capacity headroom** to absorb its traffic.

## Data: decide per dataset

| Dataset | Typical choice |
|---|---|
| User-owned data (documents, messages) | home region, async copy to a DR region |
| Global uniqueness (usernames, payments idempotency) | a single strongly consistent global store, or a home-region owner |
| Reference data (catalogue, config) | written in one region, replicated everywhere read-only |
| Caches, sessions | per region; tolerate a re-login after failover |
| Analytics | streamed to a central warehouse |

## Failing over a region

1. **Detect**: SLO-based signals per region, not one ping.
2. **Decide**: automatic for stateless tiers; often a human-approved switch for databases, because promoting an async replica loses the last seconds of writes and risks split brain if the old primary is merely partitioned.
3. **Shift traffic** gradually if possible, watching the receiving regions' load and caches (cold caches can melt databases).
4. **Fail back** carefully, reconciling any writes that diverged.

Run regular **game days** that actually evacuate a region.

## Worked example: a collaboration SaaS in US, EU and APAC

- Residency: EU customers' content must stay in the EU, so use home-region partitioning by **tenant**. A global directory maps `tenant → region`, replicated everywhere and cached at the edge.
- Each region runs the full stack across 3 zones, sized at **150% of its normal peak**, so either neighbour can absorb a third of a failed region's users in degraded mode (non-resident tenants only; EU-resident data fails over only within the EU, to a second EU region).
- Database: per-region Postgres clusters with synchronous replicas across zones, plus async replication to the paired DR region. RPO ≈ 5 s, RTO ≈ 15 min.
- Cross-tenant sharing (rare): served by calling the owning region's API, with ~150 ms extra latency accepted.
- Cost: roughly 2.3× a single-region deployment, justified by residency requirements for enterprise deals.

## What interviewers probe

- **Mid level:** why a second region helps, and DNS-based routing.
- **Senior:** active-passive vs active-active, RPO/RTO, replication lag, home-region partitioning, and conflict handling.
- **Staff:** start from the business drivers, choose per-dataset strategies, plan capacity for regional loss, run failover drills, comply with residency rules, and reason about the cost and organisational complexity.
