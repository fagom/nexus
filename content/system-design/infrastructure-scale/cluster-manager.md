## Requirements

"Design Borg" or "how would you schedule containers across 10,000 machines?" This is the platform under every other system.

**Functional:** users declare jobs (image, replicas, CPU, memory, constraints); the system places tasks, restarts failures, rolls out updates and exposes status.

**Non-functional:** tens of thousands of machines per cell; thousands of task starts a second; high utilisation; running tasks must keep running if the control plane is down.

## Numbers

10,000 machines of 64 cores and 256 GB = 640k cores. Moving average utilisation from 30% to 60% is worth thousands of machines; that, more than convenience, is why these systems exist.

## Declarative control

Users state desired state; controllers repeatedly compare it with observed state and act.

```
desired: web, 100 replicas, 2 CPU, 4 GB, spread across 3 zones
observed: 97 running   →  create 3
```

Level-triggered loops are robust: a missed event is corrected on the next pass. Say this explicitly; it is the central idea.

## Architecture

- **API server** in front of a consensus-replicated store.
- **Controllers** for replicas, rollouts, node health.
- **Scheduler** assigns pending tasks to machines.
- **Node agent** on each machine starts containers, enforces limits, reports health.

## Deep dive 1: scheduling

Two phases per pending task:

1. **Feasibility:** filter machines with enough free resources that satisfy constraints (zone, hardware, anti-affinity).
2. **Scoring:** rank the feasible ones.

Scoring policy matters. *Spread* leaves headroom and survives failures; *bin-pack* keeps large holes for large tasks and lets machines be turned off. Real schedulers use a hybrid that minimises stranded resources (CPU left with no memory beside it).

To scale: cache scores until a machine changes, evaluate one representative of identical tasks (**equivalence classes**), and stop after sampling enough feasible machines rather than checking all. All three appear in Google's Borg paper.

## Deep dive 2: priority, quota and preemption

Mix latency-sensitive services with batch on the same machines.

- **Priority classes:** production above batch above best-effort.
- **Quota** decides what may be submitted at all; priority decides who wins on a full machine.
- **Preemption:** a high-priority task may evict lower ones, which are rescheduled.
- **Reclamation:** tasks rarely use what they request. Estimate real usage and lend the slack to batch work, which can be evicted if the owner needs it back.

Reclamation is where much of the utilisation gain comes from, and compressible resources (CPU can be throttled) must be treated differently from incompressible ones (memory can only be taken by killing).

## Deep dive 3: failure handling

A silent node may be dead or merely partitioned. Wait out a grace period, then reschedule, **but rate-limit**: if a whole rack or zone disappears, replacing everything at once can overload the rest, and a control-plane bug could "replace" the whole fleet. Stop automatic action when too much looks unhealthy.

Disruption budgets ("at most 10% of replicas down") constrain both rollouts and maintenance.

Node agents keep running tasks when they cannot reach the control plane. Data plane independence is non-negotiable.

## Deep dive 4: scaling the control plane

- The store is the bottleneck: watch streams instead of polling, and keep heartbeats cheap and separate from large objects.
- Run scheduling optimistically in parallel: several schedulers work on a snapshot and the store rejects conflicting assignments.
- Limit cell size and run many **cells**. A bad control-plane change then harms one.

## Failure modes

| Failure | Effect | Defence |
|---|---|---|
| Scheduler down | pending tasks wait | standby takes over; running tasks unaffected |
| Store lost quorum | no changes | restore; agents keep serving |
| Node partition | possible duplicates | fencing for stateful tasks |
| Crash loop | churn | exponential backoff |
| Noisy neighbour | tail latency | isolation, CPU pinning for critical tasks |
| Bad rollout | outage | health-gated rolling update, auto rollback |

## Rollout, operations and cost

Watch scheduling latency, pending tasks by reason, utilisation against allocation, evictions and API latency. "Why is my task pending?" is the top user question, so record the filter that rejected each machine.

Cost levers: right-size requests automatically, oversubscribe with care, turn off empty machines, use spot capacity for retryable work.

## In production

Google's *Large-scale cluster management at Google with Borg* (EuroSys 2015) covers cells, priority and quota, preemption, resource reclamation, scoring, equivalence classes and a median cell of about ten thousand machines. Kubernetes is the open-source descendant of these ideas.

## Debugging a pod that will not run

A pending task should carry the reason: not enough CPU or memory on any node, affinity rules that cannot be met, a taint, a missing volume or an image that fails to pull. A crash loop is different and needs the previous container's logs and exit reason, since an out-of-memory kill looks like a random restart. Reconciliation loops fail quietly when a controller falls behind, so measure the time from desired state changing to actual state matching.

## Upgrading the control plane

Upgrade it without touching running workloads, one component at a time within supported version skew, with a backup of the state store taken and restore rehearsed. Drain nodes gradually while respecting disruption budgets, and start with a small non-critical cluster. Splitting one giant cluster into several limits how much a bad controller or a mistaken delete can destroy. That is usually the better answer to scale than a bigger control plane.

## Harder follow-ups, answered

**The state store is unavailable.** Running workloads continue; scheduling and healing pause until it returns.

## The two-minute answer

"Desired state lives in a consistent store; controllers reconcile reality towards it, a scheduler places tasks by resources and constraints, and agents run them and report health."

## Follow-up questions

**Stateful services?** Stable identity, persistent volumes and ordered updates; the application handles replication.

**Gang scheduling for training jobs?** All tasks or none, or partial placements deadlock holding resources.

**How do you upgrade the node agent everywhere?** Like any risky rollout: canary cells first, and the agent must adopt already-running containers on restart.

**Multi-region?** Keep each cell independent and add a thin layer that distributes replicas across cells; never one global control plane.


## A deployment, end to end

A user changes the image of a 100-replica service.

1. The API server validates the spec, checks quota and stores the new desired state.
2. The rollout controller creates new replicas in small batches, respecting "no more than 5 unavailable, no more than 10 extra".
3. The scheduler places each pending task: filter, score, bind.
4. The node agent pulls the image, starts the container and reports readiness only when health checks pass.
5. The load balancer adds ready replicas and drains old ones; the controller removes them.
6. If new replicas fail to become ready, the rollout stops and can be reversed.

Image distribution is often the slowest step: 100 machines pulling a multi-gigabyte image can saturate the registry. Cache layers per rack and prefer small images.

## Isolation on a shared machine

- **CPU** is compressible: a greedy task is throttled. Latency-critical tasks may get dedicated cores.
- **Memory** is not: exceeding a limit kills the task, and under node pressure the lowest priority goes first.
- **Disk, network and cache** need their own limits, or one batch job ruins a neighbour's p99 while its CPU graph looks fine.

The distinction between *request* (what the scheduler reserves) and *limit* (what the kernel enforces) is what makes oversubscription possible.

## Why the store is the bottleneck

Every node heartbeats, every controller watches, every change is a consensus write. At 10,000 nodes with 10-second heartbeats that is a thousand writes a second before any work happens. So heartbeats go to tiny dedicated records, clients watch for changes rather than list, and lists are paginated and served from caches. A controller that lists everything in a loop can take down the control plane; rate-limit API clients by priority.

## Autoscaling

- **Horizontal:** add replicas when utilisation or queue depth rises.
- **Vertical:** adjust requests from observed usage.
- **Cluster:** add machines when tasks are pending, remove when empty.

These interact: scale on a signal that reflects user load, set cooldowns, and keep headroom for the minutes a new machine takes to arrive.


## Placement constraints you should name

- **Spread:** across zones and racks, so one failure takes a bounded fraction of replicas.
- **Anti-affinity:** two replicas of a database never share a host.
- **Affinity:** a cache beside its client when latency demands it.
- **Taints and tolerations:** keep ordinary work off special hardware such as GPUs.

Hard constraints filter; soft ones only score. Too many hard constraints leave tasks pending forever, so surface which one blocked placement.

## Trade-off to volunteer

A monolithic scheduler sees everything and makes good decisions, but slows down as the cell grows. Several optimistic schedulers over shared state are faster and can specialise (services versus batch), at the cost of conflicts to retry. A two-level design that offers resources to frameworks is flexible but hides the global picture, which hurts packing and preemption. Pick the first until measurements say otherwise.

## Security boundary

Containers share a kernel. For mutually untrusted tenants, use microVMs or separate machines, restrict what a task may call on the node, and give each workload its own identity with short-lived credentials rather than secrets baked into images.
