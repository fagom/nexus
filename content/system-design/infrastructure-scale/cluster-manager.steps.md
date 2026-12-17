## 1
### Ten thousand machines and a program to run

You have written a web service. It needs to run as **100 copies**, each with 2 CPU cores and 4 GB of memory. The company owns **10,000 machines.**

How do you start it?

The old answer was a person with a spreadsheet. *Search gets machines 1 to 400. Payments gets 401 to 520.* You pick 100 machines with room, copy your program to each, start it and write down where you put it.

Then:

- **At 3 am, machine 4,117 dies.** It had three of your copies. You now have 97, and someone has to notice and place three more
- **Traffic doubles for a sale.** Someone has to find 100 more gaps in the spreadsheet
- **You release a new version.** Someone has to replace 200 copies, a few at a time, without dropping requests
- **And the machines are 15% busy on average**, because every team reserved for their own worst day

A **cluster manager** is the program that does that person's job. Google's is called **Borg** and was described in a 2015 paper. **Kubernetes** is its best-known descendant. This lesson builds one.

### Say what you want

The central idea appears in the interface. You do not give the system instructions. **You give it a description of the end state.**

```yaml
name: checkout
replicas: 100
image: checkout:v42
resources:
  cpu: 2
  memory: 4Gi
spread:
  across: zone
  zones: 3
```

*I would like there to be 100 copies of checkout v42, each with this much CPU and memory, spread over three zones.* Which machines, in what order and what to do when one dies are **the system's problem.**

This is called a **declarative** interface, and the contrast is worth being precise about:

| | Imperative | **Declarative** |
|---|---|---|
| You say | "Start 3 copies on machines 12, 40 and 77" | **"There should be 100 copies"** |
| A machine dies | **Nothing happens** until you issue new commands | **The system restores 100**, because that is still what is wanted |
| You run it twice | 6 copies | **Still 100** |
| The system restarts halfway | Unknown state | Reads the description and continues |

A thermostat is declarative: you say 24 degrees. A light switch is imperative. **You do not have to visit a thermostat again when a window is opened.**

### Where the description goes

The description, called a **spec**, has to be stored somewhere that does not forget and does not disagree with itself. So:

```
user ──▶  API server  ──▶  state store
          (validate,       (replicated with
           authorise)       consensus)
```

- The **API server** is the front door. It checks that the spec makes sense and that this user may create it, and writes it down. **It starts nothing**
- The **state store** holds every spec and the current state of everything: etcd in Kubernetes, a Paxos-replicated store in Borg. It is replicated with consensus, because **losing it would mean forgetting what the company is supposed to be running**

Notice what `kubectl apply` returning successfully therefore means: **your wish has been recorded.** Not that anything is running yet.

### The parts still to come

With the spec stored, the questions line up:

| Question | Component | Step |
|---|---|---|
| Who notices that there are 0 copies and there should be 100? | **Controllers** | 2 |
| Which machine does each copy go on? | **The scheduler** | 3 |
| What if there is no room? | **Priority and preemption** | 4 |
| What if a machine stops answering? | **Failure handling** | 5 |
| What if the cluster manager itself is down? | **Node agents** | 6 |
| What if the company has a million machines? | **Cells** | 7 |

### Numbers

```
machines per cluster        10,000
tasks running               300,000
changes: starts and stops   hundreds per second
machine failures            several per day
```

The last line shapes the design more than the others. **Failure is a routine input**, so recovering from it cannot be a special code path that runs rarely and is never tested. The design in the next step makes recovery and normal operation the same thing.

### Reading the diagram

Three boxes: a **user** with a *job spec*, an **API server** and a **state store** marked *consensus.* Notice that there is nothing in the picture that can start a program. All that exists so far is a place to write down what you want.

### What an interviewer will push on

*"Design Kubernetes."* Begin with the declarative model: users submit desired state to an API server, which persists it in a consensus store, and independent components work to make reality match. Then lay out controllers, the scheduler and node agents in that order.

> **New words**
> - **Declarative:** describing the desired end state and leaving the steps to the system.
> - **Spec:** the stored description of what should be running.
> - **Task / replica:** one running copy of a program / one of several identical copies.

### Check yourself

**1. An operator runs the same "apply 100 replicas" spec three times. How many copies exist?**
100. The spec describes a state, so applying it again changes nothing.

**2. Why is the state store replicated with consensus?**
It holds the desired state of everything. Losing it, or having replicas disagree, would leave the system not knowing what should be running.

## 2
### A loop that compares two numbers

The store says there should be 100 copies of checkout. There are none. **Who does something about it?**

A component called a **controller**, and the whole of it is this:

```python
def reconcile(job):
    desired = job.spec.replicas
    actual  = store.count_tasks(job=job.name, alive=True)

    if actual < desired:
        for _ in range(desired - actual):
            store.create_task(job, status="pending")
    elif actual > desired:
        for task in pick_extras(job, actual - desired):
            store.mark_for_deletion(task)

while True:
    for job in store.jobs():
        reconcile(job)
    sleep(1)
```

*Look at what is wanted. Look at what exists. Do something that reduces the difference. Repeat for ever.* This is a **reconciliation loop**, and it is the most important idea in the system.

### Run it through a bad week

The power of it shows when you throw events at it, **and notice that the code never changes.**

| What happened | Desired | Actual | What the loop does |
|---|---:|---:|---|
| Monday, job created | 100 | 0 | Creates 100 |
| Tuesday, a machine dies with 3 copies | 100 | 97 | **Creates 3** |
| Wednesday, someone kills 5 copies by mistake | 100 | 95 | **Creates 5** |
| Thursday, traffic is up and replicas set to 150 | 150 | 100 | Creates 50 |
| Friday, sale over, set back to 100 | 100 | 150 | Removes 50 |
| Saturday, **the controller crashed for an hour** and two machines died meanwhile | 100 | 94 | It restarts, **looks, and creates 6** |

There is no "handle machine death" function, no "handle manual deletion" function and no "recover after my own crash" function. **One comparison covers all six rows**, including failures nobody anticipated.

### Why not react to events?

The design that most people reach for first is event-driven: *when a task-died event arrives, create a replacement.* It is instructive to see why that is worse.

- **An event can be lost.** The message saying that a task died is dropped. **You are at 99 copies for ever**, and nothing will ever notice
- **An event can arrive twice**, and you create two replacements
- **The controller can be down when events fire.** On restart, what did it miss?

Now the loop, under the same conditions. A lost event: the next pass counts 99 and fixes it. A duplicate: the count is already 100 and nothing is done. Downtime: the first pass after restart sees the truth.

The distinction has a name, borrowed from electronics:

> **Edge-triggered** systems act on a change. **Level-triggered** systems act on the current state. A level-triggered design recovers from missed events by itself.

The callout's sentence is this: *a missed event is fixed on the next pass.*

### In practice, both

Scanning everything every second would be wasteful with 300,000 tasks. So real controllers **watch** the store for changes, and use a change as a **hint to reconcile that job now**, plus a full resync every few minutes.

```python
for job_name in work_queue:            # fed by watch events + periodic resync
    reconcile(store.get_job(job_name)) # still compares full state
```

Events make it fast. **The comparison makes it correct.** The handler never trusts what the event said had happened, only what the store says now. It is the same pattern as the doorbell and cursor in file sync.

### Many small controllers

There is not one loop for everything. Each concern gets its own:

- One keeps **replica counts** right
- One performs **rolling updates**: move from v42 to v43, a few copies at a time, pausing if the new ones are unhealthy
- One maintains **load balancer membership**: the set of healthy copies should equal the set receiving traffic
- One **cleans up** resources whose owner was deleted

They do not call each other. **They communicate through the state store**, each reading what others wrote. You can add a new behaviour to the system by writing a new loop, which is why Kubernetes has thousands of third-party controllers.

### What the controller did not do

Look back at the code. When copies were missing, it created tasks with `status="pending"`. **It did not choose machines.** There are now 100 rows that say "a copy of checkout should run somewhere". Choosing where is a different problem, with its own component.

### Reading the diagram

A new box: **controllers**, with an arrow to the API server labelled *reconcile.* Note that it points at the API and not at any machine. Unplug the controllers box for an hour in your head, kill two machines during the hour, plug it back in and narrate the first second.

### What an interviewer will push on

*"A replica crashes. How does the system notice and replace it?"* A controller continuously compares desired replicas with actual ones and creates the difference. It's level-triggered, so it doesn't depend on receiving a crash event: missed or duplicated events and its own downtime are all handled by the next comparison. Watches are used only to make it prompt.

> **New words**
> - **Controller / reconciliation loop:** a process that repeatedly compares desired state with actual state and acts to close the gap.
> - **Level-triggered / edge-triggered:** acting on the current state / acting on the event of a change.

### Check yourself

**1. A controller wants 10 replicas and counts 12. What does it do?**
Removes two.

**2. The "task died" notification for one replica is lost. Why is the replica still replaced?**
The controller compares counts and does not depend on the notification. Its next pass finds one fewer than desired and creates a replacement.

## 3
### Tetris, with ten thousand boards

There are 100 pending copies of checkout, each needing **2 cores and 4 GB.** There are 10,000 machines, each already running some assortment of other things. **Which machine does each copy go on?**

That decision belongs to the **scheduler**, and it has a clean two-part structure.

### Part 1: filter

Throw out every machine that **cannot** run this task. These are yes-or-no questions.

```python
def feasible(task, node) -> bool:
    return (
        node.healthy
        and node.free_cpu    >= task.cpu
        and node.free_memory >= task.memory
        and task.needs_gpu   <= node.has_gpu
        and task.zone in (None, node.zone)
    )
```

Out go the full machines, the ones being repaired and the ones without the right hardware. Perhaps **2,300 of the 10,000 remain.**

### Part 2: score

Now rank the survivors. Any of them would work. **Which would be best?**

Take three candidates for our 2-core, 4 GB task:

```
              free cores   free memory   already has checkout?
machine A         30          120 GB               no
machine B          3            6 GB               no
machine C          8           20 GB          yes, 4 copies
```

What might we want?

- **Don't put all the eggs in one basket.** C already has four copies of checkout. If C dies, we lose five at once. **Score C down**
- **Don't waste space in awkward shapes.** Putting the task on B fills it neatly and leaves A's large space intact for something that needs 24 cores later. **Score B up**
- **Or, keep load even**, so that no machine runs hot. **That scores A up**

The last two pull in opposite directions, and both are real strategies with names: **bin packing** fills machines tightly, **spreading** balances them. Borg uses a mixture aimed at reducing *stranded* resources, such as a machine with 20 cores free and no memory left, which nothing can use.

```python
def score(task, node) -> float:
    fit     = packing_quality(task, node)          # 0…1, fewer stranded resources
    spread  = 1 / (1 + node.count_of(task.job))    # prefer nodes without siblings
    warm    = 1.0 if node.has_image(task.image) else 0.0
    return 0.5 * fit + 0.4 * spread + 0.1 * warm
```

(The `warm` term is a nice real one: **a machine that already has the container image starts the task in seconds**, without downloading 800 MB first.)

### Part 3: bind

Take the best, and **record the decision in the state store**: *task checkout-17 is assigned to machine B.* That is all the scheduler does.

```python
for task in store.watch_pending():
    candidates = [n for n in nodes if feasible(task, n)]
    if not candidates:
        mark_unschedulable(task, reasons=explain(task))
        continue
    best = max(candidates, key=lambda n: score(task, n))
    store.bind(task, best)
```

Note the branch for no candidates. **"Why is my job pending?" is the most common support question for any such system**, so the answer should be recorded: *0 of 10,000 machines fit: 9,940 insufficient memory, 60 unhealthy.*

### Who starts the process?

Not the scheduler. On every machine runs a **node agent**, the kubelet in Kubernetes and the Borglet in Borg. It watches for tasks bound to its machine, **pulls the image, starts the container** and reports back.

```
controller   "there should be a checkout-17"      writes: pending
scheduler    "checkout-17 goes on machine B"      writes: bound to B
node agent B "starting checkout-17"               writes: running
```

Three components, each doing one thing, **communicating only by writing to the store.**

### Making it fast enough

Do the naive arithmetic: scoring 2,300 feasible machines for each of 300,000 tasks is **700 million score computations.** After a big failure, thousands of tasks are pending at once and the scheduler becomes the bottleneck. The Borg paper describes the standard optimisations, and they are good to know:

| Technique | Idea |
|---|---|
| **Score caching** | A machine's score only changes when the machine or its tasks change. Keep it |
| **Equivalence classes** | 100 copies of checkout are identical. **Evaluate once for the class**, not 100 times |
| **Random sampling** | Do not score all 2,300. **Examine machines in random order and stop after a few hundred feasible ones.** The best of 300 is nearly as good as the best of 2,300 |

The last is the most transferable. **For many placement problems, a good answer quickly beats the best answer slowly.**

### Reading the diagram

New boxes: a **scheduler** marked *filter · score*, watching for pending tasks, and three **node agents** hanging off the API server. Follow one copy of checkout from the controller to a running process, and count who writes what. Notice that **no arrow goes from the scheduler to a machine.**

### What an interviewer will push on

*"How does the scheduler decide where to place a pod?"* Filter out nodes that can't run it, score the rest on packing, spreading and locality and bind the task to the best by writing to the store, after which the node's agent starts it. For scale, cache scores, group identical tasks and sample feasible nodes.

> **New words**
> - **Scheduler:** the component that assigns pending tasks to machines.
> - **Node agent:** a daemon on each machine that starts and monitors the tasks assigned to it.
> - **Bin packing:** placing items of different sizes into as few containers as possible.

### Check yourself

**1. A task needs 4 cores and 16 GB. A machine has 12 cores and 8 GB free. Does it pass the filter?**
No. It has enough CPU and not enough memory.

**2. Why is scoring a random sample of feasible machines usually acceptable?**
There are typically many good placements, so the best of a few hundred is nearly as good as the best of thousands, and it is found much faster.

## 4
### No room at the inn

It is 6:58 pm on the night of a festival sale. The checkout team raises its replicas from 100 to 160, and **60 new tasks go pending.** The scheduler looks for room.

**There is none.** Every machine is full, much of it with a data team's job that is recomputing last quarter's recommendations. That job would be equally happy finishing at 4 am.

A scheduler that says *"unschedulable, sorry"* to checkout, during a sale, while analytics runs, has failed at its job. **It needs to know that some work matters more than other work.**

### Priority

Every task declares a priority. Borg's bands, simplified:

| Priority | For | Example |
|---|---|---|
| **Production** | User-facing services | Checkout, search |
| **Batch** | Work with a deadline measured in hours | Recommendation training |
| **Best effort** | Work that can wait indefinitely | A researcher's experiment |

### Preemption

With priorities, the answer at 6:58 is straightforward. **The scheduler may evict lower-priority tasks to make room for a higher-priority one.**

```
machine 512, before                after

[ recs-training    8 cores ]       [ recs-training    4 cores ]
[ recs-training    4 cores ]       [ checkout-101     2 cores ]
[ search           4 cores ]       [ checkout-102     2 cores ]
free: 0                            [ search           4 cores ]
                                   
                                   recs-training (8 cores) → pending again
```

```python
def place_with_preemption(task):
    best = None
    for node in nodes:
        victims = cheapest_victims(node, task,
                                   below=task.priority)
        if victims is not None:
            if best is None or cost(victims) < cost(best[1]):
                best = (node, victims)
    if best:
        node, victims = best
        for v in victims:
            v.terminate(grace_seconds=30)
        store.bind(task, node)
```

Three details matter:

- **Only lower priority may be evicted.** Production never preempts production, or two services could evict each other in a loop
- **Choose the cheapest victims**: the fewest tasks, the lowest priority, the least work lost
- **Give notice.** A signal and 30 seconds, so that the training job can save a checkpoint and resume later from where it was

The evicted task **goes back to pending**, and the reconciliation loop from step 2 finds it a home when there is one, perhaps at midnight. Nothing special is needed.

### The bigger idea: lend what is reserved

Preemption solves the emergency. The second technique is where the money is.

Ask what checkout's 100 copies **actually use.** They each requested 2 cores, sized for the worst hour of the worst day. **On an ordinary Tuesday they use 0.6.**

```
checkout, ordinary Tuesday

reserved   ████████████████████  200 cores
used       ██████                 60 cores
                 idle:           140 cores, paid for, doing nothing
```

Multiply by every service in the company. **Most of the fleet is reserved and idle at the same time.**

So the cluster manager **lends the idle part to batch work.** It watches actual usage, and schedules batch tasks into the gap between what production reserved and what production is using. **When checkout's traffic rises and it needs its cores, the batch tasks are squeezed or evicted within seconds.** This is **overcommitment**, which Borg calls resource reclamation.

It is how an airline sells a seat that will probably be empty, with the crucial difference that **bumping a batch job to 4 am upsets nobody.**

One asymmetry to know: **CPU is compressible and memory is not.** A task short of CPU runs slower. A task short of memory **is killed.** So CPU can be lent aggressively and memory cautiously.

### Quantify it

The callout: **utilisation is the business case, so put a number on it.** This is a two-minute calculation that changes how the whole answer is received.

```
fleet                         10,000 machines
cost per machine              ₹25,000 a month        →  ₹25 crore a month

utilisation without lending   25%
utilisation with lending      50%

the same work now needs       5,000 machines
saving                        ₹12.5 crore a month    →  ₹150 crore a year
```

Even if the real gain is half that, **it pays for the team that builds the cluster manager many times over.** The Borg paper reports that separating production and batch into different clusters would have needed **20 to 30% more machines.** Saying *why* a company builds this, in money, is a staff-level move.

### Guard rails

Sharing machines has to stay fair and safe:

- **Quotas** per team, or everyone marks everything production
- **Isolation** on the machine, with cgroups, so a batch task cannot take memory or cache from checkout beyond its share
- **Disruption budgets**, so preemption does not take out too many copies of one batch job at once. That idea returns in the next step

### Reading the diagram

No new boxes. It is all policy inside the **scheduler.** Narrate 6:58 pm with the diagram: the controller creates 60 pending tasks, the scheduler finds no room, and then what is written to the store, in what order, until checkout has 160 copies running?

### What an interviewer will push on

*"The cluster is full and a critical service needs to scale up. What happens?"* The scheduler preempts lower-priority batch tasks, with a grace period, and they return to pending. More generally, batch work runs in capacity that production has reserved and isn't using, which raises utilisation a lot. Give the saving in machines.

> **New words**
> - **Preemption:** evicting a lower-priority task to make room for a higher-priority one.
> - **Overcommitment:** scheduling work into capacity that is reserved by other tasks but not currently used.
> - **Utilisation:** the share of available resources that is actually being used.

### Check yourself

**1. A batch task and a production service both want the last 4 free cores on a full cluster. Who gets them?**
The production service. The batch task stays pending or is preempted.

**2. Why is it safer to overcommit CPU than memory?**
A task that gets less CPU than it wants slows down. A task that cannot get the memory it needs is killed.

## 5
### Machine 4,117 has stopped talking

Node agents report in every few seconds. **Machine 4,117 last reported 45 seconds ago.** It was running 30 tasks, including three copies of checkout.

The obvious response: it is dead, so recreate its 30 tasks elsewhere.

### It might not be dead

List what produces the same silence:

- The machine **lost power.** Its tasks are gone
- The **network switch** above it is rebooting. **Its tasks are running perfectly and serving users**
- The **node agent crashed** and will be restarted in 20 seconds. **Its tasks are running perfectly**
- The machine is **extremely overloaded** and too busy to report

In three of the four, **the tasks are fine.** And acting wrongly has a price. If we immediately recreate everything: we do a lot of work for nothing, and for some tasks **there are now two copies running where there must be one**, which for a task that owns a lock or writes to a file is worse than zero.

### So wait, then act

The response is staged by time:

```
   0 s   last heartbeat
  40 s   mark the machine UNREACHABLE
         → schedule nothing new on it
         → remove its tasks from load balancers
   5 min still silent: mark it LOST
         → create replacements for its tasks
  later  it comes back
         → tell its agent to kill the tasks that were replaced
```

Read what each stage costs if we are wrong. **The first two actions are cheap and reversible**: not placing new work and not sending it traffic harm nothing if the machine is back in a minute. **The expensive action waits longer.** Matching the delay to the cost of being wrong is the principle.

For a task where two copies would be dangerous, waiting is not enough by itself, since the old one may still be alive on the far side of a partition. **Such tasks need a lease or fencing token**, from the locks and leases lesson, so that the old copy cannot act.

### Replace at a limited rate

Now a whole **rack** loses its switch: 40 machines, 1,200 tasks, silent at once. After five minutes, the controllers would create 1,200 tasks simultaneously.

That is a second incident: **1,200 image downloads, 1,200 processes starting, 1,200 services opening connections to the same databases in the same ten seconds.** So replacements are **rate limited**, say a hundred a minute, with production tasks first.

### Disruption budgets

There is another source of missing copies, which is us. **Machines are deliberately taken down all the time**, for kernel upgrades and repairs. Automation that drains machines one after another could, with bad luck, **evict every copy of one service in the same ten minutes.**

So each service states how much disruption it can take:

```yaml
disruption_budget:
  min_available: 90        # of 100 replicas
```

and anything that **voluntarily** removes tasks must ask first:

```python
def may_evict(task) -> bool:
    job = task.job
    healthy = store.count_tasks(job=job.name, healthy=True)
    return healthy - 1 >= job.budget.min_available
```

With 93 copies healthy, an upgrade may evict three and then **must wait until replacements are up** before touching a fourth. A budget does not stop a power failure. It stops our own automation from piling on top of one.

### The case that matters most

Now the callout, which is the best thing to say in this part of an interview.

At 11:20 one morning, **5,200 of 10,000 machines are reported unreachable within the same minute.**

Run the policy as written so far. Mark them lost. **Create replacements for 150,000 tasks.** Schedule them onto the 4,800 remaining machines, which cannot hold them. Preempt everything of lower priority. When the "dead" machines reappear, **kill all 150,000 tasks on them.**

Now ask: **what is more likely, that half the fleet lost power in the same minute, or that something is wrong with our ability to hear from it?** A bad certificate on the API server, a firewall rule, a bug in the latest release of the node agent's protocol. **Overwhelmingly, the second.** And in that case every machine is fine, every service is serving users, and **the only threat to the company is the cluster manager's reaction.**

So the last rule:

```python
def on_tick():
    unreachable = store.count_nodes(state="unreachable")
    if unreachable > 0.10 * store.count_nodes():
        alert("over 10% of nodes unreachable; automatic repair halted")
        return                     # do nothing. wait for a human
    repair_lost_nodes()
```

> **If a large share of the fleet looks dead, suspect your own control plane and stop.**

It is a general property of automation that acts on absence of information: **past a threshold, the right action is no action.** Kubernetes has a version of this, slowing evictions when many nodes in a zone are unhealthy.

### Reading the diagram

The same boxes. Cut the arrow to **node agent 2** and narrate the first 40 seconds and then minute five. Now cut **all three** arrows to the node agents at once, and narrate again. If your two narrations are the same, look at the last section once more.

### What an interviewer will push on

*"A node stops reporting. Do you reschedule its pods immediately?"* No. It may only be unreachable. Stop sending it work and traffic first, replace its tasks after a timeout, rate limit replacements and respect disruption budgets for voluntary evictions. And if a large fraction of nodes look dead at once, halt automated action, because the control plane is the likelier fault.

> **New words**
> - **Disruption budget:** the minimum number of healthy replicas that must remain while tasks are removed voluntarily.
> - **Control plane:** the components that manage the cluster, as opposed to the tasks that serve traffic.

### Check yourself

**1. A service has 20 replicas, a budget of at least 18 available and currently 19 healthy. How many may an upgrade evict now?**
One. Evicting a second would leave 17.

**2. 60% of nodes are suddenly reported unreachable. What should the cluster manager do?**
Halt automatic rescheduling and alert a human. A monitoring or control plane fault is far more likely than that many simultaneous machine failures.

## 6
### The manager is off sick

At 2:05 am, a bad certificate expires. **The API server rejects every connection.** Controllers cannot reconcile, the scheduler cannot schedule and node agents cannot report. **The entire control plane is down, and stays down for three hours.**

How many customers notice?

**In a well-designed cluster manager: none.**

### Why

Trace a customer's request to checkout, at 3 am, and list what it touches:

```
customer ──▶ load balancer ──▶ checkout task on machine B ──▶ database
```

**The API server is not on that path. Nor is the scheduler, nor any controller, nor the state store.** The checkout process is an ordinary process, running on an ordinary machine, answering requests. Nobody has told it to stop.

And the node agent on machine B, which started it, behaves deliberately when it loses contact: **it keeps running what it was last told to run.** It keeps a copy of its assignments on local disk. If checkout crashes at 3:20, **the agent restarts it, locally, without asking anybody.** If the machine reboots, the agent comes up, reads its disk and starts its 30 tasks again.

```python
def agent_loop():
    desired = disk.load_assignments()
    while True:
        try:
            desired = api.assignments_for(me, timeout=5)
            disk.save(desired)
        except Unreachable:
            pass                    # keep the last answer we had
        ensure_running(desired)     # start missing, restart crashed
        sleep(5)
```

Read the `except`. **The most important line in the agent is the one that does nothing.** A version that treated "I can't reach the API" as "I have no tasks" would stop every service in the company at 2:05.

### Two planes

The division has standard names, and using them makes this easy to discuss:

- The **control plane** decides what should run: API server, store, scheduler, controllers
- The **data plane** does the running: machines, node agents, the tasks themselves and the load balancers

> **The data plane must keep working when the control plane does not.** This is sometimes called **static stability.**

### What is lost, and what is not

Be precise, because "nothing breaks" is not true either:

| During a three-hour control plane outage | Works? |
|---|:---:|
| Running services keep serving | **Yes** |
| A task crashes and is restarted on the same machine | **Yes** |
| A machine reboots and its tasks come back | **Yes** |
| Deploy a new version | **No** |
| Scale up for a traffic spike | **No** |
| **A machine dies, and its tasks are replaced elsewhere** | **No** |
| A job that was pending gets scheduled | **No** |
| Roll back a bad deploy from 2:00 | **No** |

The summary is the step's last sentence: **you lose changes, not service.** It is a serious incident, because the ability to respond to anything else is gone and capacity erodes as machines fail. It is not an outage.

### The dependencies that would ruin it

The property is easy to lose by accident, one reasonable decision at a time. Each of these puts the control plane onto the data path:

- **Services discover each other by querying the API server per request.** Now 2:05 takes down all traffic. Endpoints must be cached locally
- **Load balancers drop backends they cannot get fresh health for.** At 2:05 they remove everything. They must keep the last known set
- **Credentials for tasks are short-lived and issued by the control plane**, with a one-hour expiry. At 3:05, tasks can no longer talk to the database. Lifetimes must comfortably exceed a plausible outage
- **DNS for the cluster runs on the cluster and needs the API to answer**

In a design review, the question that finds all of them is the same: **"suppose the control plane has been gone for six hours. Does this still work?"**

### And make the control plane unlikely to fail

Degrading well is not a reason to skip the ordinary work:

- **Three or five replicas** of the store, in different failure domains
- **Several API servers** behind a load balancer. They are stateless
- **One active scheduler and controller set, with standbys** that take over through a lease
- **Backups of the store, with restores that have been rehearsed.** Losing the store is the one failure that does not fix itself
- Alerts on the boring killers: **certificate expiry**, store disk usage

### Coming back

One last detail, at 5:05 when the certificate is fixed. **Ten thousand agents reconnect at once, and the controllers see three hours of accumulated differences.** Agents reconnect with jitter, and the controllers work through the backlog at their normal rate limits. And the rule from the previous step matters now: **in the first minutes, most nodes look as if they have not reported for three hours.** A controller that concludes they are all lost would turn the recovery into the real outage. It waits to hear from them first.

### Reading the diagram

The same boxes. Draw a horizontal line across the diagram with the **API server, store, controllers and scheduler** above it and the **node agents** below. Put your hand over everything above the line. **What is still happening below it?** Say three things that are, and three that are not.

### What an interviewer will push on

*"The Kubernetes control plane goes down. What happens to running applications?"* They keep running. Node agents keep their last assignments and restart crashed containers locally. You lose deploys, scaling and rescheduling after node failures. The design rule is that nothing on the request path may depend on the control plane.

> **New words**
> - **Data plane:** the components that actually run workloads and carry traffic.
> - **Static stability:** the property that a system keeps operating in its current state when the components that change that state are unavailable.

### Check yourself

**1. The API server is down and a container crashes on a healthy machine. Is it restarted?**
Yes. The node agent restarts it from its locally stored assignments.

**2. The API server is down and a machine is destroyed. Are its tasks moved to other machines?**
No. Rescheduling is a control plane action, so it waits until the control plane returns.

## 7
### How big may a cluster get?

The company grows. There are now **200,000 machines.** A natural idea: one cluster manager, one giant cluster, everything in it. Maximum flexibility, and any job can use any machine.

This last step is about why that is a bad idea, and what is done in its place.

### Problem 1: the control plane stops keeping up

Everything in the design has a cost that grows with the size of the cluster.

```
                         10,000 machines      200,000 machines

heartbeats                  ~1,000 /s            ~20,000 /s
tasks in the store            300,000              6 million
machines to filter per task    10,000              200,000
watch events to fan out       modest               enormous
full resync after restart     minutes              hours
```

The state store is a consensus group, **which does not get faster by adding machines to it.** At some size, the API server is slow, scheduling a task takes a minute and recovering from a controller restart takes all morning. Kubernetes publishes a tested limit of **5,000 nodes per cluster.** Borg's cells were typically around 10,000 machines.

### Problem 2: the blast radius is everything

The second problem is more important, and it is about mistakes. List the ways in which a single control plane can be wrong:

- An engineer applies a config with a typo in a selector, **and it matches every task**
- A new version of the scheduler has a bug that **preempts production work**
- A controller with a bug decides that all replica counts are **zero**
- The state store is corrupted
- **A certificate expires**

In one giant cluster, **each of these happens to all 200,000 machines, at the same moment.** Every service the company has, in one afternoon, from one mistake. And there is nowhere to fail over *to*, because everything is inside it.

### Cells

So the fleet is divided into **cells**: independent clusters, **each with its own API server, its own store, its own scheduler and its own controllers.**

```
region: mumbai                          region: singapore

┌─ cell m1 ───────┐ ┌─ cell m2 ───────┐  ┌─ cell s1 ───────┐
│ control plane   │ │ control plane   │  │ control plane   │
│ 10,000 machines │ │ 10,000 machines │  │ 10,000 machines │
└─────────────────┘ └─────────────────┘  └─────────────────┘
        ✗ bug here          unaffected           unaffected
```

A bad scheduler release in m1 is **m1's incident.** m2 and s1 do not know it happened.

Both problems are solved by the same move:

| | One giant cluster | **20 cells of 10,000** |
|---|---|---|
| Control plane load | 200,000 machines | **10,000 each** |
| Worst bad change | **Everything** | **5% of the fleet** |
| Store corruption | Everything | One cell |
| Try a new manager version | On the whole company | **On one small cell first** |
| Any job can use any machine | Yes | **No.** The price |

### Running a service across cells

For the last row to be acceptable, a service that matters **runs in several cells at once**, sized so that it survives losing one.

```
checkout needs 300 copies at peak

  cell m1   150 copies
  cell m2   150 copies
  cell s1   150 copies
  ── lose any one cell: 300 copies remain ──
```

Traffic is spread by a load balancing layer above the cells. This is N+1 planning, with a cell as the unit.

### What you give up

It is worth stating the costs plainly:

- **Fragmentation.** Cell m1 may be full while m2 is half empty, and a job in m1 cannot borrow from m2. Some utilisation is lost, which is why cells are not made small: **the Borg paper found that splitting into smaller cells needs noticeably more machines**
- **More things to operate.** Twenty control planes to upgrade and monitor, which demands good automation
- **A layer above** to decide which cell a new service goes to

So the size is a genuine trade: **large enough to pack well, small enough that losing one is survivable.** Around five to ten thousand machines is where several large companies have landed.

### The trap in the layer above

Now the callout: **a global control plane is a global outage waiting to happen.**

Having made twenty independent cells, the natural next step is a convenient tool on top: *one place to deploy to all cells, one place to change quotas, one button for everything.* **Look at what that has done.** Every typo that the cells protected against can be typed once, into the tool, **and applied to all twenty.** We have rebuilt the giant cluster one level up.

So whatever spans cells must respect them:

- **It never acts on all cells at once.** Changes go to one cell, wait, then the next, with health checks between them
- **It is not on the critical path.** If it is down, each cell carries on and can be operated directly
- **It does little.** Placement suggestions and dashboards, and as few writes as possible

It is the staged rollout from the config lesson, with cells as the stages.

### The whole answer, in one minute

> "Users submit desired state to an API server backed by a consensus store. Controllers reconcile it, level-triggered, so failures and missed events heal on the next pass. A scheduler filters and scores machines and binds tasks, and an agent on each machine runs them. Priorities allow preemption, and batch borrows unused production reservations, which is where the savings are. Unreachable nodes are handled slowly, with disruption budgets and a halt if too many vanish. Running tasks don't depend on the control plane, and at scale I'd split into cells of about ten thousand machines to bound both load and blast radius."

### Reading the diagram

The diagram shows one of these. **Draw it three times, side by side**, with no arrows between the three. Then introduce a bug into the scheduler box of the first, and point at everything that is affected. Finally, add one box above all three called "deploy to all", and say why you are nervous.

### What an interviewer will push on

*"Would you run one Kubernetes cluster for the whole company?"* No. Control plane cost grows with cluster size and, more importantly, a single control plane makes every mistake global. I'd run many cells of a few thousand to ten thousand nodes, place critical services in several and make sure any tooling that spans them rolls out one cell at a time.

> **New words**
> - **Cell:** an independent cluster with its own control plane, used as a unit of scale and failure isolation.
> - **Blast radius:** how much of a system is affected by a single failure or mistake.

### Check yourself

**1. A fleet is split into 10 equal cells. A bug corrupts one cell's state store. What share of the fleet is affected?**
About a tenth.

**2. A service needs 200 replicas at peak and runs in 3 cells. How many should each cell hold to survive the loss of any one cell?**
100, so that the two remaining cells provide 200.

**3. Why is a tool that applies a change to all cells simultaneously dangerous?**
It removes the isolation that cells provide. One mistake reaches every cell at once, so changes should go cell by cell with health checks between.
