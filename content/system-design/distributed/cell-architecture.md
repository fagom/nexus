## The blast-radius problem

Redundancy protects you against a machine or zone failing. It doesn't protect you against the things that actually cause most large outages: a **bad deploy**, a **bad configuration push**, a **poison request** that crashes every server it reaches, a runaway customer workload, or a shared database hitting a limit. In a single big fleet, these hit **everyone at once**, because every instance runs the same code and shares the same dependencies.

**Cell-based architecture** limits the blast radius by splitting a service into many **independent, identical, self-contained copies** called cells, and assigning each customer to one cell.

## What a cell is

A cell is a complete, small instance of the service: its own compute, its own database and cache, its own queues. It holds a slice of customers, say 2% of tenants. Cells **don't share state** with each other and don't call each other for normal requests.

In front sits a very thin **cell router**: it maps a request's partition key (tenant id, account id, user id) to a cell via a **cell mapping** and forwards it. The router must be extremely simple and robust, because it's the one shared component.

## What cells buy you

- **Blast radius**: a failure inside a cell affects only that cell's customers. With 50 cells, a bad deploy caught in the first cell hurts 2% of customers for minutes, instead of 100%.
- **Safer deploys**: roll out **cell by cell** in waves, starting with an internal or low-risk cell, then 1 cell, then 10%, then the rest, with automatic rollback on SLO regressions.
- **Bounded scale**: each cell has a fixed maximum size that you've load-tested. You **scale out by adding cells**, never by pushing one system past sizes you've never seen. Many "unknown unknown" scaling failures disappear.
- **Noisy-neighbour isolation**: a huge or abusive customer can be moved to a dedicated cell.
- **Predictable testing**: you can test a full cell at maximum size, which you can't do for a whole global fleet.

AWS uses cells extensively for its own services, and many large SaaS companies (Slack, Salesforce, Shopify-style "pods" or shards) apply the same idea.

## What they cost

- **Cross-cell operations** are hard: anything spanning customers in different cells (global search, cross-tenant sharing, analytics, global uniqueness) needs a separate global service or an asynchronous aggregation layer.
- **Cell placement and migration**: moving a big tenant from one cell to another (because it outgrew a cell, or for rebalancing) requires a careful live data migration, comparable to a database migration.
- **Overhead**: many small cells have more fixed costs (monitoring, minimum instance counts, database replicas) than one large fleet, though utilisation can still be high.
- **The router and the mapping** are critical. Keep them static-ish, cached everywhere, and able to keep working from a stale copy.
- **Tooling**: deployments, dashboards and on-call need to understand cells (fleet-wide views with per-cell drill-down).

## Design choices

- **Partition key**: one the majority of requests naturally carry and that rarely needs cross-partition queries, usually the tenant or account.
- **Cell size**: small enough that the blast radius is acceptable, and large enough to keep overhead reasonable. Often each cell is capped at a tested multiple of current per-cell load.
- **Mapping**: a small table of `tenant → cell`, replicated to every router, ideally assignable at sign-up and rarely changed. Hash-based mapping is simpler but makes moving individual tenants harder.
- **Shuffle sharding** (a related idea): give each customer a random small *combination* of workers from a pool, so two customers rarely share all of theirs. A poison workload from one customer then takes out only the few combinations that overlap it.

## Worked example: a messaging SaaS

- 40,000 workspaces, 30M users. Monolithic deployments had two global outages last year from bad config pushes.
- Move to **cells of ~800 workspaces each**, so 50 cells, each with its own app servers, a Postgres cluster, Redis and a job queue. Max cell size tested to 2× current load.
- The router maps `workspace_id → cell`, from a mapping replicated to every edge node; requests without a workspace (sign-in) go to a small global identity service.
- Deploys: cell 0 (internal workspaces) → 1 cell → 5 cells → 25 → all, with 30-minute bake times and automatic halt on error-budget burn.
- Cross-workspace channels: a global "shared channel" service relays messages between cells asynchronously.
- Big enterprise workspaces get dedicated cells, which also helps with residency and compliance.

## What interviewers probe

- **Senior:** recognise that redundancy doesn't contain bad deploys, and explain cells with a router and wave-based deploys.
- **Staff:** choose the partition key and cell size, the router and mapping design, cross-cell features, tenant migration, the cost trade-offs, and how cells change deployment, testing and on-call across the organisation.
