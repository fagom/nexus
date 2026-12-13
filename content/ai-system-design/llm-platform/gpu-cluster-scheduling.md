## Questions to ask first

How many accelerators and of which types, what job sizes and durations, who shares the cluster, and can jobs be preempted safely?

## Requirements

"You own 10,000 GPUs shared by research, training and serving teams. Design the scheduler." A cluster manager with two complications: jobs need **all** their GPUs at once, and **where** they land changes their speed.

**Functional:** submit jobs with GPU count and type; queues and quotas per team; priorities; preemption; resume.

**Non-functional:** high utilisation; fairness; predictable start for urgent work; fault handling.

## Numbers

10,000 GPUs at roughly $2 an hour is about $175M a year. Raising utilisation from 60% to 75% is worth tens of millions. That is the business case.

## Gang scheduling

A 512-GPU job with 500 GPUs cannot run at all. Allocate **all or nothing**, or partial allocations deadlock each other. The consequence is a tension: holding GPUs free to assemble a large job wastes them; filling them with small jobs starves the large one.

**Backfill** resolves much of it: reserve a future start for the big job, and let smaller jobs run now only if they finish (or can be preempted) before then. This needs estimated durations.

## Topology

GPUs within a node are connected far faster than across nodes, and nodes within a rack or pod faster than across the data centre. A job spread badly can run much slower.

- Prefer whole nodes and nodes under the same switch.
- Treat fragmentation as a first-class metric: 100 free GPUs scattered one per node cannot host a tightly coupled job.
- **Defragment** by migrating or preempting small jobs, which requires checkpointing.

## Quotas and fairness

Each team gets guaranteed capacity and may **borrow** idle capacity. Borrowed GPUs are reclaimed by preempting. Within a queue, order by priority then fair share, with ageing so nobody waits forever. Show each team its usage and its wait time.

## Preemption that does not waste work

Preemption is only acceptable if jobs checkpoint: signal, allow a grace period to save, then stop. Prefer victims that lost least since their last checkpoint and are cheap to restart. Make checkpointing a platform feature rather than each team's code.

## Mixing serving and training

Serving needs guaranteed, low-latency capacity and follows a daily curve. Training and batch can use the trough but must give it back quickly. Keep a protected serving pool plus an elastic portion that training borrows and is preempted from.

## API and data model

```
job{id, team, priority, gpus, type, topology_hint, est_duration, checkpoint_uri, state}
queue{team, guaranteed, max_borrow}
node{id, gpus[], rack, switch, health}
```

## Architecture

API and state store → admission (quota) → scheduler (gang, topology, backfill) → node agents → health monitor that drains bad hardware and notifies affected jobs.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Bad GPU | jobs crash repeatedly | burn-in tests, automatic drain |
| Large job starved | missed deadlines | reservations and backfill |
| Fragmentation | idle GPUs, waiting jobs | pack, defragment |
| Quota hoarding | idle reserved capacity | borrowing with preemption |
| Scheduler down | no new starts | running jobs unaffected |

Also detect **idle allocations**: a job holding GPUs while doing nothing should be flagged and reclaimed by policy.

## Rollout, operations and cost

Simulate scheduler policy changes against a recorded trace of submissions before deploying. Track utilisation (actual, not allocated), queue wait by class, preemption waste and fragmentation. Cost levers: utilisation, right GPU type per job, and turning low-priority work into trough filler.

## Interview pacing

Gang scheduling and the deadlock first, then topology, then quotas with borrowing, then preemption and checkpoints. Mention what you would measure to call it successful.

## Going deeper: priorities that survive politics

Every team believes its job is urgent. Make priority cost something: higher classes draw down a budget, or are limited to a share of the team's guaranteed quota. Publish a dashboard of who preempted whom. Reserve a small slice for true emergencies with an owner who must approve it.

## Health and burn-in

New and repaired nodes run stress tests before joining: memory, compute correctness and interconnect bandwidth. In production, record every job failure with the nodes involved; a node present in several unrelated failures is quarantined automatically. This simple correlation recovers more useful GPU time than most scheduler cleverness.

## Measuring success

Report three numbers weekly: share of GPU-hours doing useful work (from device counters, not allocation), median and tail queue wait by job size, and GPU-hours lost to failures and preemption. A policy change should state which of the three it expects to move.

## Debugging "my job is stuck"

The most frequent ticket in a shared cluster is a pending job. The scheduler should answer why in plain words: quota exhausted, not enough free accelerators of the requested type, free capacity exists but is fragmented across hosts so no suitable block is available, or waiting behind a higher priority gang. Storing the last rejection reason per job and showing it saves hours of support and reduces the habit of requesting more than needed to jump the queue.

Fragmentation deserves its own metric: how many free accelerators exist and how large the largest contiguous block is. A cluster can be 20% idle and unable to start any large job. Pack small jobs tightly, reserve some topology blocks for large ones, and defragment by migrating or checkpointing small preemptible jobs when a large one is waiting.

## Reservations and backfill

Gang scheduling creates a dilemma: a large job waits for many devices to be free at once, while small jobs keep taking each one as it appears, and the large one starves. Reserve devices as they free up for the waiting job, and backfill the reserved devices with short jobs that are guaranteed to finish before the last needed device is expected. That requires job duration estimates and an enforced time limit, which is a good argument for making users declare one.

## Utilisation honestly measured

"Allocated" is not "used". A job holding sixty-four accelerators while loading data, stopped in a debugger, or using a fraction of each one looks fine in the allocation chart. Report device activity and memory use per job and per team, reclaim interactive sessions idle beyond a limit, and show each team its own waste. Visibility usually improves utilisation more than a cleverer algorithm.

## Failure handling

Detect unhealthy hardware from error counters, thermal throttling and failed collectives, cordon the node automatically, and reschedule affected jobs from their last checkpoint. A node that fails jobs repeatedly but passes its health check needs a quarantine rule based on job outcomes. Keep a small pool of spares for large jobs, since waiting for repair stalls thousands of devices.

## Policy is the hard part

Quotas, borrowing and preemption are agreements between teams expressed in code. Guarantee each team a share, let idle share be borrowed, and preempt borrowers when the owner returns, with a checkpoint grace period. Publish the rules. Any team that needs guaranteed capacity for a launch should be able to reserve it in advance, and the cost of an unused reservation should be visible to whoever made it. When asked to design this, spend some of your time on who decides priorities, because an algorithm cannot.

## Arguing the alternative

A separate static cluster per team is simple, predictable and wasteful. A single shared pool is efficient and creates contention and politics. Most organisations end up with shared pools plus guarantees. State the utilisation you expect to gain and the operational cost of getting it.

## Harder follow-ups, answered

**A research team needs 2,000 devices next month. How do you plan it?** A reservation with a start date, drained gradually by not scheduling long jobs that would still be running then, with backfill of short ones. Publish what other teams lose during the window and get an owner to agree to it.

**Utilisation is 45%. Where do you look first?** Split it into unallocated, allocated but idle, and busy but waiting on data. The first is scheduling or demand, the second is user behaviour and reclaim policy, the third is the storage and input pipeline. The fix differs for each, so measure before changing the scheduler.

**Should inference share the training cluster?** It can absorb quiet periods if it can be preempted quickly and training can give devices back. Latency-sensitive serving needs guaranteed capacity; batch inference is the natural filler.

## The two-minute answer

"Jobs ask for a gang of accelerators with a topology and a duration. The scheduler places all or nothing, packs by rack and switch, gives each team a guaranteed quota, lends idle share and preempts borrowers with time to checkpoint. It reserves for large jobs and backfills short ones so big jobs do not starve. Health checks cordon bad hardware and jobs resume from checkpoints. I report allocation and real device activity per team, explain why any job is pending, and keep spares for large runs. The policy is agreed by people and encoded by the scheduler, so I would ask who arbitrates priorities before designing it."

## Follow-up questions

**Why not one queue with first-come-first-served?** A large job at the head blocks everything; without it, large jobs never run.

**Fractional GPUs?** Useful for small inference and notebooks via partitioning or time sharing; isolation and memory limits matter.

**Multiple data centres?** Place whole jobs in one; data locality decides which.
