## The question behind the buzzwords

A **monolith** is one deployable application: one codebase, one build, one process type (scaled horizontally), usually one database. **Microservices** split the system into independently deployable services, each owning its own data and talking over the network.

The real question isn't technical fashion. It's **how many teams need to change the system independently, and what are you willing to pay for that independence?**

## What a monolith does well

- **Simple to build, test and debug.** A function call is a function call; a stack trace shows the whole path; a transaction can span orders and payments.
- **Fast to change across boundaries** while the domain is still being discovered. Moving a field is a refactor, not a cross-team migration.
- **Cheap to operate**: one pipeline, one set of dashboards.

Many very large products (Shopify, Stack Overflow, Basecamp, large parts of GitHub) run on well-structured monoliths. A **modular monolith**, with strong internal module boundaries enforced by tooling, gets most of the design benefits without the network.

## What microservices buy you

- **Independent deployment.** Team A ships search five times a day without coordinating with Team B's billing release.
- **Independent scaling** and technology choices: the image-processing service runs on GPU nodes, while the API is plain CPU.
- **Fault isolation**, if designed for it: a crash in recommendations need not take down checkout.
- **Clear ownership.** One team owns a service, its data, its on-call and its roadmap.

## What they cost

- **Network calls instead of function calls**: latency, partial failures, timeouts, retries, serialisation and versioned contracts.
- **No cross-service transactions.** Consistency needs sagas, outboxes and idempotency (see the sagas lesson).
- **Operational overhead**: service discovery, per-service CI/CD, observability with distributed tracing, and on-call for dozens of things.
- **Data duplication** and eventual consistency between services' copies.
- **The distributed monolith**: services that must be deployed together and call each other synchronously in long chains. This has all the costs of both approaches and the benefits of neither.

## Drawing boundaries

Good boundaries follow **business capabilities** and **data ownership**, not technical layers:

- Good: `catalog`, `ordering`, `payments`, `shipping`, `identity`. Each owns its data and its rules.
- Bad: `database-service`, `validation-service`, `frontend-service`. Every feature change touches all of them.

Heuristics:

- **High cohesion, low coupling.** Things that change together live together. If two services always change in the same PR, they're one service.
- **One owner per piece of data.** Other services ask the owner (an API call), or keep a read-only copy fed by events. Never share a database table between services.
- **Align with teams** (Conway's law): a service should be owned by one team, and a team can own several.
- **Async where possible**: publish events like `OrderPlaced` rather than synchronously calling five services during checkout.

## Migrating: the strangler fig

Rewriting a monolith into services in one go almost always fails. Instead:

1. Put a routing layer (gateway or proxy) in front of the monolith.
2. Pick a well-bounded capability with real pain, e.g. search or notifications, and build it as a service.
3. Route that capability's traffic to the new service; move its data ownership with dual writes or change-data-capture, then cut over.
4. Repeat. The monolith shrinks gradually, and may never disappear entirely, which is fine.

## Worked example: when to split

A 40-engineer company runs a Rails monolith with a 45-minute CI build. Deploys queue up, because 6 teams share one release train, and a memory leak in PDF generation crashes the whole web tier weekly.

- **Split first:** PDF generation, since it's a resource-hungry, isolated, async job with a clear interface, and search, which needs its own datastore and scaling.
- **Don't split yet:** orders and payments share transactional invariants and change together. Keep them in the monolith but as separate modules, and speed up CI and the deploy pipeline instead.
- **Fix the real bottleneck:** much of the pain was the build and the release process, not the architecture.

## What interviewers probe

- **Mid level:** list the trade-offs honestly; know that microservices aren't free.
- **Senior:** draw service boundaries by domain and data ownership, choose sync vs async communication, handle cross-service consistency, and plan a strangler-fig migration.
- **Staff:** connect the architecture to team topology and delivery speed, platform investment (paved roads, templates, observability), when to consolidate services, and the economics of the migration.
