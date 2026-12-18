## 1
### Edge: many devices, one schema

Picture a **restaurant that serves thousands of different customers through one kitchen**. A child wants only a small plate of rice, a diabetic diner wants no sugar, a food blogger wants every dish with photos. If the kitchen only offered three fixed set meals, most people would get food they don't want, or have to order several set meals and pick through them. A better kitchen lets each diner say *exactly* what's on their plate. For a streaming service, the "diners" are TVs, phones, tablets, game consoles and browsers, each showing a different screen, and the "plate" is the data behind it.

The caption: *"Clients ask for exactly the fields a screen needs."* The picture shows one box: `TV app (one query)`.

A note on sources: this lesson describes the architecture that Netflix engineers have discussed publicly in talks and engineering blog posts (a federated GraphQL layer in front of Java services, an open-source GraphQL framework, and large-scale JVM upgrades). Details change over time and I don't have internal knowledge; treat the specifics as an illustration of the *ideas*, which you can use for any large organisation.

### The problem: many screens, many services

Think about one screen, say the home page of a streaming app. It shows rows of titles. For each title it may need: the artwork, the name, a synopsis, the maturity rating, whether you've watched part of it, the "match percentage", the runtime, whether it's downloadable, subtitles available. These facts live in different services owned by different teams: catalogue, artwork, personalisation, viewing history, rights and availability.

The traditional approach, a REST API per client or per resource, struggles:

| Approach | What goes wrong at scale |
|---|---|
| **One REST endpoint per resource** (`/titles/7`, `/artwork/7`, `/history/7`) | The app makes dozens of calls per screen; each is a network round trip over a slow mobile link; the **waterfall** (call A to learn what to ask B) adds up |
| **One fat endpoint per screen** (`/home`) | Each device type needs a slightly different version (a TV shows a big synopsis, a watch shows none): endpoints multiply, and over-fetching wastes bandwidth |
| **A backend-for-frontend (BFF) per device** | Each device team writes and maintains aggregation code; duplicated, drifts, and the BFF teams become bottlenecks |
| **Clients call services directly** | Every client must know every service; every internal change breaks apps already installed on millions of TVs that you can't update |

The deep issue is **coupling between the many client versions you can't control and the many services you can**. Apps on old televisions live for years; backend teams want to move quickly.

### GraphQL: the client describes what it needs

**GraphQL** is a query language and runtime for APIs. The server publishes a **schema**: a typed description of everything available. The client sends a **query** naming exactly the fields it wants, and receives a response shaped like the query, in **one request**:

```graphql
# Schema (excerpt)
type Show {
  id: ID!
  title: String!
  synopsis: String
  artwork(format: ArtworkFormat!, width: Int): Image
  maturityRating: Rating
  viewing: ViewingProgress          # personalised: depends on the caller
  episodes(first: Int, after: String): EpisodeConnection
}
type Query { homeRows(profileId: ID!, first: Int): [Row!]! }
```

```graphql
# A phone's home screen
query Home($profile: ID!) {
  homeRows(profileId: $profile, first: 5) {
    title
    shows(first: 12) { id title artwork(format: PORTRAIT, width: 300) { url } viewing { percentWatched } }
  }
}
```

The TV app asks for larger artwork and a synopsis; the watch app asks for the title only. Same schema, different queries, **no new backend endpoints**. Compare the old way: three REST calls, each returning fields the phone then discards.

Benefits:

1. **One round trip per screen**: fewer calls over slow networks
2. **No over- or under-fetching:** less data on the wire, fewer follow-up calls
3. **Strong typing and introspection:** the schema documents itself; tools generate client code
4. **Client autonomy:** front-end teams change what they fetch without waiting for backend work
5. **Evolution without versions:** add fields freely; mark old ones `@deprecated`; clients that never ask for a field are never affected (the additive-change rule from the REST lesson, made structural)

Costs and cautions:

| Concern | Detail |
|---|---|
| **Query cost** | A client can ask for a deeply nested, expensive query. Mitigate with depth limits, complexity scoring, **persisted queries** (only pre-registered queries allowed in production), timeouts |
| **N+1 on the server** | Resolving `shows → artwork` per show can call the artwork service once per show; fix with **batching** (the DataLoader pattern: collect keys within one tick, fetch together) |
| **Caching** | One POST endpoint defeats HTTP caching; cache at the field/service level or use persisted GET queries |
| **Authorisation** | Per-field rules (the ownership lesson applies to every resolver, not only the top-level one) |
| **Error model** | Partial success: a response can carry data *and* errors for specific fields; clients must handle both |
| **Observability** | One endpoint hides which operation is slow; label queries by operation name |

### Reading the diagram

One box: `TV app (one query)`. **Everything the screen needs is requested in a single query, written by the client team in terms of what the screen shows, rather than in terms of how many services hold the pieces.** Say two things a client gains by asking for exactly the fields it displays.

### What an interviewer will push on

*"Why would a large company put GraphQL in front of its services?"* "Many device types with long-lived app versions need different slices of the same data. GraphQL lets each client fetch exactly what a screen needs in one round trip, decouples client releases from backend changes through an additively evolving schema, and removes the need for per-device aggregation endpoints."

*"What are GraphQL's drawbacks?"* "Unbounded query cost needs depth and complexity limits or persisted queries; naive resolvers cause N+1 backend calls unless batched; HTTP caching is harder; per-field authorisation must be enforced; and monitoring needs operation-level naming."

> **New words**
> - **GraphQL:** a typed query language where clients choose the fields.
> - **Schema:** the typed description of what the API offers.
> - **Query / resolver:** the client's request / the code that fetches a field.
> - **Over-fetching:** receiving more data than needed.
> - **Waterfall:** sequential calls that each depend on the last.
> - **BFF (backend for frontend):** a server layer built per client type.
> - **Persisted query:** a pre-registered query referenced by id.
> - **DataLoader:** batches and caches key lookups within one request.

### Check yourself

**1. What problem does one GraphQL query solve compared with three REST calls?**
It fetches everything a screen needs in one round trip, with only the requested fields.

**2. Why are old app versions a reason to prefer an additive schema?**
They can't be updated quickly, so the backend must keep serving fields they still ask for.

## 2
### Services: owned by teams

The caption: *"Each serves its slice of the schema."* The picture adds `GraphQL gateway (federated)` and `Java services (gRPC)`: `TV app → gateway → services`.

### One schema, many owners

A single GraphQL server with every resolver would become a monolith that every team must edit and deploy together, which is exactly what a company with hundreds of services wants to avoid. The answer is **federation**: *one logical schema, composed from many independently owned subgraphs.*

```
                       ┌──────────────── federated gateway (router) ────────────────┐
 TV app ──one query──▶ │ plans the query, calls the right services, stitches results │
                       └───────┬──────────────┬───────────────┬──────────────────────┘
                               ▼              ▼               ▼
                    catalogue service   artwork service   viewing-history service     (each a Java service,
                    owns: Show, Episode  owns: Image       owns: ViewingProgress         owning its slice of the schema)
```

Each team defines the part of the schema for the data it owns and can extend types owned by others:

```graphql
# catalogue team's subgraph
type Show @key(fields: "id") { id: ID!  title: String!  synopsis: String }

# viewing-history team's subgraph: adds a field to Show without touching the catalogue code
extend type Show @key(fields: "id") { id: ID!  viewing: ViewingProgress }
```

The gateway holds the **composed supergraph**, builds a **query plan** for each request (which subgraph answers which fields, in what order, what can run in parallel), executes it, and merges the pieces. The client sees one seamless API.

Why this matters organisationally (Conway's law in action): **the schema mirrors team boundaries.** Each team ships its subgraph on its own schedule, owns its on-call, and changes its fields without a company-wide release train. The platform team owns the gateway and the composition checks that stop one team from breaking the whole graph (schema-compatibility checks run in CI before a subgraph can deploy).

### The Java side: services and gRPC

Behind the gateway, the services are mostly **Java**, a long-running, mature-ecosystem choice for large backend fleets. Two choices stand out in what Netflix has described publicly:

**1. A framework for GraphQL services in Spring Boot.** Netflix open-sourced the **Domain Graph Service (DGS) framework**, which lets a Spring Boot service expose its slice of the graph using annotations:

```java
@DgsComponent
public class ShowDataFetcher {
    private final ShowRepository shows;
    ShowDataFetcher(ShowRepository shows) { this.shows = shows; }

    @DgsQuery
    public Show show(@InputArgument String id) { return shows.find(id); }

    @DgsData(parentType = "Show", field = "episodes")
    public CompletableFuture<List<Episode>> episodes(DgsDataFetchingEnvironment env) {
        DataLoader<String, List<Episode>> loader = env.getDataLoader(EpisodesLoader.class);      // batched: avoids N+1
        Show show = env.getSource();
        return loader.load(show.id());
    }
}
```

Familiar pieces from earlier lessons: Spring Boot, dependency injection, `CompletableFuture`, batching.

**2. gRPC between services.** Inside the data centre, services talk over **gRPC**: binary Protocol Buffers messages over HTTP/2, with schemas (`.proto` files), generated clients, streaming, deadlines and cancellation built in.

| | REST + JSON | gRPC + Protobuf |
|---|---|---|
| Payload | Text, larger, slower to parse | Binary, compact, fast |
| Contract | OpenAPI (optional) | `.proto` (required, generates code in many languages) |
| Transport | HTTP/1.1 or 2 | HTTP/2 (multiplexing, streaming) |
| Deadlines | Hand-rolled | **Built-in deadline propagation** (the timeouts lesson) |
| Browser support | Native | Needs a proxy (gRPC-web) |
| Best for | Public APIs | Internal service-to-service traffic |

The pattern: **GraphQL at the edge** (for the humans and devices that vary), **gRPC in the middle** (for efficient, typed, internal calls). The gateway or each subgraph translates between them.

### Making the fleet resilient

At this scale individual failures are daily events, so the earlier production lessons apply everywhere: **timeouts** and **deadlines** on every call, **retries with budgets**, **circuit breakers and bulkheads**, **fallbacks** (a personalised row falls back to a generic one; missing artwork falls back to a default), and **load shedding**. Netflix is well known for popularising **chaos engineering** (deliberately killing instances and injecting latency in production to prove the fallbacks work) and for open-sourcing resilience libraries early (Hystrix, now in maintenance and succeeded by libraries like Resilience4j). The lesson isn't any one tool: design every call as one that *will* eventually fail, and **practise failure**.

### Data and statelessness

Services are designed **stateless** (any instance can serve any request) so the fleet can scale by adding instances and survive losing any of them. State lives in dedicated stores chosen per workload: caches (an in-memory/ distributed layer for very hot reads), wide-column and key-value stores for huge scale, relational databases where transactions matter, and search indexes. Each service **owns its data**: others access it through the service's API, never its tables, so the owner can change storage freely. Replication across zones and regions provides availability; designs accept **eventual consistency** where staleness is harmless (viewing history appearing a few seconds late) and demand strong consistency only where required (billing).

### Reading the diagram

Three boxes: `TV app (one query)`, `GraphQL gateway (federated)` and `Java services (gRPC)`. **The gateway splits the one query among the services that own each field, and the services answer over gRPC; the TV app never learns how many services were involved.** Say which team should own the `viewing` field of a `Show` and how it can add it without editing the catalogue code.

### What an interviewer will push on

*"What is federation and why use it?"* "Many teams each own a subgraph of one logical GraphQL schema, and a gateway composes them and plans each query across the owners. It scales ownership: teams ship independently, extend types owned by others, and composition checks in CI stop breaking changes, while clients still see one API."

*"Why gRPC internally but GraphQL at the edge?"* "Edge clients are diverse and need flexible, minimal payloads, which GraphQL gives; internal calls favour compact typed binary contracts, HTTP/2 streaming and built-in deadlines, which gRPC gives."

> **New words**
> - **Federation:** composing one schema from independently owned subgraphs.
> - **Subgraph / supergraph:** one team's schema / the composed whole.
> - **Query plan:** the gateway's strategy for resolving a query across services.
> - **DGS framework:** Netflix's open-source Spring Boot GraphQL library.
> - **gRPC / Protobuf:** binary RPC over HTTP/2 with typed contracts.
> - **Conway's law:** system structure mirrors the organisation's.
> - **Chaos engineering:** deliberately injecting failure to test resilience.
> - **Stateless service:** one holding no per-user state between requests.

### Check yourself

**1. How can the viewing-history team add a field to `Show` without changing the catalogue service?**
By extending the `Show` type in its own subgraph, which the gateway composes into the supergraph.

**2. Name one benefit of gRPC for internal calls.**
Compact typed binary messages, HTTP/2 streaming, or built-in deadline propagation.

## 3
### Platform: upgrade everyone

The caption: *"Shared build tooling and frameworks make fleet-wide change possible."* The picture's last box: `data (stores)`.

### The hidden cost of "everyone owns their service"

Hundreds of teams, each with its own service, is great for speed and awful for **change that must happen everywhere**: a security vulnerability in a library (Log4Shell in December 2021 forced every Java company to find and patch every use within days), a new JDK release, a deprecated framework, a new authentication standard. If each team handles it separately, some never will, and the company runs a museum of old versions.

Large operators answer with a **platform**: a paved road of shared build tooling, base images, frameworks and conventions that make doing the right thing the default and fleet-wide change feasible. Netflix has spoken about a "paved road" philosophy (supported, well-integrated tools that teams are *encouraged* but not forced to use), and about running very large numbers of JVM services on a small number of supported Java versions.

### The pieces of a platform

| Piece | What it gives | Effect on upgrades |
|---|---|---|
| **Shared build plugins and BOMs** (Gradle/Maven) | One place defines compiler flags, dependency versions, test setup, packaging | Bump a version centrally; every service picks it up on next build |
| **Dependency locking and a bill of materials** | Known set of compatible library versions | "Which services use library X?" is a query, not an archaeology project |
| **Base images / runtime** | JDK, CA certificates, JVM flags, agents (tracing, security) baked in | Rebuild images to roll a JDK patch fleet-wide |
| **Application framework** (Spring Boot with company starters) | Standard configuration, metrics, logging, security, service discovery | Framework upgrade = one starter upgrade, not 500 hand edits |
| **Standard deployment pipeline** | Build → test → canary → promote, with automated rollback | Safe, uniform rollout of any change |
| **Service catalogue / ownership registry** | Who owns what, which version they run | Know whom to contact, track progress |
| **Compatibility checks in CI** | Schema/contract checks, API diff, deprecation scanners | Catch breaks before deploy |
| **Telemetry baked in** (metrics, traces, logs) | Every service emits the same signals | Compare "before/after" for a change across the fleet automatically |

### How a platform makes upgrades routine

```
platform team: new JDK image + build plugin version + framework starter, tested against a sample of real services
   → automated pull requests (or bot-driven version bumps) open in every repository
   → each service's own CI runs its tests on the new version
   → canary deploys compare metrics (latency, errors, GC, CPU) against the old version
   → promotion if healthy; rollback if not
   → dashboards show % of fleet on each version; owners of stragglers are nudged, then escalated
```

Key idea: **upgrades become a pipeline**, not a project. The marginal cost of the 300th service is tiny because the pipeline does the work and the telemetry does the judging. (The next lesson covers JDK-upgrade tactics in depth.)

### Paved road, not a cage

A platform succeeds when using it is **easier** than not using it:

- **Good defaults and documentation**; self-service onboarding (a project generator)
- **Escape hatches** for teams with unusual needs, with the understanding that off-road teams carry more of the maintenance cost
- **Backward compatibility and deprecation windows:** announce, provide automated migrations, support N and N−1 for a defined time
- **Measure adoption and pain** (time to first deploy, upgrade lead time) and treat the platform as a product with customers (the engineers)
- **Avoid over-centralisation:** a platform team that must approve everything becomes the bottleneck it was meant to remove

### Data stores in the picture

The last box, `data (stores)`, reminds us what sits behind the services. At this scale, **no single database fits all**: pick per workload and let each service own its data:

| Need | Typical store type |
|---|---|
| Massive scale, simple access by key, high availability across regions | Wide-column / key-value (Cassandra-style) |
| Very hot, low-latency reads | In-memory cache layers (the caching lesson), often replicated across zones |
| Transactional relationships (billing, accounts) | Relational (MySQL/Postgres/CockroachDB-style) |
| Full-text and faceted search | Search engine (Elasticsearch/OpenSearch) |
| Streams and event logs | Kafka-style logs (the messaging lesson) |
| Analytics and ML | Data lake and warehouse |

Platform support again matters: shared client libraries with timeouts, retries and metrics preconfigured, so each service gets resilient database access by default.

### Lessons you can reuse in your own organisation

1. **Decouple the many clients from the many services** with a thin, evolvable contract (GraphQL schema, or a stable API gateway)
2. **Align ownership with team boundaries** (federated subgraphs, owned data)
3. **Choose the protocol by audience:** flexible at the edge, efficient inside
4. **Assume failure:** timeouts, fallbacks, shedding, chaos testing
5. **Invest in the paved road:** shared build, runtime and telemetry make fleet-wide change cheap
6. **Make changes observable:** the same metrics everywhere let you judge a rollout automatically
7. **Keep versions few:** a fleet on two JDK versions is manageable; on seven it isn't

### The whole answer, in one minute

> "A large streaming company serves many device types with long-lived app versions, so it puts a GraphQL schema at the edge: each client asks for exactly the fields a screen needs in one round trip, and the schema evolves additively. Because one team can't own the whole graph, the schema is federated: teams own subgraphs for their data, extend types owned by others, and a gateway plans each query across them, with composition checks in CI. Behind it are stateless Java services, built on Spring Boot with an open-source GraphQL framework, calling each other over gRPC for compact typed contracts and built-in deadlines, each owning its own data store and designed for failure with timeouts, fallbacks, shedding and chaos testing. A paved-road platform of shared build plugins, base images, frameworks, pipelines and uniform telemetry makes fleet-wide changes, like a JDK or library upgrade, a routine automated pipeline judged by metrics rather than a project per team."

### Reading the diagram

Four boxes: `TV app (one query)`, `GraphQL gateway (federated)`, `Java services (gRPC)` and `data (stores)`. **The last box is the foundation: each service reaches only its own stores, and because the platform's shared tooling sits across all the boxes, a change to one layer can be rolled out to every service in it.** Say what a platform team changes once so that hundreds of services get a patched JDK.

### What an interviewer will push on

*"How can an organisation with hundreds of services still upgrade a library or JDK quickly?"* "Through a paved-road platform: shared build plugins and BOMs, base images and a standard framework starter let one central change flow into every repository via automated pull requests, each service's CI and a canary compare metrics against the old version, and dashboards track stragglers. It turns upgrades into a pipeline."

*"What are the risks of a central platform team?"* "It can become a bottleneck or impose a cage. Success needs good defaults, self-service, escape hatches, deprecation windows and treating the platform as a product with measured adoption."

> **New words**
> - **Platform / paved road:** shared tooling that makes the right way the easy way.
> - **BOM (bill of materials):** a curated set of compatible dependency versions.
> - **Base image:** a standard container image with runtime and agents.
> - **Dependency locking:** pinning exact transitive versions.
> - **Canary:** gradual rollout compared against the old version.
> - **Service catalogue:** a registry of services, owners and versions.
> - **Deprecation window:** the period an old version stays supported.
> - **Log4Shell:** the 2021 Log4j vulnerability that forced fleet-wide patching.

### Check yourself

**1. Why does a shared build plugin make a security patch faster?**
One central change in the plugin or BOM reaches every service on its next build instead of requiring hundreds of separate edits.

**2. What does "paved road, not a cage" mean?**
The platform is the easiest supported path but teams may leave it for good reasons, accepting more of the maintenance burden.
