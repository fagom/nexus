## 1
### Two people, one spreadsheet cell

A shop has **one pair of headphones left.** Two customers press Buy at the same moment, and their requests are handled by two different servers.

```
server A                       server B
read stock      → 1
                               read stock      → 1
1 > 0, so sell
                               1 > 0, so sell
write stock = 0
                               write stock = 0
```

Each server ran correct code. **The shop has sold one pair of headphones twice.**

The problem is the gap between reading and writing. Each server looked, decided and acted, and **the other one acted inside that gap.** This is a **race condition**, and it exists whenever two processes read, modify and write the same data.

### Inside one program, this is easy

If A and B were two threads in the same process, you would use a **mutex**, short for mutual exclusion. It is the lock on a bathroom door: one person inside, others wait.

```python
with lock:
    stock = read_stock()
    if stock > 0:
        write_stock(stock - 1)
```

But A and B are **two programs on two machines.** They share no memory, so a mutex in A means nothing to B.

### So put the lock somewhere both can see

A **distributed lock** is a lock held in a third place that all clients can reach: a **lock service.**

```
1.  A → lock service:  "may I have the lock on headphones?"   yes
2.  B → lock service:  "may I have the lock on headphones?"   no, A has it
3.  A reads stock (1), sells, writes stock = 0
4.  A → lock service:  "I'm done"
5.  B → lock service:  "may I now?"                           yes
6.  B reads stock (0). Sold out
```

The first version anyone builds uses Redis, and fits in two lines:

```python
got = redis.set("lock:headphones", my_id, nx=True)  # nx: only if absent
...
redis.delete("lock:headphones")
```

`nx` means *set this only if it does not exist*, so only one client can succeed.

### The first hole appears immediately

**What if A takes the lock and then crashes?** It never reaches the `delete`. The key stays for ever, and **nobody can buy headphones again until a human notices.**

In a single process this never came up: if the process dies, its mutexes die with it. Across machines, **the holder can disappear while its lock remains.**

The standard fix is to give the lock an expiry time:

```python
got = redis.set("lock:headphones", my_id, nx=True, px=10_000)  # 10 seconds
```

Now a crashed holder blocks others for at most ten seconds. **A lock with an expiry is called a lease**: you are lent it for a while, and it comes back by itself.

That fix is necessary. It also introduces a much worse problem, which is the next step, and which a large amount of production code gets wrong.

### Where these are used

So that the examples stay concrete:

- **Only one server should run the nightly billing job**
- **Only one server should be the leader** that accepts writes for a shard
- **Only one worker should re-encode this video**
- **Only one deploy should be modifying this cluster**

Notice that they are not equally serious. Two servers re-encoding the same video wastes some CPU. **Two servers running billing charges customers twice.** Hold that distinction. Step 7 builds on it.

### Reading the diagram

Four boxes: **client A**, **client B**, a **lock service** and a **protected store.** Look at the arrows carefully, because the whole lesson is in them. There is an arrow from each client to the lock service, *acquire*, **and a separate arrow from each client to the store, *write*.** The write does not pass through the lock service. **Nothing in this picture physically stops B from writing while A holds the lock.** Remember that.

### What an interviewer will push on

*"How would you make sure only one server processes this at a time?"* Start with a lock in a shared service, acquired atomically, with an expiry so a crashed holder doesn't block for ever. Then immediately raise that expiry creates a new problem, a holder that outlives its lease, and ask how bad it would be if two clients held it.

> **New words**
> - **Race condition:** a bug in which the result depends on the timing of concurrent operations.
> - **Distributed lock:** a lock held in a shared service so that processes on different machines can exclude each other.
> - **Lease:** a lock that expires automatically after a set time unless renewed.

### Check yourself

**1. Why can't an ordinary mutex prevent two servers from selling the same item?**
A mutex lives in one process's memory. The other server is a different process and never sees it.

**2. A client acquires a lock with no expiry and then loses power. What happens?**
The lock is never released, and every other client is blocked until someone removes it manually.

## 2
### The holder that doesn't know

We have a lease: the lock expires after 10 seconds. Read this timeline slowly. It is the most important thing in the lesson.

```
time   client A                 lock service        client B         store
────   ──────────────────────   ──────────────────  ───────────────  ────────
 0 s   acquire                  A holds, until 10                    v0
 1 s   read record, compute
 2 s   ┌─ FROZEN ─────────┐
       │  (garbage        │
10 s   │   collection)    │     lease expires
11 s   │                  │     B holds, until 21   acquire. ok
12 s   │                  │                         write            v1 (B's)
13 s   │                  │                         release
15 s   └──────────────────┘
15 s   wake up.
       "I hold the lock."
       write                                                         v2 (A's) ✗
```

At 15 seconds, **A overwrote B's work.** Two clients acted as the lock holder. B's update is gone, and no error was raised anywhere.

### Check each party. Who made a mistake?

- **The lock service?** No. It expired the lease on time and granted it to B, exactly as designed
- **B?** No. It held a valid lease and wrote while holding it
- **A?** It acquired properly. It intended to finish in under 10 seconds. **It was simply not running between 2 and 15**, and it has no memory of that time passing

From the inside, a frozen process experiences nothing. **One line of its code ran at second 2 and the next line ran at second 15.**

### Is a 13-second freeze realistic?

This is the usual objection, and the callout answers it. Processes stop, routinely, for reasons that have nothing to do with their code:

| Cause | How long it can last |
|---|---|
| **Garbage collection**, a full pause in Java or Go under memory pressure | Hundreds of ms, occasionally tens of seconds |
| **Swapping**, the OS moved the process's memory to disk | Seconds |
| **VM migration**, the cloud provider moved the machine | Seconds |
| **CPU throttling**, the container used up its quota | Hundreds of ms, repeatedly |
| A slow disk the process is blocked on | Seconds to minutes |
| Someone attached a debugger | As long as their lunch |

And the freeze need not be in A at all. **A can send its write at second 2, and the network can deliver it at second 15.** A delayed packet produces the identical result with a perfectly healthy client.

### The fixes that don't work

It is worth trying them, because each will be suggested.

**"Check that I still hold the lock before writing."**

```python
if lock.is_mine():
    # ← the 13-second freeze happens here
    store.write(record)
```

The pause can fall between the check and the write. **Moving the check closer makes the window smaller and never closes it.**

**"Make the lease longer."** With a 60-second lease, a 61-second pause does it. And now a client that really crashes blocks everybody for a minute. **You have made the common case worse to make the rare case rarer.**

**"Renew the lease from a background thread."** A garbage collection pause stops that thread too. And if only the main thread is stuck, the background thread will cheerfully keep the lease alive for a client that is doing nothing.

**"Have the client check the clock."** A compares the current time with the expiry before writing. It is the first fix again, with a clock that may itself be wrong.

### State the conclusion

> **A client can never be sure that it still holds an expiring lock.** By the time it acts on the belief, the belief may be out of date.

That is not a bug in any library. It follows from two things: the lock can be taken away without the holder's cooperation, and the holder can be delayed for an arbitrary time.

So there is a choice. Locks without expiry are blocked for ever by a crash. **Locks with expiry can have two holders.** Since we need the expiry, **the fix cannot be on the client's side.** Something else has to refuse A's write at second 15.

Look back at the diagram for who could do that. Only one box sees that write.

### Reading the diagram

The same four boxes as before. Act out the timeline with a finger on each arrow. **At second 15, A's write travels along the arrow from A to the protected store, and never goes near the lock service.** That is why no amount of cleverness in the lock service can prevent this, and it points at where the fix must go.

### What an interviewer will push on

*"You take a Redis lock with a 10-second TTL, do some work and write to the database. Is that safe?"* No. Walk the pause: the client freezes past the TTL, another client acquires and writes, then the first wakes and overwrites it. Checking the lock before writing doesn't help, because the pause can fall after the check. The resource has to reject stale writers.

> **New words**
> - **Process pause:** a period during which a process does not execute, for example because of garbage collection, without the process being aware of it.
> - **Time-of-check to time-of-use:** a bug in which a condition is verified and then changes before the action that relies on it.

### Check yourself

**1. A client checks that its lease has 5 seconds left and then pauses for 8 seconds before writing. Is the write safe?**
No. The lease expired during the pause, and another client may hold the lock by the time the write happens.

**2. Why doesn't increasing the lease duration fix the problem?**
A pause longer than the new duration causes the same failure, and a crashed holder now blocks other clients for longer.

## 3
### Take a ticket

At a government office, you pull a numbered ticket from a machine. 41, then 42, then 43. **The numbers only go up.** That is the entire fix.

### The mechanism

Every time the lock service grants the lock, **it also hands out a number one higher than the last.** This number is called a **fencing token.**

The client **sends the token with every write.** And the store does one simple thing: **it remembers the highest token it has seen and refuses anything lower.**

### Replay the disaster

Same timeline, same 13-second freeze.

```
time   client A            lock service      client B         store
────   ──────────────────  ────────────────  ───────────────  ─────────────────
 0 s   acquire             grant, token 33                    highest: 32
 2 s   ┌─ FROZEN ───────┐
10 s   │                │  lease expires
11 s   │                │  grant, token 34   acquire
12 s   │                │                    write, token 34  34 ≥ 32. accept
       │                │                                     highest: 34
15 s   └────────────────┘
15 s   write, token 33                                        33 < 34. REFUSED ✓
```

At 15 seconds, A does exactly what it did before. **It still believes that it holds the lock. It is still wrong. And it no longer matters**, because the store says no.

### In code

The check belongs in the same atomic operation as the write. With a SQL database, it is one extra condition:

```sql
UPDATE products
SET    stock = :new_stock,
       fence = :token
WHERE  id    = 'headphones'
AND    fence <= :token;
-- 0 rows updated: a newer holder has been here. I am stale
```

```python
def sell(token):
    rows = db.execute(SELL_SQL, new_stock=0, token=token)
    if rows == 0:
        raise LostLock("another client has taken over; abandoning")
```

Read the `WHERE`. **Comparing and writing happen in one statement, inside the database.** There is no moment between them in which a pause could slip.

(`<=` and not `<`, so that the legitimate holder can make several writes with the same token.)

### Why this works when the other fixes didn't

The failed fixes in the last step all asked the **client** to determine whether it was still entitled to write. **This asks the resource**, at the moment of writing.

It does not depend on:

- **How long A was frozen.** A second or an hour
- **What A's clock says.** No clocks are compared
- **How slow the network was.** A packet delayed by ten minutes carries token 33 and is refused
- **A behaving well.** Its opinion is not consulted

It depends on exactly two things: **the numbers go up with every grant, and the resource checks them.**

### What each part provides

This pairing is worth memorising, because it is the clearest way to explain the design:

| | Provides | Without it |
|---|---|---|
| **The lease** | **Liveness**: a dead holder is eventually replaced | A crash blocks everyone for ever |
| **The fencing token** | **Safety**: a replaced holder cannot do damage | A paused holder corrupts data |

*Liveness* means something good eventually happens. *Safety* means nothing bad ever happens. **You need both, and they come from different mechanisms.**

### You already know this shape

It appears all over, under different names:

- **The term number** in Raft. A deposed leader's messages carry an old term and are rejected
- **The term on a scheduler shard**, in the job scheduler lesson
- **A version column** for optimistic concurrency: `WHERE version = 7`
- **ETags** in HTTP: `If-Match` on a PUT

All of them are: *carry a number that says what you knew, and let the receiver refuse if the world has moved on.*

### The catch

One honest limitation, and interviewers often go there. **The resource has to take part.** If A's write is a SQL update, adding a condition is easy. If A's action is **sending an email, or calling a payment API that knows nothing of tokens**, there is nobody on the far side to refuse.

For those, fencing is not available, and you need something else, usually an **idempotency key** that makes the second attempt harmless. A lock alone, however good, cannot make a non-participating system safe.

### Reading the diagram

A new box: **token counter**, attached to the lock service. And the meaning of the arrows from the clients to the store has changed, although they look the same: **each now carries a number.** Re-run the freeze on the diagram and point to the box that says no at second 15. It is the protected store.

### What an interviewer will push on

*"How do you fix the paused-client problem?"* Fencing tokens. The lock service returns a monotonically increasing number with each grant, the client includes it in every write and the resource atomically rejects writes with a token lower than one it has already seen. Add the caveat that the resource must support the check.

> **New words**
> - **Fencing token:** a number that increases with every grant of a lock and is checked by the protected resource to reject stale holders.

### Check yourself

**1. The store has seen token 57. A write arrives with token 55. What happens?**
It is rejected. A newer holder has already written, so the sender's lock is out of date.

**2. Why must the token comparison happen in the same atomic operation as the write?**
If they were separate, a newer write could land between the check and the stale client's write.

## 4
### Who guards the guard?

The design now rests on two promises from the lock service:

1. **At most one client is granted a lock at a time**
2. **Token numbers only go up**

So look hard at the lock service itself.

### One server

If it is a single machine, it is correct and it is a single point of failure. **When it is down, nobody can acquire anything**: no billing run, no leader election, no deploys.

### Two servers, naively

So add a standby and replicate to it asynchronously, as one would with a cache. This is the common Redis setup. Now follow it:

```
1.  A asks the primary for the lock.     granted, token 33
2.  primary replies to A
    ── before this is replicated, the primary crashes ──
3.  the standby is promoted. it has never heard of step 1
4.  B asks the new primary.              "free!"  granted, token 33
```

Read step 4 twice. **Both promises broke at once.** Two clients hold the lock, **and they hold the same token**, so fencing cannot tell them apart either.

A failover handed the lock out twice. **The availability mechanism destroyed the property the service exists to provide.**

### A grant must survive before it is announced

What went wrong is step 2: **the client was told "granted" while the fact existed on one machine only.** The fix is to not answer until the grant is safely in several places, and to make sure that any future leader knows it.

That is precisely what a **consensus protocol** does. Run the lock service as **five replicas using Raft or Paxos**, and treat every grant as an entry in their replicated log.

```
A: "lock headphones, please"
      │
      ▼
   leader ──▶ appends:  #9001  grant headphones to A, token 33
      │
      ├──▶ replica 2   stored ✓
      ├──▶ replica 3   stored ✓        3 of 5 have it: COMMITTED
      ├──▶ replica 4   …
      └──▶ replica 5   …
      │
      ▼
   only now: "granted, token 33"  ──▶ A
```

### Replay the crash

- **The leader dies right after replying to A.** The grant is on at least three replicas. A new leader needs votes from three of five, **and any three include at least one replica that has the grant.** The new leader knows A holds the lock. B is told to wait
- **The leader dies before the grant reached a majority.** **Then A was never told "granted".** Its request fails and it retries. No harm
- **A network split leaves the old leader with one other replica.** It cannot reach three, **so it cannot grant anything.** The other side elects a leader and carries on

And the token counter is part of the replicated state, so **it continues from 33 to 34 under the new leader.** A convenient choice is to use **the log position itself as the token**, since it already increases with every entry.

### This is why etcd and ZooKeeper exist

You would not build this from scratch. The systems built for it:

| System | Protocol | Token you can use |
|---|---|---|
| **etcd** | Raft | The key's revision number |
| **ZooKeeper** | Zab | The `zxid`, or a node's sequence number |
| **Chubby**, Google's | Paxos | A "sequencer" |
| Consul | Raft | A modify index |

With etcd, acquiring is a transaction, and the revision comes back with it:

```python
lease = etcd.lease(ttl=10)
ok, resp = etcd.transaction(
    compare=[etcd.transactions.create("locks/headphones") == 0],
    success=[etcd.transactions.put("locks/headphones", me, lease)],
    failure=[],
)
token = resp[0].header.revision if ok else None
```

### What about Redis and Redlock?

It comes up, so it helps to have a balanced answer. **Redlock** acquires the lock on a majority of independent Redis servers. It improves availability over a single Redis. Its well-known criticism, from Martin Kleppmann, is that it relies on timing assumptions for safety **and provides no fencing token**, so the pause from step 2 still defeats it.

The fair summary: **Redis locks are fine where two holders would merely waste work. Where two holders would corrupt data, use a consensus-backed service and fencing.**

### What it costs

- **A grant takes a majority round trip and a disk write**: a few milliseconds in one region. Fine for locks held for seconds. Wrong for locking a row on every web request
- **Without a majority, no locks are granted.** Losing 2 of 5 replicas is fine. Losing 3 stops the service, by design
- **It is critical infrastructure.** Keep its load low: coarse locks, held for a while, by few clients

### Reading the diagram

Two new boxes: **replica** and **replica**, behind the lock service. Grant A the lock, then delete the box that granted it. **Who answers B, and what do they say?** Trace why they are able to say it.

### What an interviewer will push on

*"Your lock service fails over to a replica. Can two clients get the lock?"* With asynchronous replication, yes: the grant may not have reached the replica that takes over. That's why the service should commit each grant through Raft or Paxos before answering, so any new leader has it, and derive fencing tokens from the replicated log.

> **New words**
> - **Failover:** switching to another server when the current one fails.
> - **Majority commit:** treating a change as durable only after more than half the replicas have stored it.

### Check yourself

**1. A lock service has 5 replicas and 2 are down. Can it grant locks?**
Yes. Three remain, which is a majority.

**2. Why must a grant be replicated to a majority before the client is told it succeeded?**
Otherwise the server could crash and a new leader, unaware of the grant, could give the same lock to another client.

## 5
### Ten thousand locks, one dead client

A real client rarely holds one lock. A storage server might hold **locks on 10,000 shards it is responsible for.** Each is a lease, expiring in 10 seconds.

Think about keeping them.

```
10,000 locks × renew every 3 s  =  ~3,300 renewals per second
                                   from ONE healthy client
× 500 clients                   =  1.6 million per second
```

Every one is a write through the consensus log. **The lock service would spend its entire life hearing "still here".** And the renewals are redundant: all 10,000 are saying the same thing, which is *this client is alive.*

### So renew the client, not the locks

Introduce one object between them: a **session.**

- A client opens **one session**, with a timeout
- It keeps the session alive with **one heartbeat**
- **Locks are attached to the session**

```
session 8812   client: storage-07   timeout: 10 s
  ├── lock shard/1
  ├── lock shard/2
  ├── ...
  └── lock shard/10000
```

The client sends one small message every few seconds. **If the session expires, all of its locks are released together.**

```python
with lockservice.session(ttl=10) as s:     # heartbeats in the background
    for shard in my_shards:
        s.acquire(f"shard/{shard}")
    serve()
# leaving the block, or dying, releases all of them
```

The cost of liveness is now **per client and not per lock.** 500 clients send about 170 heartbeats a second in total.

It is also the right semantics. **The question was never "is lock 4,117 still wanted?" It was "is that machine still there?"** ZooKeeper calls these sessions, with *ephemeral nodes* attached. etcd calls them leases, with keys attached. Chubby calls them sessions, with KeepAlives.

### Choosing the timeout

One number controls a real trade-off:

| Session timeout | A client really crashes | A client hiccups for 5 s |
|---:|---|---|
| 2 s | Its work resumes elsewhere in 2 s | **It loses all 10,000 locks**, for nothing |
| **10 s** | 10 s of unavailability | **It survives** |
| 60 s | **A minute during which nobody serves its shards** | It survives |

Ten seconds or so is a common middle. And it can be tuned for liveness alone, **because safety is being provided by fencing tokens.** A session that expires too eagerly is disruptive. It is not incorrect.

### The awkward moment: the lock service fails over

Now a case that would otherwise be nasty. **The lock service's own leader crashes.** Electing a new one takes, say, 4 seconds. During those 4 seconds, **nobody's heartbeats are answered.** Then the new leader comes up, and has not heard from any client for over 4 seconds.

If it applied the timeouts naively, **it could declare hundreds of healthy sessions dead at once** and release every lock in the company, because of its own election. A brief control plane blip would become a stampede of failovers in every system that uses it.

So there is a **grace period**, on both sides.

- **The new leader** extends all existing sessions by a full timeout when it takes over, before expiring anything. *"I wasn't listening, so I won't hold your silence against you"*
- **The client**, when its heartbeats go unanswered, does not immediately assume that all is lost. It enters a state called **jeopardy**: it **stops doing new work under its locks**, keeps trying to reach the service and waits up to the grace period. If a leader answers and the session still exists, it carries on. If not, it gives everything up

```
heartbeat ok      SAFE        work normally
      │ no reply
      ▼
heartbeat fails   JEOPARDY    pause work. keep retrying
      │
      ├── reply within grace, session alive ──▶ SAFE. resume
      └── grace runs out, or session gone   ──▶ LOST. drop everything
```

The middle state is the useful idea. **"I don't know whether I still hold this" is a real state**, and code that models it behaves much better than code with only *held* and *not held.* This design comes from Google's Chubby paper.

### What the application must do

A session library is only as good as the response to losing one. When the session is lost, **the client must stop acting on every lock it had.** A shard server stops serving its shards. A leader stops leading. Many real incidents are a lock that was correctly expired and an application that registered no callback for it.

```python
s.on_jeopardy(server.pause_writes)
s.on_safe(server.resume_writes)
s.on_lost(server.shut_down)
```

### Reading the diagram

The boxes are unchanged, and one label now means more: the arrow from client A that says **acquire · renew.** *Renew* is a single heartbeat for everything A holds. Give A 10,000 locks and count the messages per second on that arrow. Then delete the lock service's leader, and narrate what A does for the next six seconds.

### What an interviewer will push on

*"A client holds thousands of locks. How do you keep them alive efficiently?"* Attach locks to a session and heartbeat the session, so liveness costs one message per client and all locks release together on expiry. Mention the grace period so a leader election in the lock service doesn't expire healthy sessions, and that clients pause work while uncertain.

> **New words**
> - **Session:** a client's ongoing relationship with the lock service, kept alive by heartbeats, to which its locks belong.
> - **Grace period:** extra time allowed for re-establishing contact before a session is declared lost.

### Check yourself

**1. A client holds 5,000 locks in one session. How many heartbeats does it send per interval?**
One.

**2. The lock service spends 4 seconds electing a new leader. Why shouldn't sessions with a 3-second timeout all be expired?**
The clients may be perfectly healthy. Their heartbeats went unanswered because the service was unavailable, so the new leader grants a grace period first.

## 6
### Waiting in line

Client A holds the lock. **Five hundred other clients want it.** How do they find out when it is free?

### Polling

Each asks again every 100 ms: *is it free? is it free?*

> 500 clients × 10 times a second = **5,000 requests a second**, against a consensus service, to learn nothing

And when the lock is released, it goes to whichever client's poll happens to land first. One unlucky client can wait for ever.

### Watching

Better: clients **subscribe.** *"Tell me when `lock:report` is deleted."* No traffic while waiting.

Then A releases, and:

```
A releases the lock
  │
  ├──▶ wake client 1    ┐
  ├──▶ wake client 2    │
  ├──▶ wake client 3    │  500 notifications
  │    ...              │
  └──▶ wake client 500  ┘

all 500 rush to acquire
  → 1 succeeds
  → 499 fail, and subscribe again
```

**Five hundred notifications and five hundred requests, to hand the lock to one client.** Then that client finishes, and it all happens again with 499. Draining the queue costs about **125,000 wake-ups.**

This is a **thundering herd**, the same shape as the cache stampede in an earlier lesson: many parties woken by one event, of whom one can make progress.

### A queue at a bakery

Now think of how people solve this. They do not all rush the counter when it becomes free. **Each person watches the person in front of them.**

The algorithm is exactly that, and it is a lovely one. Instead of one lock key, **each client creates a numbered entry under it.** ZooKeeper calls these *sequential* nodes: the service appends an increasing number on creation.

```
/locks/report/
    0000000041   client D    ◀── lowest number: D HOLDS THE LOCK
    0000000042   client M    ◀── M watches 41
    0000000043   client K    ◀── K watches 42
    0000000044   client S    ◀── S watches 43
```

The rules:

1. **Create your numbered entry**
2. **If yours is the lowest, you hold the lock**
3. **Otherwise, watch only the entry immediately before yours**

```python
def acquire(path):
    me = zk.create(f"{path}/", ephemeral=True, sequence=True)
    while True:
        queue = sorted(zk.children(path))
        i = queue.index(basename(me))
        if i == 0:
            return me                        # my turn
        ahead = f"{path}/{queue[i - 1]}"
        zk.wait_until_deleted(ahead)         # watch ONE entry
```

### Run it

- D finishes and deletes entry 41
- **One client is notified: M**, because only M was watching 41. M looks, sees that it is now lowest and proceeds
- **K and S are not disturbed at all.** K is watching 42, which still exists

One release, **one wake-up**, however long the queue is. Draining 500 waiters costs 500 wake-ups and not 125,000.

And you get **fairness** for free: clients acquire in arrival order.

### The case that makes you read the code again

What if **K crashes while waiting**, in the middle of the queue? Its entry is ephemeral, attached to its session, so it is deleted when the session expires. **S, who was watching 43, is notified.**

Must S now conclude that it has the lock? **No. M is still ahead of it.** That is why the code is a `while True`: on waking, **S re-reads the queue**, finds that the entry before it is now 42 and watches that.

```
before:   41 D (holds)   42 M   43 K   44 S  ──watching 43
K dies:   41 D (holds)   42 M          44 S  ──now watching 42
```

The notification means *"something changed, look again"*, and never *"it is your turn."* That is the same principle as level-triggered reconciliation in the cluster manager lesson.

### And the token comes for free

Notice the number on the entry that holds the lock: 41, then 42, then 43. **It increases with every holder. It is a fencing token**, already issued, by the same mechanism.

### Should there be 500 waiters?

A question worth raising yourself. A queue of 500 for one lock means that work which could be parallel has been made serial. **If each holder takes a second, the last waits eight minutes.** Often the better fix is finer locks, one per shard or per customer, or a work queue in place of a lock altogether, which leads into the last step.

### Reading the diagram

No new boxes. Put a queue of four clients inside the **lock service** and draw the watch arrows: each points one place forward. Release the lock and count the arrows that fire. Then kill the third client and count again.

### What an interviewer will push on

*"Hundreds of clients wait for the same lock. What happens when it's released?"* If they all watch the lock, all wake and all but one fail, a thundering herd. Use sequentially numbered entries where each waiter watches only its predecessor, so a release wakes one client, ordering is fair and waiters re-check the queue on waking.

> **New words**
> - **Thundering herd:** many waiting processes woken by one event, of which only one can proceed.
> - **Sequential ephemeral node:** an entry that the service numbers on creation and deletes when its creator's session ends.

### Check yourself

**1. Entries 7, 8 and 9 are queued and 7 holds the lock. Which entry does the client with 9 watch?**
8.

**2. The client with entry 8 crashes while waiting and 9 is notified. Does 9 now hold the lock?**
No. 7 is still ahead. 9 re-reads the queue and starts watching 7.

## 7
### The best distributed lock

We have built a good one: consensus, leases, fencing tokens, sessions, orderly queues. It is also a new critical dependency, a few milliseconds on every acquisition and a set of failure modes that took six steps to describe.

So the last step is the question that a senior engineer asks first: **do we need a lock at all?** Surprisingly often, the answer is no.

### Go back to the headphones

The original problem: two servers, one pair left, sold twice. Six steps of machinery could protect it. **So can this:**

```sql
UPDATE products
SET    stock = stock - 1
WHERE  id = 'headphones'
AND    stock > 0;
```

Run it from both servers at once. **The database applies one, then the other.** The first changes stock from 1 to 0 and reports *1 row updated.* The second finds `stock > 0` false and reports ***0 rows updated*: sold out.**

No lock service. No lease. No token. **The check and the write became one atomic operation, inside the system that owns the data.** For a great many "I need a distributed lock" problems, this is the whole answer.

### Three ways to not need one

**1. A conditional update.** As above. Put the condition in the write.

```sql
-- claim a job
UPDATE jobs SET owner = 'w3' WHERE id = 91 AND owner IS NULL;
-- update only if nobody changed it since I read it
UPDATE docs SET body = :b, version = 8 WHERE id = 4 AND version = 7;
```

*Use when the thing being protected is in one database.*

**2. An idempotent operation.** Sometimes running twice is simply fine, if you make it fine. "Send the March invoice to customer 42" becomes safe with a key:

```python
INSERT INTO invoices (customer, month) VALUES (42, '2027-03')
ON CONFLICT DO NOTHING
```

Two servers may both try. **One row exists.** Nobody needed to be excluded.

*Use when the fear is a duplicate effect and you can name the effect.*

**3. One consumer per key.** Arrange that the two requests **never run concurrently in the first place.** Put them on a partitioned log, keyed by the entity: all events for account 42 go to the same partition, **and a partition is read by one consumer, in order.**

```
events keyed by account id

partition 0:  acct 42, acct 42, acct 42   ──▶  worker 1, one at a time
partition 1:  acct 17, acct 88, acct 17   ──▶  worker 2, one at a time
```

*Use when the work can be asynchronous and divides naturally by user, account or order.*

### Then ask the question

The callout gives the sentence that should open any discussion of locking: **"What breaks if two clients hold it?"** The answer sorts the problem into one of three bins.

| If two clients hold it | The lock is for | Use |
|---|---|---|
| Some work is done twice. A video is encoded twice | **Efficiency** | **A simple Redis lease.** Occasional double-holding is fine. Don't build more |
| Data is corrupted, and the data is in a database you control | **Correctness** | **A conditional write.** If you need a lock too, **add fencing** |
| Something irreversible happens in an external system. A payment is made twice | **Correctness, with no undo** | **An idempotency key at that system.** A lock alone cannot save you |

This is Kleppmann's distinction between **locks for efficiency and locks for correctness**, and it is the most useful single idea on the topic. Most bad designs are a bin 1 tool used for a bin 2 problem, or a great deal of machinery built for bin 1.

### When you do need one

To be fair to the lock service, some problems really are its own:

- **Leader election**: exactly one process should act as the primary for a long period
- **Coordinating changes across several systems** that have no common transaction, such as a cluster-wide maintenance operation
- **Assigning ownership** of shards or partitions to servers

These share a shape: **held for a long time, by few clients, over things that are not a single row.** That is what Chubby and etcd were built for. They were not built to be acquired on every web request.

### The whole answer, in one minute

> "I'd first ask what breaks if two clients hold the lock. If it's only wasted work, a Redis lock with a TTL is fine. If it's correctness, an expiring lock isn't safe by itself, because a paused holder can write after its lease expires, so I'd use a consensus-backed service that issues fencing tokens and have the resource reject stale tokens. Liveness comes from sessions with heartbeats, and waiters queue watching their predecessor. But before any of that I'd check whether a conditional update, an idempotency key or partitioning by key removes the need for a lock."

### Reading the diagram

The complete picture, one last time. Now solve the headphones problem on it again, **using only the two clients and the protected store**, with a conditional update. Put your hand over the lock service, its replicas and its token counter. Notice how much of the diagram you did not need, **and be able to describe a problem for which you would lift your hand.**

### What an interviewer will push on

*"When would you not use a distributed lock?"* When the invariant can be enforced by the data store with a conditional update or unique constraint, when the operation can be made idempotent or when work can be partitioned so one consumer owns each key. I'd reserve locks for things like leader election, and size the mechanism by what breaks if two clients hold it.

> **New words**
> - **Compare-and-set (conditional update):** a write that takes effect only if the current value satisfies a stated condition.
> - **Lock for efficiency / for correctness:** a lock whose failure only wastes work / a lock whose failure corrupts data or repeats an irreversible action.

### Check yourself

**1. Two workers might generate the same thumbnail at the same time. How strong does the lock need to be?**
Weak. Doing it twice only wastes work, so a simple lease is enough, or no lock at all.

**2. Two requests might both book the last seat in a `seats` table. What is the simplest correct solution?**
A conditional update that claims the seat only if it is still free, checking how many rows were affected.

**3. A lock protects a call to a bank's transfer API. The holder pauses and a second client takes over. What prevents a double transfer?**
An idempotency key that the bank honours. The lock cannot, and a fencing token only helps if the bank checks it.
