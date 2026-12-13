## The problem

In a modern deployment, instances come and go constantly: autoscaling adds ten pods, a deploy replaces all of them, a node dies. Their IP addresses change every time. A service that wants to call `payments` can't hard-code `10.0.4.17:8080`. It needs to discover the **current, healthy** instances, and spread its calls across them.

On top of that, every service needs the same cross-cutting features: TLS, authentication, retries, timeouts, metrics and traces. Implementing all of that in every service, in every language, is repetitive and inconsistent. Gateways and service meshes exist to pull those concerns out of application code.

## The service registry

A **registry** holds the live mapping `service name → healthy instances`. Instances register on start-up (or the platform registers them) and are removed when health checks fail or their lease expires.

- **Kubernetes**: the API server tracks pods; a `Service` gives a stable virtual IP and DNS name (`payments.default.svc.cluster.local`), and endpoints update automatically as pods change readiness.
- **Consul, etcd, ZooKeeper, Eureka**: standalone registries with health checks and watches, common outside Kubernetes.
- **DNS** is the simplest form of discovery, but TTLs and client caching make it slow to react to changes.

## Client-side vs server-side discovery

**Server-side discovery.** The client calls a stable address (a load balancer or a Kubernetes service VIP), and the infrastructure picks an instance. Clients stay simple and language-agnostic. The cost is an extra hop, or reliance on kernel-level forwarding, and a coarser balancing policy.

**Client-side discovery.** The client library queries the registry (and caches and watches it), then chooses an instance itself, e.g. by least outstanding requests. There's no extra hop, and smarter balancing is possible (zone-aware routing, retrying a different instance). The cost is a discovery library in every language you use. gRPC with xDS works this way.

## API gateway: the front door

An **API gateway** sits at the edge, between external clients and your services (north–south traffic). Typical responsibilities:

- Routing (`/v1/orders/*` → orders service), TLS termination, request and response transformation.
- **Authentication** (validate tokens) and coarse authorisation.
- **Rate limiting**, quotas, API keys and usage metering.
- Caching, compression, request size limits and bot protection.
- Sometimes aggregation, a backend-for-frontend that composes several calls.

Keep **business logic out of the gateway**. When teams start adding domain rules there, it becomes a shared bottleneck that every release depends on.

## Service mesh: the internal network

A **service mesh** (Istio, Linkerd, Consul Connect) handles service-to-service traffic (east–west). A **sidecar proxy** (often Envoy) runs next to each instance, or the mesh uses a per-node or kernel-level data plane, and all traffic passes through it. A **control plane** pushes configuration to the proxies.

What it gives you without code changes:

- **mTLS everywhere**, with automatic certificate rotation and service identity, which is the basis for zero-trust authorisation between services.
- Uniform **retries, timeouts, circuit breaking** and outlier ejection.
- **Traffic shifting** for canaries (send 5% to v2) and mirroring.
- Golden-signal **metrics and trace spans** for every hop.

What it costs: extra latency per hop (often under a millisecond with modern proxies, but it adds up over deep call chains), memory per sidecar, and a complex control plane that becomes critical infrastructure. Debugging moves into proxy configuration. For a handful of services, client libraries or plain Kubernetes services are often enough.

## Worked example

A company running 120 services on Kubernetes across three zones:

- **Edge**: a managed API gateway validates JWTs, applies per-customer rate limits and routes to 15 public-facing services.
- **Internal**: Kubernetes DNS provides discovery; a mesh provides mTLS with per-service identities, policy ("only `checkout` may call `payments`"), zone-aware routing that keeps traffic in-zone to cut cross-zone data-transfer costs, and 2-attempt retries only on idempotent methods.
- **Canary**: deploy `payments v2` to 5% of traffic via the mesh, compare error rate and p99 with v1 for 30 minutes, then promote.
- **Gotcha**: retries configured both in the mesh and in application clients multiplied load during an incident. The fix was to choose one layer to own retries.

## What interviewers probe

- **Mid level:** how a service finds another, and what a load balancer and health checks do.
- **Senior:** client-side vs server-side discovery, what belongs in the gateway vs the services, and mTLS and canaries through a mesh.
- **Staff:** platform decisions (when a mesh is worth its cost, standardising cross-cutting concerns), multi-cluster and multi-region discovery, failure modes of the control plane, and ownership of shared infrastructure.
