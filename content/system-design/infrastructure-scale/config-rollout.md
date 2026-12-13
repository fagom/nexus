## Requirements

"Design a system that pushes configuration and feature flags to every server." It sounds like a key–value store. It is really a question about **how one person's edit can take down a company**, and how to stop that.

**Functional:** engineers author configs; values reach services, web servers and mobile apps; flags can target a percentage, a region, a user group; history and instant rollback.

**Non-functional:** propagation in seconds; hundreds of thousands of hosts; reading a flag must cost microseconds; services keep running if the config system is down; bad changes are caught before they reach everyone.

## Numbers

500,000 hosts, 5,000 config files changed a day, average 10 KB. One change to a fleet-wide file is 5 GB of egress if every host pulls it from one place, so distribution must be a tree. Flag checks happen on every request, possibly billions per second across the fleet, so evaluation must be local: **never a network call per check**.

## Architecture

1. **Source of truth:** configs live in version control, written as code that compiles to typed JSON or protobuf. Review, history and blame come free.
2. **Validation:** schema checks and invariant tests run before a change can land ("timeout must be less than the caller's deadline").
3. **Canary:** apply to a small set of real servers and compare health.
4. **Distribution:** a coordination service holds the latest version; regional observers fan out; a proxy on every host subscribes and writes to local disk.
5. **Read:** the application reads from memory, fed by the local file.

## API

```
propose(change) → validation + review        promote(version, stage)
rollback(version)                            subscribe(paths, last_version) → stream
client: flag.enabled("new_checkout", ctx)    cfg.get("search.timeout_ms")
```

## Deep dive 1: push, pull and the distribution tree

Polling 500k hosts wastes requests and adds delay. A pure push from one server cannot hold that many connections. Use a **tree**: the store replicates to a layer of observers in each cluster; each host's proxy holds one long-lived watch to an observer.

- Send **deltas** and a version number; a reconnecting proxy says what it has.
- Large blobs (models, big lists) travel by peer-to-peer download, with only a pointer in the config.
- Jitter reconnects. After an observer restarts, thousands of proxies return at once.

## Deep dive 2: safety

This is where the marks are. A configuration change is a production deploy that skips your build pipeline.

- **Types and validators** reject nonsense at review time.
- **Staged rollout:** one host, one cluster, one region, everywhere, with an automatic health comparison and soak time at each stage.
- **Health signals** must include crashes, error rate and latency of the service *and its dependencies*.
- **Automatic revert** on regression.
- **Break-glass** fast path for emergencies, logged and limited.

Meta's paper on its configuration tooling reports that a noticeable share of serious incidents came from configuration changes, which is why canarying configs is built in rather than left to authors.

## Deep dive 3: surviving the config system

The config system must be a **soft** dependency at runtime.

- The host proxy persists the last good value to disk; an application that restarts with the service down reads it.
- Ship compiled-in defaults for first boot.
- A parse error keeps the previous value and raises an alarm; it never crashes the process.
- Control plane and data plane are separate: losing authoring stops changes, not serving.

Beware circular dependencies: the config system must not need config from itself to start, and its recovery tools must work when it is broken.

## Deep dive 4: feature flags

A flag is evaluated locally from rules:

```
if user in allowlist: on
elif region in ["eu"]: off
else: hash(flag_name + user_id) % 10000 < rollout_bp
```

Hashing flag name and user together gives a stable assignment and independent samples across flags. Record exposures asynchronously so experiments can use them.

Flags decay into debt: give each an owner and expiry, and fail a build that references a dead one. Combinations of flags are untested states; keep them few.

## Failure modes

| Failure | Effect | Defence |
|---|---|---|
| Bad value | fleet-wide crash | validators, canary, auto-revert |
| Valid but harmful value | slow degradation | longer soak, dependency metrics |
| Distribution stalls | hosts on old versions | monitor version skew |
| Store outage | no new changes | cached values keep serving |
| Reconnect storm | observers overload | jitter, backoff |
| Two related changes | inconsistent state | deploy them as one version |

## Rollout, operations and cost

Measure time to 99% of hosts, version skew, changes per day, revert rate and incidents caused by config. The last is the number that justifies the friction you add.

Cost is modest; the real trade is speed against safety. Offer risk tiers: a UI string ships in minutes, a routing table crawls through stages over hours.

## In production

Meta's *Holistic Configuration Management at Facebook* (SOSP 2015) describes config-as-code, compile-time validators, an automated canary service, a ZooKeeper-derived distribution tree with a per-server proxy, and the Gatekeeper gating tool.

## Debugging an incident caused by configuration

The first question in most outages is what changed. Keep one timeline of configuration, flag and code changes with author, scope and time, and show it next to service graphs. Automatic rollback needs a signal tied to the change, so roll out to a small cohort and compare it with an unchanged one rather than watching global averages. Have a way to revert that does not depend on the system that may be broken, including a locally cached last good version on every host.

## Follow-up questions

**A change passes canary and still breaks everything. How?** The canary did not exercise the path (rare request type), the damage was slow (memory leak), or it only appears at scale (a new hot dependency). Add traffic-representative canaries, longer soaks and a large-scale stage.

**Do all servers need the change at the same instant?** No, and you cannot have it. Make both old and new values safe to run together.

**How do you roll back when the broken config prevents hosts from fetching the rollback?** The fetching path must not depend on the configs it delivers; keep an out-of-band channel.

**Who is allowed to change what?** Ownership per path, mandatory review, and two-person approval for high-risk paths.


## A change, end to end

An engineer lowers a timeout from 800 ms to 200 ms.

1. The change is a diff to a typed file. A validator checks it against the caller's deadline and the dependency's recorded p99; suppose it passes.
2. A reviewer who owns the path approves it.
3. The canary service applies it on twenty servers in one cluster and watches errors, latency, crashes and the dependency's request rate for several minutes.
4. It lands in version control; the distribution tree carries it first to one cluster, then one region, then everywhere.
5. At stage two, timeouts climb in a region where the dependency is slower. The health gate trips, the previous version is re-applied, and the author gets the graph that caused it.

Without stages, step 5 would have been a global incident with retries making it worse.

## Modelling config data

| Kind | Example | Rollout |
|---|---|---|
| Feature flag | enable new checkout | percentage, by user |
| Operational knob | pool size, timeout | staged by cluster |
| Routing and capacity | traffic weights | slow, with invariant checks |
| Access lists | blocked addresses | fast path, narrow blast radius |
| Large artefacts | ranking model | peer-to-peer, pointer in config |

Each deserves its own speed limit. One pipeline with one speed will either be too slow for abuse blocking or too fast for routing tables.

## Consistency

Hosts receive a change at different moments, so for some seconds two behaviours coexist. Design for it:

- If two settings must change together, ship them in one versioned bundle.
- If a client and server must agree on a new format, roll out "accept new" everywhere before "send new" anywhere.
- Expose the applied version from every process so you can answer "who is still on the old one?".

## Securing the pipeline

Whoever can change config can change behaviour in production, so treat it as production access: per-path ownership, mandatory review, signed versions verified by the host proxy, and an audit log. Secrets do not belong here; put a reference to a secrets manager instead.

## Sizing the tree

With 500,000 proxies and observers able to hold about 10,000 watches, you need around 50 observers plus headroom, spread per cluster so a failure affects few hosts. Each proxy subscribes only to the paths its services use; broadcasting everything to everyone is the usual way these systems fall over as config grows.


## Interview pacing

Spend the first five minutes on scale and latency (hosts, change rate, how fast a change must arrive, what a flag check may cost). Draw authoring, distribution and reading as three separate planes. Then go straight to safety: it is where the interviewer wants to spend time. Finish with the failure of your own system. Candidates who design only the delivery tree describe a very fast way to break everything.
