## 1
### The spreadsheet

A healthcare AI company in Pune owns 1,024 GPUs. Four teams use them: speech, radiology, a language-model team and the team serving the live product. **Who gets which GPUs is decided in a spreadsheet, maintained by a patient person named Kiran.**

On a typical Monday:

> Radiology has 256 GPUs reserved "for the big run". The big run starts in three weeks.
>
> The language team wants 512 and has been waiting nine days.
>
> Someone in speech launched a job on 64 GPUs in August, finished in September and never released them.
>
> A training job took the last free node on Friday, so when product traffic spiked on Saturday, doctors waited 40 seconds for transcriptions.

Every one of these is a scheduling failure. **This lesson designs the system that replaces Kiran's spreadsheet.**

### What an idle GPU costs

Start with the number that justifies the project:

```
1,024 GPUs × ₹250 per hour × 8,760 hours  =  ₹224 crore a year

average utilisation under the spreadsheet:   46%
value of the idle 54%:                      ₹121 crore a year

each 1 percentage point of utilisation  ≈  ₹2.2 crore a year
```

**Moving from 46% to 70% is worth over ₹50 crore a year**, with no new hardware. Say a number like this early in the interview. It explains why this problem gets staff engineers.

### "Isn't this just Kubernetes?"

A very reasonable question. Kubernetes places containers on machines, and most of these clusters run it. **But its default scheduler was built for web services, and training jobs break four of its assumptions:**

| | A web service | A training job |
|---|---|---|
| Needs | 20 pods, and **15 is fine** | 64 GPUs, and **63 is useless** |
| Placement | Anywhere | **Close together**, or it runs much slower |
| Duration | Forever | Hours to weeks, **then it ends** |
| Being killed | Another pod replaces it | **Hours of work may be lost** |

Each row becomes a step of this lesson. In practice the answer is often Kubernetes plus a batch scheduler such as Kueue or Volcano, or Slurm. **The interview is about what those do and why.**

### Clarify

```
"How big?"              1,024 GPUs, 128 nodes of 8
"What runs on it?"      training from 1 to 512 GPUs, evaluation,
                        notebooks, and live inference
"How many jobs?"        ~600 a day, most small, a few enormous
"Who owns what?"        each team funded a share
"What must never
 happen?"               the live product short of GPUs
"Do jobs checkpoint?"   the big ones do. many small ones don't
```

### The shape of the workload

One property matters more than any other, so look at it early. **Job sizes are extremely skewed:**

```
                share of jobs              share of GPU-hours

1–8 GPUs        ████████████████  82%      ███           14%
16–64 GPUs      ███               15%      ███████       31%
128–512 GPUs    ▏                  3%      ████████████  55%
```

**Most jobs are small and most GPU-hours belong to a few huge ones.** A policy that is good for the 82% (start anything that fits, now) is terrible for the 3%, because a 512-GPU job will never find 512 GPUs free at once. Holding that tension is most of step 3.

### What we are optimising

There are three goals and they pull against each other. Write all three down:

- **Utilisation.** GPUs should be doing work
- **Wait time.** A researcher with an idea shouldn't wait days
- **Fairness.** A team that paid for a quarter of the cluster should be able to get a quarter of it

A scheduler that maximises only utilisation keeps a long queue and packs it tightly, so people wait. One that maximises only fairness gives every team a private partition, so GPUs idle. **The spreadsheet was the second one.**

### A job, as data

What a team submits is small, and seeing it makes the rest concrete:

```yaml
job: radiology-chest-xray-v7
team: radiology
gpus: 64
gpu_type: h100
max_runtime: 36h
priority: normal
checkpoints: every 20m     # so it can be preempted
image: registry/radiology/train:7.2
command: torchrun train.py --config configs/v7.yaml
```

Two fields will do a lot of work later. **`max_runtime`** lets the scheduler reason about the future, and **`checkpoints`** says whether the job can safely be interrupted.

### Reading the diagram

Four boxes: **teams**, a **scheduler, gang · topology**, and two **racks** of machines. The two words on the scheduler are the next step and step 4. Before reading them, **take the 512-GPU job and the Saturday traffic spike from the top and ask what a scheduler that simply gave GPUs to whoever asked first would have done to each.**

### What an interviewer will push on

*"Design a scheduler for a shared GPU cluster."* I'd start from the workload: many small jobs and a few huge ones holding most GPU-hours. The scheduler needs gang allocation, topology-aware placement, per-team quotas with borrowing, reservations with backfill so large jobs start, checkpoint-based preemption and a protected pool for live serving. I'd measure utilisation, queue wait by job size and fairness against quota.

> **New words**
> - **Cluster scheduler:** the system that decides which jobs run on which machines and when.
> - **Utilisation:** the share of available GPU time spent running work.

### Check yourself

**1. A cluster of 512 GPUs at ₹250 per hour runs at 50% utilisation. Roughly what is one percentage point of utilisation worth per year?**
512 × 250 × 8,760 is about ₹112 crore a year, so one point is about ₹1.1 crore.

**2. Why is giving each team its own fixed partition of the cluster inefficient?**
Teams' demand peaks at different times. One team's idle GPUs can't serve another team's queue, so utilisation is low while jobs wait.

## 2
### Two people, one dinner table

You and a friend each book a table for eight at the same restaurant, which has twelve seats. The host, trying to be fair, seats your guests as they arrive. **Six of yours come, and six of theirs. The room is full.**

Neither party will start eating until all eight are present. Your last two are at the door and there are no seats. So are theirs. **Twelve people sit in front of empty plates, forever, and nobody has done anything wrong.**

That is this step.

### The same thing with GPUs

A distributed training job needs all its workers at once. Every step ends with an exchange between all of them, so **with 63 of 64 workers running, the job does nothing at all.** It waits for the 64th.

Now run a scheduler that hands out GPUs as they become free, the way Kubernetes places pods by default. The cluster has 96 free GPUs, and two 64-GPU jobs arrive together:

```
t = 0s    free: 96
          job A wants 64.   job B wants 64.

t = 1s    A gets 48     B gets 48
          free: 0

t = 2s    A holds 48, waiting for 16 more
          B holds 48, waiting for 16 more

t = 6h    A holds 48, waiting for 16 more
          B holds 48, waiting for 16 more
```

**96 GPUs are allocated, zero work is being done and it will never resolve.** The dashboard says utilisation is excellent. At ₹250 an hour, six hours of this cost ₹1.4 lakh.

This is a **deadlock**, and it has the textbook ingredients: each job holds resources, each waits for resources held by the other and neither will let go.

### The rule

The fix is one rule, called **gang scheduling**:

> **Allocate all of a job's GPUs at once, or none of them.**

Run it again:

```
t = 0s    free: 96.  A wants 64 → 96 ≥ 64 → A gets all 64
          free: 32.  B wants 64 → 32 < 64 → B gets NOTHING, waits
                                           32 stay free

t = 9h    A finishes. free: 96
          B gets all 64
```

Both jobs finish. **B waited, holding nothing, which is the right way to wait.**

### In code

The core is short. The important word is *atomically*:

```python
def try_start(job, cluster) -> bool:
    with cluster.lock:
        free = cluster.free_gpus(job.gpu_type)
        if len(free) < job.gpus:
            return False               # take nothing
        chosen = choose(free, job.gpus)
        cluster.assign(chosen, job.id) # take everything
    return True
```

The check and the assignment happen under one lock. **Without that, two scheduling loops can each see 96 free and each take 64.** With several scheduler replicas, the same property comes from a transaction or from having a single leader make placement decisions.

### "All" includes the last mile

There is a second half that is easy to miss. **Being assigned 64 GPUs isn't the same as 64 workers running.** Suppose the assignment succeeds and then one node can't pull the container image. You now have 63 workers up and one that will never arrive: the dinner party again, after seating.

So the gang rule extends through startup, with a timeout:

```python
async def launch(job, gpus, timeout=600):
    workers = [start_worker(job, g) for g in gpus]
    try:
        async with asyncio.timeout(timeout):
            await asyncio.gather(*(w.ready() for w in workers))
    except (TimeoutError, WorkerFailed) as e:
        await asyncio.gather(*(w.stop() for w in workers))
        cluster.release(gpus)
        queue.requeue(job, avoid=nodes_that_failed(workers))
```

**If they aren't all ready in ten minutes, release all of them**, note which node was the problem and put the job back in the queue.

### And the middle

The same applies while running. **If one worker dies on hour 7, the other 63 are now holding GPUs and doing nothing.** The scheduler treats the loss of any member as the end of the gang: stop the rest, release and requeue, to resume from the last checkpoint.

A watchdog catches the quiet version, where all workers are alive and none is progressing:

```python
def is_wedged(job, now) -> bool:
    return now - job.last_heartbeat_step > job.max_step_seconds
```

### Atomic allocation creates a new problem

Look again at the second timeline. **While B waited for 64, there were 32 GPUs free for nine hours.** And it can be much worse. A 512-GPU job needs half our cluster free at one instant. Small jobs arrive every minute and take GPUs as they're released:

```
free GPUs over a week, with a 512-GPU job waiting

Mon  ███ 140     small jobs take them
Tue  ████ 190    small jobs take them
Wed  ██ 110      small jobs take them
Thu  ████ 205    small jobs take them
...
free never reaches 512. the big job never starts
```

**This is starvation.** Gang scheduling solved deadlock and, on its own, means the most important job in the company may never run. The next step is the fix.

### What about elastic jobs?

For completeness, since it comes up. Some training code can run with a variable number of workers and adjust as they come and go. **Such a job can declare a range, `min_gpus: 32, max_gpus: 64`, and the gang rule applies to the minimum.** It is useful where it exists. Most large jobs have a fixed parallelism layout and need their exact count.

### How you'd know this is happening

Two metrics belong on the dashboard from the first week:

| Metric | What it catches |
|---|---|
| **GPUs allocated but below 5% compute use for 15 min** | Half-started gangs, wedged jobs, forgotten notebooks |
| **Age of the oldest queued job, by size class** | Starvation of large jobs |

The first one would have found speech's forgotten 64 GPUs from August in a quarter of an hour.

### Reading the diagram

The picture is unchanged, and you can now explain the first word in the scheduler's label. **Give the two racks 48 free GPUs each and submit two 64-GPU jobs. Narrate what the scheduler does without the word "gang" and with it.** Then say what each rack is doing six hours later in both versions.

### What an interviewer will push on

*"Why can't you use the default Kubernetes scheduler for distributed training?"* It places pods independently, so two jobs can each get part of their workers and deadlock, holding GPUs while waiting for the rest. Training needs gang scheduling: all workers allocated atomically or none, with the same all-or-nothing handling for startup failures and mid-run worker loss. That's what Kueue, Volcano or Slurm provide.

> **New words**
> - **Gang scheduling:** allocating all resources a job needs simultaneously, or none of them.
> - **Deadlock:** a state in which tasks each hold resources while waiting for resources held by the others.
> - **Starvation:** a job waiting indefinitely because other work keeps being scheduled ahead of it.

### Check yourself

**1. A cluster has 100 free GPUs. Three jobs arrive wanting 60, 50 and 40. Under gang scheduling in arrival order, strictly first-fit, what runs?**
The 60 starts, the 50 doesn't fit in the remaining 40 and waits and the 40 starts. The cluster is full.

**2. All 128 workers of a job are assigned and one node fails to pull its image. What should happen to the other 127 GPUs?**
They should be released after a startup timeout and the job requeued, avoiding the bad node. Holding them would waste them on a job that can't start.

## 3
### A table for twenty

Back at the restaurant. A wedding party of twenty wants a table, and diners in twos and fours keep arriving. **A host who seats whoever fits, when they fit, will never seat the twenty.** A host who locks the doors until twenty seats are free will run an empty restaurant for two hours.

A good host does something in between. *Those four tables will all have finished by 9:15. The wedding party sits at 9:15. Until then, anyone who can eat and leave by 9:15 is welcome to sit there.*

That is the entire design of this step. The two halves are called **reservation** and **backfill.**

### Before the scheduler: admission

First, a new box. Before asking *where does this job run?*, ask *may this team run it now?* Each team has a **quota**, its funded share of the cluster:

```yaml
quotas:
  language:   { guaranteed: 384 }
  radiology:  { guaranteed: 256 }
  speech:     { guaranteed: 128 }
  serving:    { guaranteed: 256 }
                # total: 1,024
```

```python
def admit(job, usage, quotas) -> str:
    used = usage[job.team]
    limit = quotas[job.team].guaranteed
    if used + job.gpus <= limit:
        return "guaranteed"
    if job.preemptible:
        return "borrowed"        # step 5
    raise OverQuota(job.team, used, limit)
```

Admitted jobs go into a **queue.** The scheduler then works from the queue.

### Reserve

Now take the starving 512-GPU job. The trick is that **the scheduler knows the future, approximately**, because every running job declared a `max_runtime`. So it can compute when 512 GPUs will be free:

```python
def earliest_start(job, free_now, running, now):
    free = free_now
    if free >= job.gpus:
        return now
    for r in sorted(running, key=lambda r: r.ends_by):
        free += r.gpus
        if free >= job.gpus:
            return r.ends_by
    return None
```

Walk it through. 180 GPUs are free now, and the running jobs will finish like this:

```
now          free  180
by Tue 14:00 free  180 + 128  =  308     job X ends
by Wed 02:00 free  308 +  96  =  404     job Y ends
by Wed 09:00 free  404 + 128  =  532     job Z ends   ◀── ≥ 512
```

**The big job is given a reservation: Wednesday, 09:00.** From this moment, the scheduler will not start anything that would still be holding the needed GPUs at 09:00 on Wednesday. Its start time is now guaranteed, and the owner can be told it.

### Backfill

A naive implementation would now let 180 GPUs sit idle from today until Wednesday. **That is about 7,000 GPU-hours, ₹17 lakh.** So the second half: a waiting job may jump the queue into that gap, **if it cannot delay the reservation.**

The test is one comparison:

```python
def can_backfill(job, free_now, reservation, now) -> bool:
    if job.gpus > free_now:
        return False
    finishes = now + job.max_runtime
    if finishes <= reservation.start:
        return True                               # out before it's needed
    return job.gpus <= reservation.spare_at_start # or uses GPUs it won't need
```

Apply it on Monday at 10:00, with the reservation at Wednesday 09:00, which is 47 hours away:

| Waiting job | GPUs | Max runtime | Backfill? |
|---|---:|---:|---|
| Speech fine-tune | 32 | 6 h | **Yes.** Gone by Monday 16:00 |
| Radiology evaluation | 8 | 2 h | **Yes** |
| Language ablation | 128 | 40 h | **Yes.** Gone with 7 hours to spare |
| Speech long run | 64 | 72 h | **No.** It would still be running on Wednesday |
| Notebook | 4 | 200 h | Yes. 532 free at the start, 512 needed, so 20 are spare |

Look at the last row. **A long job can still backfill if it fits in the GPUs the reservation won't use.**

### The whole loop

Put together, one pass of the scheduler reads very naturally:

```python
def schedule(queue, cluster, now):
    reservation = None
    for job in queue.by_priority():
        if reservation is None:
            if try_start(job, cluster):
                continue
            reservation = reserve(job, cluster, now)   # first that can't
        elif can_backfill(job, cluster.free(), reservation, now):
            try_start(job, cluster)
```

Start jobs in order until one doesn't fit. **Reserve for that one. Then fill around it.** This algorithm, known as EASY backfill, is from the 1990s and supercomputers have run on it for decades.

### Runtime estimates

Everything here depends on `max_runtime`, so **people will have an opinion about lying in it.** Declare too short and your job is killed at the limit. Declare too long, "a week, to be safe", and your job rarely qualifies for backfill. **The incentives point the right way**, provided both rules are enforced.

In practice:

- Enforce the limit, with a warning signal 15 minutes before so the job can checkpoint
- Show each user their history: *your jobs declared 48 h and took 5 h on average*
- When a job ends early, recompute. Reservations only ever move earlier

### Priority within the queue

One last ingredient: the order of `by_priority()`. A simple formula goes a long way, **with waiting time in it so that nothing sinks forever:**

```python
def priority(job, now, usage):
    base = {"urgent": 100, "normal": 50, "low": 10}[job.priority]
    waited_hours = (now - job.submitted) / 3600
    over_share = usage.share_last_7_days(job.team) - usage.quota_share(job.team)
    return base + waited_hours - 40 * max(0, over_share)
```

The last term is **fair share**: a team that has used far more than its share this week drops behind teams that haven't.

### Tell people when

A small feature with a large effect on how the system is perceived. **Show every queued job an expected start time and the reason it is waiting:**

```
$ gpu queue

JOB                 TEAM       GPUS  STATE     WHY
indic-llm-v3        language   512   reserved  starts Wed 09:00
xray-v8-eval        radiology    8   running   backfilled
speech-long         speech      64   waiting   would delay indic-llm-v3;
                                               est. start Fri 11:00
```

Most messages to Kiran were *why isn't my job running?* This answers them.

### Reading the diagram

The change line reads **reservations and backfill**, and two boxes have appeared: **admission, quota**, and **queues.** **Take the 512-GPU job and the 32-GPU six-hour fine-tune, submit both on Monday and walk each through all the boxes.** One will start in two days and the other in two seconds. Say which box made each decision.

### What an interviewer will push on

*"Large jobs never start because small jobs keep taking free GPUs. How do you fix it?"* Reservations with backfill. When the highest-priority job doesn't fit, compute the earliest time enough GPUs will be free from running jobs' declared runtimes and reserve that slot. Smaller jobs may start ahead of it only if they'll finish before the reservation or use GPUs it won't need. That guarantees the big job a start time and keeps the gap busy.

> **New words**
> - **Reservation:** a commitment of resources to a job at a computed future time.
> - **Backfill:** running lower-priority jobs in idle capacity when doing so won't delay a reservation.
> - **Fair share:** adjusting priority by how much each team has recently used relative to its entitlement.

### Check yourself

**1. A reservation begins in 5 hours. There are 40 free GPUs and the reservation will need all of them. Can a 16-GPU job with a 4-hour limit start? A 16-GPU job with an 8-hour limit?**
The first can, since it will finish in time. The second can't, since it would still hold GPUs the reservation needs.

**2. Users start declaring one-week runtimes for every job. What happens to them?**
Their jobs stop qualifying for backfill and wait longer. That is the intended incentive to declare realistic limits.

## 4
### The same 64 GPUs, twice

The speech team runs the same training job on Monday and on Thursday. Same code, same data, same 64 GPUs. **Monday's takes 11 hours. Thursday's takes 19.** They spend two days looking for a regression in their code.

There isn't one. **On Monday the scheduler gave them 8 nodes in one rack. On Thursday it gave them 64 GPUs scattered over 23 nodes in 6 racks.**

### Why where matters

In a training job, the GPUs exchange large amounts of data at every step. And the links between them aren't equal. **There is a hierarchy, and each level out is slower:**

```
SAME NODE           GPU ═══ GPU                     ~900 GB/s
                    NVLink

SAME RACK           node ─── leaf switch ─── node   ~ 50 GB/s per GPU
                    one hop

DIFFERENT RACKS     node ─ leaf ─ spine ─ leaf ─ node
                    three hops, and the spine links
                    are SHARED with other jobs        ~ 10–25 GB/s,
                                                      and variable
```

It is like a team that has to confer constantly. **At one desk it is effortless, on one floor it is fine and across three offices they spend the day in meetings about the work instead of doing it.**

So the summary of the step: prefer one rack, because scattered GPUs run slowly.

### Count the cost

For a job whose step is 800 ms of computation and some amount of communication:

| Placement of 64 GPUs | Communication per step | Step time | 40,000 steps | Cost |
|---|---:|---:|---:|---:|
| 8 nodes, one rack | 190 ms | 0.99 s | **11 h** | ₹1.76 lakh |
| 8 nodes, two racks | 420 ms | 1.22 s | 13.5 h | ₹2.16 lakh |
| 23 nodes, six racks | 910 ms | 1.71 s | **19 h** | ₹3.04 lakh |

**A placement decision that took the scheduler a millisecond changed the bill by ₹1.3 lakh.**

### What the scheduler needs to know

It can't prefer a rack it doesn't know about. **So the cluster's inventory records where each node sits:**

```yaml
nodes:
  - name: gpu-017
    gpus: 8
    gpu_type: h100
    labels:
      rack: r03
      leaf_switch: ls-03
      spine_group: sp-1
```

On Kubernetes these are node labels, and schedulers such as Kueue have topology-aware placement built on them.

### Choosing

The algorithm is what you would do by hand. **Try to fit the job in the smallest domain that can hold it, and widen only if you must.** Among domains that fit, choose the *tightest*:

```python
LEVELS = ["node", "rack", "spine_group", "cluster"]

def choose(free_nodes, need_gpus, topo):
    for level in LEVELS:
        fits = []
        for domain, nodes in topo.group(free_nodes, by=level).items():
            have = sum(n.free_gpus for n in nodes)
            if have >= need_gpus:
                fits.append((have, domain, nodes))
        if fits:
            _, _, nodes = min(fits)          # best fit: least left over
            return pack(nodes, need_gpus)    # fewest nodes within it
    return None
```

### Why "tightest"

The `min` deserves a picture, because it is the non-obvious part. Three racks with these free GPUs, and a 32-GPU job arrives:

```
rack A   128 free   ████████████████
rack B    40 free   █████
rack C    64 free   ████████
```

The job fits in any of them. **Put it in A, and A has 96 left: the 128-GPU job arriving this afternoon can no longer get a whole rack.** Put it in B and 8 remain in B, and A is untouched for the big one.

**Small jobs go into small holes.** It is the same best-fit idea as a memory allocator, and the problem it fights is the same: **fragmentation**, plenty free in total and nothing contiguous.

### How long to wait for a good spot

Now a genuine trade-off. A 64-GPU job is at the front of the queue. **There are 64 free GPUs right now, scattered over six racks. A whole rack will be free in 40 minutes.** Start now, or wait?

```
start now, scattered    0 min wait  +  19 h run   =  19 h
wait for a rack        40 min wait  +  11 h run   =  11 h 40 min
```

Waiting wins by seven hours. For a job that runs 30 minutes in total, it wouldn't. So the policy is **wait for good placement up to a limit that scales with the job's length:**

```python
def should_wait(job, now_penalty: float, wait_hours: float) -> bool:
    extra_runtime = job.expected_hours * (now_penalty - 1)
    return wait_hours < extra_runtime

# 11 h job, scattered is 1.7× slower, rack free in 0.67 h
# extra_runtime = 7.7 h  →  wait
```

And let the job say when it can't be compromised or doesn't care:

```yaml
topology:
  prefer: rack
  required: false      # true for tensor-parallel jobs across nodes
  max_wait: 2h
```

A hyperparameter sweep of independent single-GPU runs doesn't care at all, and should be allowed to scatter into whatever holes exist. **It is very good at cleaning up fragments.**

### Order within the job

One subtler detail, worth a sentence in an interview. Even with the right nodes, **which worker gets which rank matters.** Frameworks put their chattiest communication between consecutive ranks, so ranks 0–7 should be the eight GPUs of one node. The scheduler hands the job an ordered host list, sorted by topology, and doesn't leave it to chance.

### Show the placement

The speech team lost two days because nothing told them why their job was slow. **So record the placement with the job, and show it:**

```
$ gpu job describe speech-asr-v12

placement   23 nodes across 6 racks   ⚠ scattered
reason      no rack had 64 free within max_wait (2h)
expected    ~1.6× slower than single-rack placement
```

That is one line of output against two days of debugging.

### Reading the diagram

No new boxes, and the second word in the scheduler's label is now explained. **Both racks are drawn as boxes of equal standing. Put 32 free GPUs in rack 1 and 96 in rack 2, then submit a 32-GPU job and, a minute later, a 96-GPU job.** Say where each goes under best fit, and what happens to the second one if the first had been placed in rack 2.

### What an interviewer will push on

*"Does it matter which free GPUs you give a training job?"* Very much. Bandwidth drops from NVLink within a node to the leaf switch within a rack to shared spine links across racks, so a scattered job can run 1.5 to 2 times slower. I'd place in the smallest topology domain that fits, using best fit to preserve large free blocks, and let long jobs wait a bounded time for a good placement.

> **New words**
> - **Topology-aware scheduling:** placing a job's workers with regard to the network distance between them.
> - **Fragmentation:** free capacity being split into pieces too small or too scattered to serve large requests well.
> - **Leaf / spine:** the switches connecting nodes in a rack, and the layer connecting racks to each other.

### Check yourself

**1. An 8-GPU job can run on one free node or on four nodes with 2 free GPUs each. Which do you choose and why?**
The single node. All its communication stays on NVLink, and the scattered GPUs remain available for jobs that don't care about placement.

**2. A job expected to run 20 minutes could start now scattered and 1.5× slower, or wait an hour for a rack. What would you do?**
Start now. Scattering costs about 10 extra minutes, much less than the hour of waiting.

## 5
### Saturday night

It is Saturday, 11 pm. Radiology's 256 guaranteed GPUs are doing nothing, because radiologists have gone home and their next run starts Monday. **The language team has a queue of experiments and has used all 384 of theirs.**

Under strict quotas, the answer to the language team is no, and 256 GPUs idle for 34 hours. **That is ₹22 lakh of nothing, this weekend and most weekends.**

### Let them borrow

The obvious policy: **a team's guarantee is what it can always get, and idle capacity beyond that is open to anyone.**

```
Friday 18:00

radiology   guaranteed 256   using  40     216 idle
language    guaranteed 384   using 384     wants 200 more

                  ▼

language    384 guaranteed  +  200 BORROWED from radiology
```

The language team's experiments run all weekend. Utilisation rises. **And nobody has lost anything, yet.**

### Monday, 9:04

A radiologist-engineer named Fatima submits the run that the whole quarter depends on: 256 GPUs. **Those are their GPUs. The company promised them.** And 200 of them are currently occupied by the language team's experiments, some of which have another 30 hours to go.

If Fatima has to wait 30 hours, **the guarantee was a lie, and every team will go back to hoarding.** Borrowing is only politically possible if the owner can take back what is theirs, promptly. That is **preemption.**

### Preemption, done badly

The blunt version is `kill`. Consider what that does to one of the borrowed jobs, a 64-GPU experiment that has run for 29 hours and saves nothing until it finishes:

```
29 hours × 64 GPUs × ₹250  =  ₹4.6 lakh of work

SIGKILL

value of the work: ₹0
```

It will be resubmitted, and will perhaps be killed again next Monday. **This is the callout on the step: preemption without checkpoints just burns money.** A cluster can show 90% utilisation while a third of it is work that is later thrown away.

### Preemption, done properly

Three rules.

**Rule 1: only jobs that can be interrupted may borrow.** That is what the `checkpoints` field in the job spec was for. A job that doesn't checkpoint runs inside its team's guarantee or waits.

**Rule 2: give notice.** Send a signal, allow time to save and only then take the GPUs:

```python
async def preempt(job, grace=600):
    await job.signal("SIGTERM")              # "save now, please"
    try:
        async with asyncio.timeout(grace):
            await job.checkpoint_committed()
    except TimeoutError:
        log.warning("%s did not checkpoint in %ss", job.id, grace)
    await job.stop()
    cluster.release(job.gpus)
    queue.requeue(job, resume_from=job.last_checkpoint)
```

And the training code's side of the contract is small:

```python
import signal

stop_requested = False

def _on_term(signum, frame):
    global stop_requested
    stop_requested = True

signal.signal(signal.SIGTERM, _on_term)

for step, batch in enumerate(loader, start=resume_step):
    train_step(batch)
    if stop_requested:
        save_checkpoint(step)
        break
```

It finishes the step it is on, saves and exits. **The job loses seconds of work instead of 29 hours**, and resumes later from where it stopped. Note that in a distributed job all workers must agree to stop at the same step, which frameworks handle by broadcasting the flag.

**Rule 3: choose victims carefully.** To free 200 GPUs, there may be many candidate jobs. Take the ones where interruption costs least:

```python
def choose_victims(borrowed, need, now):
    def cost(j):
        lost = now - j.last_checkpoint_at       # work to redo
        return (lost * j.gpus, -j.borrowed_at)  # cheap first, then newest

    victims, freed = [], 0
    for j in sorted(borrowed, key=cost):
        if freed >= need:
            break
        victims.append(j)
        freed += j.gpus                         # whole gangs only
    return victims
```

Note the comment on the last line. **A gang is preempted whole.** Taking 10 GPUs from a 64-GPU job stops all 64 anyway.

### Monday, again

```
09:04   Fatima submits. radiology is entitled to 256, 40 in use
09:04   scheduler: 216 free needed, 16 idle, 200 borrowed
09:04   victims chosen: 4 language experiments, 200 GPUs.
        SIGTERM sent. owners notified
09:07   3 have committed checkpoints
09:11   4th committed
09:11   Fatima's run starts                     waited: 7 minutes

later   the 4 experiments resume as capacity appears,
        from their checkpoints
```

**Radiology got its GPUs in seven minutes, the language team got 34 hours of free compute and lost a few minutes of work.** Both teams are pleased, which is the test of a sharing policy.

### Preventing ping-pong

One failure mode to design out. A borrowed job starts, is preempted ten minutes later, restarts, spends eight minutes loading its checkpoint and is preempted again. **It can cycle all day and do nothing.** Two guards:

- **A minimum run time.** Don't preempt a job that resumed less than 30 minutes ago if another victim exists
- **A preemption count.** Each preemption raises the job's claim to be left alone next time

### Measure the right utilisation

With preemption in the system, *GPUs allocated* is no longer an honest metric. **Track how much of the work survived:**

```
last month

GPU-hours allocated                        100.0%
  idle within a job (loading, waiting)      − 6.2
  redone after preemption                   − 1.8
  redone after failures                     − 3.1
                                           ──────
useful                                      88.9%
```

The *redone after preemption* line is the health check for this step. **At 2%, borrowing is a triumph. At 25%, something is wrong**: jobs checkpoint too rarely or the victim policy is poor.

### Make it fair over time

Finally, borrowing should show up in the accounts. **Report, per team, GPU-hours used inside the guarantee, borrowed and lent.** Radiology lending 7,000 hours a month is useful information: perhaps their guarantee should be smaller and someone else's larger. The data for the next quota negotiation comes for free.

### Reading the diagram

The boxes are the same as in step 3, and this step is about an arrow that isn't drawn: one going backwards, from a rack to the queues. **Draw it in your head and narrate Monday 9:04 along it: who sends the signal, what has to be written before the GPUs are released and where the job goes.**

### What an interviewer will push on

*"How do you keep utilisation high while still honouring each team's quota?"* Guarantees with borrowing. Teams can use others' idle quota with preemptible jobs, and when the owner returns we reclaim by sending a termination signal, waiting a bounded time for a checkpoint and requeueing the job. Victims are chosen by least lost work, with guards against repeated preemption, and I'd track redone GPU-hours as well as allocation.

> **New words**
> - **Borrowing:** temporarily using GPUs from another team's idle guarantee.
> - **Preemption:** stopping a running job so its resources can go to a higher-priority or entitled job.
> - **Grace period:** the time given to a job to save its state before it is stopped.

### Check yourself

**1. A job that checkpoints only at the end wants to run on borrowed GPUs for 40 hours. Should it be allowed?**
No. If it is preempted, all its work is lost. It should add checkpointing or wait for capacity within its team's guarantee.

**2. Utilisation rose from 55% to 92% after enabling preemption, and research output didn't improve. What do you check?**
How many GPU-hours are being redone after preemption. High allocation with frequent loss of work can produce no more finished training than before.

## 6
### The doctor is waiting

The company's live product listens to a consultation and writes the clinical note. A doctor in Nashik finishes with a patient, taps a button and **expects the note in four seconds. There are forty people in the waiting room.**

That request runs on GPUs from the same cluster as everything else in this lesson. And everything else in this lesson involves waiting: queues, reservations, a seven-minute preemption. **Seven minutes is excellent for a training job and absurd for the doctor.**

### Two different animals

It helps to be explicit about how unlike the two workloads are:

| | **Training** | **Serving** |
|---|---|---|
| Who waits | A researcher, eventually | **A doctor, now** |
| Acceptable delay | Hours | **Seconds** |
| If interrupted | Resume from a checkpoint | **A failed request** |
| Demand over a day | Whatever is queued | **Follows office hours** |
| Size | Large gangs | Many small replicas, 1–8 GPUs |
| Success is | Jobs finished | **Latency met** |

A scheduler that treats them as two priorities in one queue will fail the doctor. **Serving gets its own pool.**

### A protected pool

Set aside capacity that training cannot occupy during the hours when serving needs it. That is the third rack in the diagram.

How much? **Not a constant**, and the demand curve shows why:

```
GPUs needed by the live product, a weekday

06:00  ███                          32
09:00  █████████████████           176
11:00  ████████████████████████    244    morning clinics
14:00  ██████████████              148
18:00  ████████████████████        208    evening clinics
22:00  █████                        56
02:00  ██                           20
```

Reserve 256 around the clock, enough for the peak plus a margin, **and on average more than half of them are idle.** That is about ₹30 crore a year of GPUs waiting for morning.

### Follow the curve

So the size of the pool changes through the day, **ahead of demand:**

```yaml
pools:
  serving:
    schedule:
      - { from: "07:30", gpus: 272 }   # before morning clinics
      - { from: "13:30", gpus: 192 }
      - { from: "16:30", gpus: 248 }   # before evening clinics
      - { from: "22:30", gpus:  64 }   # night
    floor: 48                           # never below this
    headroom: 0.15                      # plus 15% over live demand
```

The target at any moment is the larger of the schedule and what live traffic implies:

```python
def serving_target(now, live_gpus_needed, pool):
    scheduled = pool.scheduled_for(now)
    reactive = ceil(live_gpus_needed * (1 + pool.headroom))
    return max(pool.floor, scheduled, reactive)
```

**The schedule handles what we know is coming and the reactive term handles what we don't**, such as a dengue outbreak doubling consultations in October.

### Lend the trough

Between 10:30 at night and 7:30 in the morning, about 200 GPUs are not needed by serving. **Training borrows them**, with the machinery already built in step 5: preemptible jobs only, checkpointed, reclaimed with a grace period.

And this borrowing is unusually well suited to it, **because the time of reclaim is known.** The scheduler knows at 22:30 that these GPUs are wanted back at 07:30, so it is a reservation in the sense of step 3, and nine-hour jobs can backfill into it without ever being preempted at all.

### The morning handover

Reclaiming takes time, and **a model replica takes time to start too**: pulling weights, loading them, warming up. So work backwards from when the capacity must be *serving*:

```
07:30   replicas must be answering requests
          ▲  6 min   load weights, warm up, pass health checks
07:24   GPUs must be free
          ▲ 10 min   grace period for training to checkpoint
07:14   send SIGTERM to borrowed jobs
          ▲  5 min   safety margin
07:09   begin handover
```

```python
def handover_start(ready_by, warmup=360, grace=600, margin=300):
    return ready_by - timedelta(seconds=warmup + grace + margin)
```

A handover that starts at 07:30 is twenty minutes late, and those are twenty minutes of doctors looking at spinners. **Do it in stages too, a few nodes at a time**, so that a problem with one batch is visible before all of them are in motion.

### An unexpected spike in the afternoon

The schedule won't always be right. At 3 pm, demand jumps 40%. **The order of responses should go from fastest to slowest:**

1. **The headroom absorbs it**, instantly. That is what the 15% is for
2. **Pause batch inference** that was sharing the serving pool, in seconds
3. **Preempt borrowed training jobs** in the pool, in minutes
4. **Degrade gracefully** while that happens: a smaller model for drafts, or non-urgent summaries queued
5. **Alert a person** if it persists, to decide on more capacity

### Keep them from touching

Two more forms of isolation matter even when the GPU counts are right:

- **Don't co-locate on a node.** A training job saturating the node's network or CPU adds latency to a replica beside it. Serving nodes run serving, and whole nodes move between pools
- **Separate the network paths where possible.** A 512-GPU all-reduce crossing the spine shouldn't share links with user traffic

This is why the pool is drawn as a **rack** of its own. Moving whole nodes, and preferably whole racks, between roles is much cleaner than mixing within them.

### Failure in the serving pool

One sizing rule to state. **The pool must meet demand with a node, and ideally a rack, missing.** If all serving replicas sit in rack 3 and rack 3's power fails at 11 am, the product is down. Spread them over at least two racks or zones, and size N+1 at the level of whatever can fail together.

### What to watch

One dashboard, two rows that must both be green:

```
                              target     today
serving p95 note latency      < 4 s      3.1 s    ✓
serving requests shed         < 0.1%     0.02%    ✓
serving pool idle, daytime    < 25%      19%      ✓
training GPU-hours in trough  > 1,500    1,840    ✓
```

The first two say the doctor is fine. **The last two say we aren't paying for idle GPUs to keep them fine.** Either pair alone is easy to optimise.

### Reading the diagram

A third rack has appeared: **rack 3, serving.** **Draw the same diagram twice, once for 11 am and once for 2 am, and shade what is running in rack 3 in each.** Then write on it the time at which the change from the second picture back to the first has to *begin*, and justify it.

### What an interviewer will push on

*"Can inference and training share a GPU cluster?"* Yes, with serving protected. I'd keep a serving pool sized by a time-of-day schedule plus live demand with headroom, lend the night-time trough to checkpointing training jobs and start the morning handover early enough for checkpoints and model warm-up. I'd move whole nodes between roles to avoid interference and keep N+1 across failure domains.

> **New words**
> - **Protected pool:** capacity reserved for a workload that cannot wait, which other work may use only in ways that can be reclaimed in time.
> - **Headroom:** capacity kept above current demand to absorb sudden increases.

### Check yourself

**1. Serving replicas need 8 minutes to start and borrowed training jobs get a 10-minute grace period. The morning peak begins at 08:00. When is the latest you can begin reclaiming, with no margin?**
07:42. In practice add a safety margin and start earlier.

**2. Why scale the serving pool on a schedule as well as on live demand?**
Reacting takes minutes, for reclaiming GPUs and loading models. Predictable peaks can be prepared for in advance, with reactive scaling for the unexpected.

## 7
### "It crashed again"

A radiology job has failed four times this week. The researcher has checked their code twice, downgraded a library and posted in three Slack channels. **Each failure was on a different day, with a different error message.**

Kiran looks at something the researcher can't easily see:

```
failed job attempts, last 14 days, by node present

node      attempts   failed   failure rate
gpu-041      23        19        83%   ◀──
gpu-017      31         2         6%
gpu-088      28         1         4%
gpu-102      26         2         8%
```

**It was never the job. It was node 41**, which has a GPU that corrupts memory when it gets hot. Every job unlucky enough to include it dies. That is the principle of this step: **repeated crashes on one node mean the node, and not the job.**

### Why a scheduler makes this worse

There is a nasty feedback loop worth understanding. A job on node 41 crashes. **Its GPUs are released, so node 41 is now free. The scheduler, seeing free GPUs, gives it to the next job**, which crashes.

A broken node has the shortest jobs, so **it is free more often than any healthy node and attracts more work.** One bad machine can fail a remarkable share of a day's jobs. It is sometimes called a black hole node. No human process fixes this fast enough, so the scheduler must.

### Look for trouble

Signals, from cheapest and most certain to most subtle:

| Signal | Example | Action |
|---|---|---|
| **Hardware error reported** | GPU Xid 79: fell off the bus | Drain at once |
| **Active check fails** | A one-minute matrix test gives wrong results | Drain at once |
| **Failure rate by node** | 19 of 23 attempts failed here | Drain |
| **Slow without failing** | Jobs including this node run 30% slower | Investigate, then drain |

### Deciding

The third signal needs a little care. A node that hosted one failed job isn't guilty, since jobs have bugs. **The evidence is failures across different jobs from different teams:**

```python
def suspect(node, attempts, min_jobs=4, max_rate=0.5) -> bool:
    here = [a for a in attempts if node in a.nodes]
    jobs = {a.job_id for a in here}
    teams = {a.team for a in here}
    if len(jobs) < min_jobs or len(teams) < 2:
        return False             # could just be one buggy job
    failed = sum(a.failed for a in here)
    return failed / len(here) > max_rate
```

One team's broken script failing eight times on node 17 doesn't condemn node 17. **Six jobs from three teams failing on node 41 does.**

### Drain

*Draining* a node means: **place nothing new on it, move off what can be moved, test it and repair or return it.** It is a small state machine:

```
            suspect                 jobs finished
 HEALTHY ───────────▶ DRAINING ───────────────▶ TESTING
    ▲                                              │
    │                                     pass     │   fail
    └──────────────────────────────────────────────┤
                                                   ▼
                                                REPAIR
                                          ticket to the DC team
```

```python
async def drain(node, reason: str):
    cluster.cordon(node)                       # no new placements
    for job in cluster.jobs_on(node):
        if job.checkpoints:
            await preempt(job)                 # save and move
        else:
            await job.wait_or_notify_owner()
    report = await node.run_diagnostics()
    if report.ok:
        cluster.uncordon(node)
    else:
        tickets.open(node, reason, report)
```

### A limit on the automation

One safeguard, and it is the kind of thing that distinguishes an answer from someone who has run a system. **Suppose a shared storage server fails.** Jobs on every node start crashing. The detector looks and finds that nodes 1 to 128 all have terrible failure rates. **An unguarded automation drains the entire cluster.**

So cap it:

```python
def may_auto_drain(cluster, max_fraction=0.03) -> bool:
    out = cluster.count(state=("draining", "testing", "repair"))
    if out >= cluster.size * max_fraction:
        page("many nodes look unhealthy; suspect a shared cause")
        return False
    return True
```

**Beyond 3% of nodes, stop and call a person.** Widespread simultaneous failure is almost never widespread hardware failure.

### Tell the researcher

And close the loop with the person from the top of the step, who lost a week. When a job fails on a node that is then drained, **say so, and retry it automatically elsewhere without counting the attempt against them:**

```
xray-v8 attempt 1 failed after 3h 12m
cause: node gpu-041 (GPU 5, Xid 63, memory error) — node drained
action: resubmitted from checkpoint at step 48,200. no action needed
```

### Changing the policy safely

The last topic is the callout: **simulate policy changes against a recorded trace before shipping them.**

Sooner or later someone proposes: *let's raise the backfill limit*, or *let's let jobs wait four hours for a rack.* It sounds reasonable. **A scheduling policy has effects that are very hard to reason about**, and trying it on the live cluster means discovering on a Monday morning that large jobs no longer start.

The scheduler's inputs are just a list of events, and you have them all recorded:

```python
# one line per job, from last quarter
{"submitted": "2026-10-03T09:14", "team": "speech",
 "gpus": 64, "declared_h": 24, "actual_h": 11.2}
```

So replay them through the new policy, in simulated time. **Three months takes a minute:**

```python
def simulate(trace, policy, cluster):
    sim = Simulator(cluster, policy)
    for event in trace:
        sim.advance_to(event.submitted)
        sim.submit(event)
    sim.run_to_completion()
    return sim.report()

for policy in (current, proposed):
    print(policy.name, simulate(q4_trace, policy, cluster))
```

```
                         current    proposed: wait 4h for rack
utilisation               78%        74%      ↓
median job speed          1.00×      1.14×    ↑
p50 wait, 1–8 GPUs        6 min      7 min
p95 wait, 128+ GPUs       19 h       41 h     ↓↓  ◀── unacceptable
```

The proposal would have more than doubled the wait for the most important jobs. **That was learned in a minute, for nothing.** A variant with the longer wait only for jobs over 12 hours is tried next, and ships.

### The whole answer, in one minute

> "Jobs declare GPUs, runtime and whether they checkpoint. Admission checks team quota, and the scheduler gang-allocates in the smallest topology domain that fits. The first job that doesn't fit gets a reservation and smaller jobs backfill around it. Idle quota is borrowed by checkpointing jobs and reclaimed with a grace period. Live serving has a protected pool that follows the daily curve. Nodes with hardware errors or cross-team failure patterns are drained automatically, with a cap, and policy changes are simulated on recorded traces first."

### Reading the diagram

The finished design, with **health checks** pointing at a rack. **Narrate the life of node 41: the first crash, the moment it is suspected, what the scheduler stops doing and what happens to a job that is on it at that moment.** Then say what the health checks box should do if it suddenly believes that every node in both racks is broken.

### What an interviewer will push on

*"Jobs are failing randomly across the cluster. How should the platform respond?"* Correlate failures with nodes. A node with GPU errors, a failed active check or failures across several jobs and teams is cordoned, its jobs are checkpointed and moved and it goes through diagnostics and repair. Automatic draining is capped, since mass failures usually mean a shared cause. And I'd retry affected jobs without the user having to do anything.

> **New words**
> - **Drain:** to stop placing work on a node and move existing work off it.
> - **Trace-driven simulation:** evaluating a policy by replaying recorded workload events through a model of the system.

### Check yourself

**1. Node A hosted 12 failed attempts, all of the same job from one team. Should it be drained?**
Not on that evidence. A single failing job points to the job. Look for failures across different jobs and teams, or hardware errors on the node.

**2. In ten minutes, automated health checks have flagged 40 of 128 nodes. What should the automation do?**
Stop draining and page a person. That pattern suggests a shared cause such as storage or networking, and draining would take the cluster down.

**3. A colleague wants to change the backfill rule in production this afternoon to see if it helps. What do you suggest?**
Replay a recorded trace through both policies in a simulator first, and compare utilisation and wait times by job size. It takes minutes and avoids experimenting on everyone's jobs.
