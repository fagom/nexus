## 1
### Start by breaking things on paper

Draw the simplest possible web app:

```
users ──▶ one server ──▶ one database
```

Now go along the line and, at each box, ask one question: **"If this stopped working right now, what would users see?"**

- The server's power supply fails. **The site is down.**
- The database's disk fails. **The site is down.**
- The building they are both in loses power. **The site is down.**

Every one of those is a **single point of failure**: one thing whose failure alone stops everything. The entire subject of redundancy is finding these and making sure there are two.

### "How often does that really happen?"

Less often than you fear and more often than you would like. It helps to know what the availability numbers mean in ordinary time:

| Availability | Downtime a year | Downtime a month |
|---|---|---|
| 99% ("two nines") | 3.7 days | 7 hours |
| 99.9% ("three nines") | 8.8 hours | 43 minutes |
| 99.99% ("four nines") | 53 minutes | 4 minutes |
| 99.999% ("five nines") | 5 minutes | 26 seconds |

Read the four nines row and think about it as a person. **Four minutes a month is less time than it takes to wake up, find a laptop and log in.** So at that level, recovery has to be automatic.

### Where to put the second one

Buying a second server is the obvious move. *Where you put it* is the less obvious one, because two machines protect you only against failures they do not share.

- Two servers in the same rack share a power strip and a switch.
- Two racks in the same building share a roof, cooling and a fire alarm.
- **Two buildings, a few kilometres apart, with separate power and network** share very little.

Cloud providers sell that last option as an **availability zone**: a data centre, or a few, with independent power and networking, linked to its neighbours by fast fibre, typically 1 or 2 ms apart. A **region**, such as Mumbai, contains several zones, usually three.

### The basic shape

So the standard starting design for a serious service is this:

```
                 load balancer
              ┌────────┼────────┐
           zone A    zone B    zone C
           api ×3    api ×3    api ×3
```

Nine identical, stateless API servers, three in each of three zones, behind a load balancer that spans them. (Cloud load balancers are themselves spread over zones, or we would have created a new single point of failure.)

Now repeat the exercise:

- One server dies. **Eight carry on.**
- A bad switch takes out a rack. Others carry on.
- **A whole data centre loses power. Six servers in two other zones carry on.**

### The arithmetic of having two

The reason this works so well is that independent failures multiply. If one server is down 1% of the time, then two independent servers are both down 1% *of* 1% of the time, which is 0.01%. Two nines became four.

The important word is **independent**, and it is where real systems disappoint. A bad deploy goes to all nine servers at once. An expired certificate expires everywhere at the same second. **Redundancy protects against things breaking. It does not protect against things being wrong.** For those you need gradual rollouts, good alerts and the ability to roll back.

### Reading the diagram

Users, one regional load balancer and three zones, each with three API servers. There is no database in the picture yet, which should bother you slightly. It arrives in step 3, and it is the hard part.

### What an interviewer will push on

*"Why three zones and not two?"* Two reasons. With two, losing one means the survivor must carry 100%, so you must run both at under 50% and pay double. With three, the survivors carry 150% of normal each, so you can run at about 60%. And systems that decide by majority vote need a third place to break ties.

> **New words**
> - **Single point of failure:** a component whose failure alone makes the system unavailable.
> - **Redundancy:** running more than one of something so that one can fail.
> - **Availability zone:** an isolated location within a cloud region, with its own power and networking.
> - **Availability:** the share of time a system is working.

### Check yourself

**1. You run four app servers, all in one zone, with one database in the same zone. Name the single point of failure that four servers do not fix.**
Two: the zone, and the database.

**2. How much downtime a month does 99.9% allow?**
About 43 minutes.

## 2
### 11:42 am, zone A goes dark

A contractor cuts through something they should not have. **Every machine in zone A is gone**, including three of our nine API servers. Nobody has been paged yet. Let us watch what the system does on its own.

### The first ten seconds

The load balancer checks each server every few seconds by calling a small endpoint, a **health check**:

```python
@app.get("/healthz")
def healthz():
    return {"ok": True}
```

| Time | Event |
|---|---|
| 11:42:00 | Zone A loses power. A third of requests start failing |
| 11:42:03 | Health checks to a1, a2, a3 time out. First failure |
| 11:42:06 | Second failure |
| 11:42:09 | **Third failure. All three are marked unhealthy and removed** |
| 11:42:10 | All traffic is going to zones B and C |

For about ten seconds, some users saw errors. Then they stopped. **No human did anything.** That is failover for a stateless tier, and it is almost boring.

The settings are a trade-off. Check every second and remove after one failure, and a brief hiccup ejects healthy servers. Check every 30 seconds, and users see errors for a minute and a half.

### The next ten seconds: the part that goes wrong

Now do the capacity arithmetic, because this is where designs that look redundant turn out not to be.

Suppose lunchtime traffic is 9,000 requests a second and each server can handle 1,300.

- **Before:** 9 servers × 1,000 each. Each at 77% of capacity.
- **After:** 6 servers must take the same 9,000. **1,500 each, against a capacity of 1,300.**

All six are now overloaded. Responses slow down. **Their health checks start timing out, so the load balancer removes one of them.** Now five servers get 1,800 each. They fail faster. Within two minutes, all of them are out.

We had three zones, lost one and **went down completely.** This is a cascading failure, and it is the most important idea in the step: **redundancy without spare capacity is a delayed outage.**

### So plan for N minus one

The rule follows directly. With three zones, **the two survivors must be able to carry everything.** Each normally takes a third and must be able to take a half. So in normal operation, run at no more than about **two thirds of capacity, and 60% with some margin.**

| Normal utilisation | After losing 1 of 3 zones | Outcome |
|---|---|---|
| 50% | 75% | Comfortable |
| 60% | 90% | Survives |
| 70% | 105% | **Overloaded** |
| 80% | 120% | **Cascading failure** |

"But then we're paying for machines that sit 40% idle." Yes. **That idle capacity is the product you are buying.** It is a fire extinguisher.

Autoscaling helps and is not a substitute, because new servers take minutes to arrive and the cascade takes seconds. And in a real zone outage, every other company is asking the same cloud for machines at the same moment.

### A trap in the health check

One more way this goes wrong. It is tempting to make the health check thorough:

```python
def healthz():
    db.execute("SELECT 1")     # careful
    return {"ok": True}
```

Now imagine the database is slow for 20 seconds. **All nine servers fail their health check at once, and the load balancer removes all nine.** A brief database problem has become a total outage, including for pages that never touch the database.

The guideline: **a load balancer's health check should test whether *this server* is broken.** Problems with shared dependencies call for alerts and graceful degradation, since removing servers cannot fix them.

### Reading the diagram

Zone A is dark, and its arrow from the load balancer is gone. The arrows to B and C remain and are now carrying more. When you look at this picture, the question to ask is a number: what percentage are B and C running at now?

### What an interviewer will push on

*"You're multi-AZ and a zone failure still took you down. Give me three reasons."* Insufficient headroom on the survivors. A hidden single-zone dependency, such as a cache, a NAT gateway or a cron box that lived in zone A. A database that did not fail over, or health checks that removed healthy servers because a dependency was slow.

> **New words**
> - **Health check:** a periodic request a load balancer makes to decide whether a server should receive traffic.
> - **Cascading failure:** a failure that shifts load onto other components and causes them to fail in turn.
> - **Headroom:** capacity kept spare to absorb spikes or failures.

### Check yourself

**1. Ten servers each run at 85%. Two fail at once. What happens to the other eight?**
The same load over eight servers is about 106% each. They are overloaded and are likely to fail in turn.

**2. Why is it risky for a health check to query the shared database?**
If the database has a problem, every server reports unhealthy at the same time and the load balancer can remove all of them.

## 3
### The box we left out

The API tier survived beautifully because of one property: **the servers are interchangeable.** Any of them can answer any request, because none holds anything of value.

Now add the database to the picture and that property is gone. **It holds the only copy of every order your company has ever taken.** If it was in zone A, then at 11:42 it went dark with the rest of the zone, and your six surviving API servers are healthy and useless.

"Run three of them" is right, and raises a question the API tier never had: **how do the three come to have the same data?**

### One writer, streaming to the others

This is replication, from the data module, applied to the problem of surviving a zone:

```
zone A            zone B            zone C
┌─────────┐       ┌─────────┐       ┌─────────┐
│ primary │──────▶│ standby │──────▶│ replica │
└─────────┘ sync  └─────────┘ async └─────────┘
  all writes      ready to          cheap extra
                  take over         copy, reads
```

- The **primary** takes all writes.
- The **synchronous standby** in zone B receives each change and confirms it **before the primary tells the application "committed".**
- The **asynchronous replica** in zone C receives changes a moment later.

### Why one of each?

Because they answer different questions. Take one order, placed at 11:41:59, one second before the power cut.

**With only an asynchronous copy:**

1. Primary commits the order and replies "done". The customer sees a confirmation
2. The change is queued to be sent to zone C
3. **11:42:00, zone A loses power.** The change never left
4. We promote the copy in zone C. **The order does not exist**

A customer has a confirmation email for an order nobody will ever cook or ship.

**With a synchronous standby:**

1. Primary writes the order and sends it to zone B
2. **Zone B confirms it has it.** About 2 ms
3. Primary replies "done"
4. 11:42:00, zone A loses power
5. We promote zone B. **The order is there**

So the synchronous standby buys a specific, valuable sentence: **no write that we confirmed to a customer can be lost by losing one zone.** The price is about 2 ms added to each write, because zones are close.

The asynchronous replica costs nothing on the write path. It serves reads, and it is a third copy for the day you lose two things.

### "Make both synchronous"

Then every write waits for both, and **a problem in either B or C stops all writes.** A common middle path is to wait for any one of the two, which keeps the guarantee and tolerates either being slow. That is the quorum idea from the consensus lesson.

### The rest of the single points of failure

With the database handled, go around the architecture once more and ask the step 1 question about the quieter boxes. These are the ones that embarrass people:

| Component | Often forgotten because | Fix |
|---|---|---|
| Redis for sessions | "It's just a cache" | A replica in another zone |
| The queue | It was set up in an afternoon | A managed, multi-zone queue |
| The cron server | Nobody thinks of it as serving users | Scheduled jobs on the fleet, with a lock |
| NAT gateway | It is plumbing | One per zone |
| Object storage | | Usually multi-zone already |
| A third-party payment API | It is not ours | Timeouts, a queue for retries, perhaps a second provider |

### A replica is not a backup

Said once more, because it matters so much here. If a migration script deletes the `orders` table at 3 pm, **both standbys will have faithfully deleted it by 3:00:01.** Redundancy handles machines failing. Point-in-time backups, restored regularly as a test, handle mistakes.

### Reading the diagram

Each zone now has a database box: primary in A, sync standby in B, async replica in C. The arrow from A to B is labelled sync. That one word is the difference between losing no orders and losing some.

### What an interviewer will push on

*"Would you put the synchronous standby in another region, for even more safety?"* Usually not: every write would wait for an inter-region round trip, often 60 to 200 ms. Keep synchronous replication across zones and add an asynchronous copy in another region for disaster recovery, accepting that a full region loss may lose a few seconds of writes.

> **New words**
> - **Primary:** the database instance that accepts writes.
> - **Standby:** a copy kept ready to become the primary.
> - **Synchronous / asynchronous replication:** the primary waits for the copy to confirm before acknowledging a write / it does not wait.

### Check yourself

**1. The primary's zone fails. You have one asynchronous replica that was 3 seconds behind. What do you lose?**
About 3 seconds of writes that had been confirmed to clients.

**2. An engineer runs `DELETE FROM users` without a WHERE clause. Which saves you: the synchronous standby or a backup?**
The backup. The standby applied the delete too.

## 4
### The five minutes that matter

Zone A is gone and the primary with it. The standby in zone B has every confirmed order and is sitting there as a read-only copy. **Every write in the company is failing.** Getting from here to working again is called failover, and it is five steps in a specific order.

### Step 1: detect

Something notices that the primary is not answering. How long to wait before believing it?

- **Too eager**, say 3 seconds: a long garbage collection pause or a network blip triggers a failover you did not need, which is itself a disruption.
- **Too patient**, say 5 minutes: you are down for 5 minutes before you even start.

Somewhere around 15 to 30 seconds of consecutive failures is common.

### Step 2: confirm

"I can't reach the primary" and "the primary is dead" are different statements. **The broken thing might be me.** So ask from more than one place: monitors in zones B and C both failing to reach it, ideally with a majority agreeing, is much stronger evidence than one.

### Step 3: fence

This is the step that people who have not done it leave out, and the one that interviewers listen for.

Before promoting anybody, **make certain the old primary cannot accept another write.** See what happens without it:

1. The primary was not dead. Zone A had a network fault, and the machine is fine
2. We promote the standby in B. It starts taking orders
3. **The network fault clears.** The old primary rejoins, believing it is in charge
4. App servers with old connections send it orders. It accepts them
5. **We now have two databases, each with orders the other has never seen**, both issuing order number 88,213

This is **split brain.** An outage costs you minutes. Split brain costs you days of reconciling data by hand, and some of it may be unrecoverable.

Fencing closes the door first: power off the old machine through the cloud API, detach its disk, revoke its credentials or block it at the network. The slightly brutal traditional name is STONITH, "shoot the other node in the head".

### Step 4: promote

Now, and only now, tell the standby in B that it is the primary. It finishes applying any changes it has received and starts accepting writes. Usually seconds.

### Step 5: repoint

The application must start talking to the new primary. **How it finds the database decides how long this takes.**

| The app connects to | Time to move |
|---|---|
| A hard-coded IP address | A deploy. Far too long |
| A DNS name | Seconds to minutes, depending on TTLs and caching in the client |
| **A proxy or managed endpoint that follows the primary** | **Seconds** |

The app must also drop its existing pooled connections, which are attached to a corpse, and reconnect.

### On a timeline

```
11:42:00  primary unreachable
11:42:20  failure confirmed from zones B and C
11:42:25  old primary fenced
11:42:35  standby promoted
11:42:50  apps reconnected
───────────────────────────
total: 50 seconds without writes
```

Fifty seconds is a good failover. A team doing it by hand, woken at night and reading a wiki page for the first time, might take **45 minutes.**

### What the application should do meanwhile

Those 50 seconds are part of the design too:

- **Fail fast**, with a short timeout, so threads do not pile up waiting for a dead database
- **Keep serving what you can**: product pages from cache, reads from a replica
- **Say something true**: "Checkout is briefly unavailable, please try again in a minute"
- **Make retries safe** with idempotency keys, because some writes were in flight and clients do not know whether they committed

### Who presses the button?

Automatic failover is fast and can misfire. Manual failover is careful and slow. For most teams the right answer is **a managed database that automates this**, such as RDS Multi-AZ or Cloud SQL HA, or a mature tool like Patroni for Postgres. Writing your own failover script is a classic way to build a split brain.

### Reading the diagram

The same boxes as the previous step. Narrate the five words over them, pointing as you go: detect at A, confirm from B and C, fence A, promote B, repoint the API servers to B.

### What an interviewer will push on

*"Your failover took 30 seconds but the site was down for 12 minutes. Why?"* Look after promotion: applications still holding connections to the old address, DNS cached for minutes, a connection pool that did not evict dead connections, a cold cache on the new primary or a thundering herd of retries hitting it the moment it came up.

> **New words**
> - **Failover:** switching to a standby after the active component fails.
> - **Fencing:** forcibly preventing the old primary from accepting writes.
> - **Split brain:** two nodes acting as primary at the same time, with diverging data.
> - **Promote:** make a standby the new primary.

### Check yourself

**1. Put in order: promote, detect, fence, repoint, confirm.**
Detect, confirm, fence, promote, repoint.

**2. Why fence before promoting, and not after?**
If the old primary is alive, there would be a window in which both accept writes. Fencing first guarantees there is never more than one.

## 5
### How much reliability should you buy?

Everything in this lesson can be done more. More zones, more regions, hot standbys for everything. Each step up costs real money and complexity, so there must be a way to decide when to stop. There is, and it is **two questions, asked of the business.**

### Question 1: how long can we be down?

The answer is the **RTO**, recovery time objective. It is a duration: "after a failure, we must be serving again within ___."

- An internal reporting tool: **a day.** Nobody will mind much
- A company blog: **an hour**
- An online shop: **5 minutes**
- A payments network: **seconds**

### Question 2: how much data can we lose?

The answer is the **RPO**, recovery point objective. It is also a duration, measured backwards from the failure: "after recovering, we may be missing at most the last ___ of data."

- Analytics events: **an hour.** A gap in a chart
- A blog: **a day.** Rewrite one post
- Chat messages: **a few seconds**, reluctantly
- Payments: **zero**

A picture keeps the two apart:

```
        last safe copy      failure        back up
              │                │              │
  ────────────●────────────────✕──────────────●──────▶
              └───── RPO ──────┘└──── RTO ────┘
                 data lost        time down
```

**RPO looks left, at data. RTO looks right, at time.**

### The answers choose the architecture

This is why you ask first. Each combination has a natural design and a price:

| RTO | RPO | Design | Relative cost |
|---|---|---|---|
| A day | A day | One server, **nightly backups**, a written restore procedure | 1× |
| An hour | Minutes | Backups plus continuous log shipping to another place | 1.3× |
| Minutes | Seconds | Multi-zone, **asynchronous replica**, automated failover | 2× |
| **~1 minute** | **Zero** | Multi-zone, **synchronous standby**, fenced automatic failover | 2.5× |
| Seconds, even if a region is lost | Near zero | **Multiple regions**, active in both | 5× or more, and a much harder system |

Read down the last column. **Each row costs noticeably more than the one above.** Building the bottom row for the company blog is as much a mistake as building the top row for payments.

### Different data, different answers

One product rarely has one answer. A food delivery company might decide:

- Orders and payments: RPO 0, RTO 1 minute
- Courier locations: **RPO irrelevant.** They are replaced every 5 seconds anyway
- Recommendations: RTO an hour, and hide the widget meanwhile

That last one points at something cheaper than redundancy: **graceful degradation.** For a feature users can live without, the failover plan can be "turn it off".

### Active-passive and active-active

Two terms that come up at this point:

- **Active-passive:** one side serves and the other waits to take over. Simple. The standby's capacity is idle and it is tested only when you fail over.
- **Active-active:** both serve all the time. Failover is faster, since there is nothing to start, and the standby is proven every second. The hard part is data: **if both accept writes, you need a way to handle conflicting ones.**

For the stateless tier, active-active is free and it is what our nine API servers already do. For a database it is a significant undertaking.

### An untested failover is a hypothesis

The most important operational point in the lesson. Failover paths rot silently: the standby stopped replicating in June, the runbook names a server that no longer exists, the person with the permissions left. **You find out at 3 am, during the outage.**

So rehearse:

- Fail over the database on purpose, in working hours, every quarter or so
- **Restore a backup and check that the data is there.** A backup you have never restored is a file you hope is a backup
- Take a zone out of the load balancer and watch the headroom
- Time each rehearsal and compare the result with the RTO you promised

### How to say it in an interview

> "I'd ask for the targets first. Say orders need RPO zero and RTO around a minute. Then: stateless API servers in three zones at about 60% so two can carry peak, Postgres with a synchronous standby in a second zone and managed failover with fencing, and nightly restore-tested backups for operator error. I wouldn't go multi-region yet, since a region loss is rare and it roughly doubles cost and complexity. I'd revisit that if the RTO for a region became a requirement."

Targets, design, cost and the thing deliberately not built. The last part is what makes it sound like experience.

### Reading the diagram

The finished system. For each box, say its RTO story in one sentence: an API server dies, a zone dies, the primary dies. Then point at what is *not* protected by anything here: the whole region, and a bad `DELETE`.

### What an interviewer will push on

*"The CEO says we can never have downtime. Respond."* Do not argue and do not agree. Translate it into options with prices: "Four nines is about 4 minutes a month and roughly this design. Five nines is 26 seconds a month and needs multiple active regions, at perhaps this cost and this many engineer-years. What does an hour of downtime cost us today?" That is a staff-level answer.

> **New words**
> - **RTO (recovery time objective):** the maximum acceptable time to restore service after a failure.
> - **RPO (recovery point objective):** the maximum acceptable amount of recent data loss, measured in time.
> - **Active-passive / active-active:** one side serves while the other waits / both sides serve at once.
> - **Graceful degradation:** continuing to serve core functions with some features switched off.

### Check yourself

**1. You take backups every night at midnight and have nothing else. The disk dies at 5 pm. What was your effective RPO?**
17 hours. Everything since midnight is gone.

**2. A requirement says RPO 0 within a region. What does that imply about replication?**
At least one replica in another zone must confirm each write before it is acknowledged, that is, synchronous replication.

**3. Why rehearse failover in working hours?**
So that the problems in the procedure are found when people are awake and can stop, and not for the first time during a real outage.
