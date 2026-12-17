## 1
### A problem that sounds too easy to need an algorithm

You have a small piece of data that matters enormously: **which of our servers is allowed to run the nightly billing job.** If none runs it, nobody is invoiced. If two run it, every customer is charged twice.

You do not want it on one machine, because that machine will die one day. So you keep it on three. And now you have the problem this lesson is about: **how do three machines agree on one answer?**

### Try the obvious things

**Obvious idea 1: write to all three.** A client says "server X owns billing" and sends it to all three nodes. At the same moment another client says "server Y owns billing".

```
node 1 receives:  X, then Y   → final value: Y
node 2 receives:  Y, then X   → final value: X
node 3 receives:  X, then Y   → final value: Y
```

Messages arrived in different orders, as messages do. **The three copies now disagree permanently**, and X and Y may each find a node that tells them they own the job.

**Obvious idea 2: have one node decide.** Node 1 is in charge and the others copy it. That fixes the ordering. Now node 1 stops responding. Nodes 2 and 3 must pick a replacement. But is node 1 dead, or just slow? If it was slow and wakes up, **there are two nodes in charge**, each giving out answers.

**Obvious idea 3: use timestamps, newest wins.** Which clock? The three machines' clocks differ by some milliseconds, and one of them could be wrong by minutes.

Each idea fails on the same handful of facts, which are worth stating because they are the rules of the game:

- A machine can crash at any moment, halfway through anything.
- A message can be delayed for any length of time, or lost.
- **You cannot tell a crashed machine from a slow one.**
- Clocks cannot be trusted to order events.

### What we want, stated precisely

**Consensus** is getting a group of machines to agree, under those rules, so that:

1. They never decide two different things. (This must hold **always**.)
2. Once something is decided, it stays decided, even if machines crash afterwards.
3. They do keep making decisions, as long as **more than half** of them are up and can talk.

### The shape of the solution

Usually what they agree on is not one value but **an ordered list of commands**, a log:

```
1.  set owner = X
2.  set owner = Y
3.  set price_plan = 4
```

If every node has the same commands in the same order, and applies them one by one, **every node ends up in the same state.** So the problem "keep three databases identical" reduces to "agree on one log". This idea is called a replicated state machine.

The algorithm we will walk through is **Raft**, published in 2014 and explicitly designed to be understandable. It has three parts, and the next three steps are those parts:

1. Elect one leader
2. The leader copies its log to the others
3. An entry counts as decided once a majority has it

### Reading the diagram

A client wants to set `x = 5`. It talks to a leader, which talks to two followers in different zones. Three nodes is the smallest useful size: it can lose one and keep working.

### What an interviewer will push on

*"Why can't you just use a primary with a standby and a health check?"* Because the health check cannot distinguish a dead primary from an unreachable one. If the standby promotes itself while the primary is alive on the other side of a network problem, both accept writes. Consensus exists to make that impossible.

> **New words**
> - **Node:** one machine or process taking part in the group.
> - **Consensus:** agreement among several nodes on a value or sequence of values, despite failures.
> - **Replicated log:** an ordered list of commands kept identical on several nodes.
> - **Raft:** a widely used consensus algorithm. Paxos is the older, related one.

### Check yourself

**1. Two clients write different values at the same moment to all three nodes directly. Why can the nodes end up disagreeing?**
The writes can arrive in a different order at each node, so each node's "last write" is different.

**2. If three nodes hold identical logs and apply them in order, what do you know about their state?**
It is identical.

## 2
### Part one: choose a leader

If one node orders all the commands, the problem of messages arriving in different orders disappears. So Raft always works through a single **leader**. The hard question is choosing it, and re-choosing it after a failure, **without ever having two.**

### The idea that makes it safe: majorities

Before the mechanics, one piece of arithmetic on which everything rests.

With 3 nodes, a majority is 2. With 5, a majority is 3. Now try to find **two majorities that have no node in common:**

```
nodes:       A   B   C   D   E
majority 1:  ●   ●   ●
majority 2:          ●   ●   ●
                     ↑ forced to share C
```

You cannot. **Any two majorities of the same group overlap in at least one node.** So if becoming leader requires votes from a majority, and each node votes for only one candidate, then two candidates cannot both win. The shared node would have had to vote twice.

### Terms: numbered reigns

Time is divided into **terms**, numbered 1, 2, 3 and so on. Each term has at most one leader. It is like a government's term of office: "the leader for term 7".

Every message carries the sender's term number. The rule is simple: **a message from an older term is rejected, and a node that sees a newer term adopts it.**

### Follow an election

Three nodes. A is the leader in term 6, sending the others a small "I'm alive" message, a **heartbeat**, every 100 ms or so.

1. **A crashes.** Heartbeats stop.
2. B and C each have an election timer set to a **random** value. B's is 180 ms, C's is 260 ms.
3. **B's timer fires first.** B increases the term to 7, votes for itself, and asks: *"I'd like to lead term 7. Vote for me?"*
4. C has not voted in term 7 yet, so it says **yes.**
5. B has 2 votes out of 3. A majority. **B is leader for term 7**, and starts sending heartbeats.

The whole thing takes a few hundred milliseconds.

### Why the timers are random

If B and C both timed out at exactly the same moment, each would vote for itself, each would get one vote and nobody would win. That is a split vote. They would time out again, together, and repeat. **Random timeouts make it very likely that one asks first** and wins before the other wakes up. It is a small detail that does a lot of work.

### Now A comes back

This is the case that broke the naive design. A was not dead. It was frozen for two seconds, and **it wakes up believing it is still the leader.**

1. A sends a heartbeat: *"term 6, I'm the leader."*
2. C replies: *"It's term 7."*
3. A sees a higher term than its own. **It immediately steps down and becomes a follower.**

No human was involved, and A could not do damage in the meantime: anything it tried to commit needed a majority to accept it, and the majority had moved on to term 7.

### One more rule for voting

We do not want to elect a node that is missing data. So a node **refuses to vote for a candidate whose log is less up to date than its own.** Combined with majorities, this guarantees that whoever wins already has every entry that was ever committed. You do not need the details for most interviews. You do want to be able to say that the rule exists and why.

### The three roles

| Role | What it does | Becomes something else when |
|---|---|---|
| Follower | Accepts entries from the leader, votes | It hears no heartbeat for a while → candidate |
| Candidate | Asks for votes | It gets a majority → leader. It sees a leader or higher term → follower |
| Leader | Takes all writes, sends heartbeats | It sees a higher term → follower |

### Reading the diagram

One node is marked "leader (term 7)" and the other two are followers in zones b and c. The number 7 tells you a story: there have been six earlier reigns, and anything still claiming to speak for one of them will be ignored.

### What an interviewer will push on

*"What happens to writes during an election?"* They fail or wait, for typically well under a second to a few seconds depending on timeouts. That is a real, short unavailability, and clients should retry. It is also why you do not set the timeout very low: an over-eager timeout turns every small hiccup into an election.

> **New words**
> - **Term:** a numbered period in which at most one leader can exist.
> - **Heartbeat:** a periodic message from the leader that says it is still alive.
> - **Election timeout:** how long a follower waits without a heartbeat before standing for election.
> - **Split vote:** an election in which no candidate gets a majority.

### Check yourself

**1. In a 5-node cluster, how many votes does a candidate need?**
Three.

**2. An old leader wakes up after a long pause and tries to send commands in term 4. The cluster is in term 6. What happens?**
The other nodes reject the messages and tell it the current term. It steps down to follower.

## 3
### Part two: copy the log

We have exactly one leader. Now a client arrives with something to store: `SET x = 5`.

### Follow it

1. **The client sends it to the leader.** If it sends it to a follower by mistake, the follower replies "the leader is B, go there".
2. **The leader appends it to its own log**, as entry 42, stamped with the current term. At this moment it is written down and **not yet decided.**
3. **The leader sends it to each follower**, in a message called `AppendEntries`: *"Here is entry 42, term 7: SET x = 5."*
4. **Each follower appends it to its log on disk and replies** "got it".

The logs now look like this:

```
            40         41         42
leader    │ y = 1    │ z = 9    │ x = 5  │
follower1 │ y = 1    │ z = 9    │ x = 5  │
follower2 │ y = 1    │ z = 9    │        │  ← still in flight
```

That is normal. Followers receive things at slightly different times.

### The check that keeps logs identical

Messages can be lost, and a follower may have been down for an hour. How does the leader avoid appending entry 42 to a log that is missing entry 39?

Each `AppendEntries` also says **what should come immediately before it.** The full message is closer to:

```
append entry 42 (term 7): SET x = 5
only if your entry 41 is from term 7
```

The follower checks. If its entry 41 matches, it appends. If it has no entry 41, or a different one, **it refuses.** The leader then steps back and tries 41, then 40, until it finds the last point where the two logs agree, and sends everything from there.

Follow a follower that was rebooting:

1. Leader: "Append 42, if your 41 is from term 7."
2. Follower: "I don't have a 41. My log ends at 38."
3. Leader: "Then here are 39, 40, 41 and 42."
4. Follower appends all four. **It is now identical to the leader.**

No special recovery procedure exists. Catching up is just the normal message, repeated. This one check gives a strong property by induction: **if two logs contain the same entry at the same position, they are identical in everything before it.**

### What if a follower has something extra?

A previous leader may have sent an entry to one follower and crashed before sending it to anyone else. That follower's log has an entry 42 that the rest of the world never saw. When the new leader's messages arrive, the check fails at that point, and **the follower deletes its conflicting entry and takes the leader's.**

Is it safe to delete something? Yes, for a reason the next step makes precise: **an entry that reached only a minority was never confirmed to any client.** Nobody was told it succeeded.

### Heartbeats are the same message

A pleasing detail: the "I'm alive" message from the previous step is just an `AppendEntries` with no entries in it. One message type does liveness, replication and catch-up.

### What this costs

Look at what one write involves:

| Step | Time, three zones in one city |
|---|---|
| Leader writes to its disk | ~1 ms |
| Send to followers, in parallel | ~1 ms |
| Followers write to their disks | ~1 ms |
| Replies come back | ~1 ms |
| **Total** | **~4 ms** |

Perfectly fine. Now put the nodes on three continents and the two network lines become 100 ms or more each. **A consensus write costs at least one round trip to a majority**, so where you place the nodes sets your write latency.

Throughput is better than the latency suggests, because the leader batches many client commands into one `AppendEntries`.

### Reading the diagram

The client's `SET x = 5` goes to the leader, and two arrows labelled `AppendEntries` fan out to the followers in other zones. All writes pass through that one leader, which is also the design's scaling limit: adding nodes makes it safer and does not make writes faster.

### What an interviewer will push on

*"If I need more write throughput, can I go from 3 Raft nodes to 9?"* No, it gets slightly worse: the leader sends to more nodes and waits for 5 and not 2. You scale by running **many independent Raft groups**, one per shard of the data, which is what systems like CockroachDB do.

> **New words**
> - **AppendEntries:** the Raft message a leader uses to send log entries, and to send heartbeats.
> - **Log index:** the position of an entry in the log.
> - **Catch-up:** bringing a lagging node's log level with the leader's.

### Check yourself

**1. A follower was offline and its log ends at entry 30. The leader sends entry 95. What happens?**
The follower refuses, because it lacks entry 94. The leader works back to the last matching entry and sends everything after it. For a very large gap, it sends a snapshot of the state first.

**2. Do reads and writes scale up as you add more nodes to one Raft group?**
Writes do not. They all go through one leader and need a majority to respond.

## 4
### Part three: when is it decided?

Entry 42, `SET x = 5`, is in the leader's log and on its way to the followers. The client is waiting. **At what exact moment may the leader tell the client "done"?**

Get this wrong in either direction and it is bad: too early and we lie, too late and we are needlessly slow or stuck.

### Try the candidates

**"When the leader has written it."** Suppose we reply now and the leader's disk dies one millisecond later. The entry existed in one place. It is gone. **We told the client "done" and it is not.** Too early.

**"When every node has it."** Perfectly safe. But if follower 2 is rebooting for a kernel update, the client waits for the reboot. One slow machine stops the system, which defeats the purpose of having three. Too late.

**"When a majority has it."** The leader plus one follower, out of three.

### Why a majority is exactly right

Suppose entry 42 is on the leader and follower 1, and we tell the client "done". Now kill any single machine and ask whether the entry survives:

| Who dies | Who still has entry 42 |
|---|---|
| Leader | Follower 1 |
| Follower 1 | Leader |
| Follower 2 | Both |

It survives every case. And it gets better, because of the two rules you already know:

- To become the new leader, a node needs votes from a majority.
- That majority **must overlap** with the majority that stored entry 42, so at least one voter has it, and that voter **will not vote for a candidate whose log lacks it.**

So not only does the entry survive: **every future leader is guaranteed to have it.** That is what "committed" means, and it is the core of the whole algorithm.

### The full life of a write

1. Client → leader: `SET x = 5`
2. Leader appends entry 42 and sends it to both followers
3. Follower 1 stores it and replies. **That makes 2 of 3**
4. Leader marks entry 42 **committed**
5. Leader applies it: `x` is now 5
6. Leader → client: **"done"**
7. Follower 2's reply arrives late. Nobody was waiting for it
8. The next message to the followers says "everything up to 42 is committed", and they apply it too

Notice step 7. **The slowest node is not on the critical path.** With five nodes, you wait for the fastest two followers out of four, which also makes latency steadier.

### The awkward case: no answer

One situation deserves attention, because it affects how you write client code. The leader commits entry 42 and **crashes before step 6.** The client gets a timeout.

Did the write happen? **Yes.** Does the client know? **No.** And if it naively retries, the command may be applied twice.

For `SET x = 5` that is harmless. For `add 500 to the balance` it is not. So clients attach a unique request id, and the system ignores an id it has already applied. **A timeout means "unknown", and never "failed".**

### Reads have a subtlety too

It seems obvious that the leader can answer reads from its own memory. But a leader that has been cut off may not know it was replaced a second ago, and would serve a stale value. So implementations either confirm leadership with a majority before answering, or rely on a short time-limited lease. In etcd, reads are linearizable by default for this reason, and you can opt into faster, possibly stale ones.

### Reading the diagram

A new label: "2 of 3 stored → committed". That is the moment between steps 3 and 4 above, and if you remember one thing from the lesson, make it that label.

### What an interviewer will push on

*"A client got a timeout on a write. Should it retry?"* Say first that the outcome is unknown: it may have committed. Then: retry with the same idempotency key, so the retry is safe in both cases.

> **New words**
> - **Committed:** stored on a majority of nodes, and therefore guaranteed to survive and to be present on any future leader.
> - **Quorum:** the number of nodes required to take a decision, here a majority.
> - **Critical path:** the chain of steps the client actually waits for.
> - **Idempotency key:** a unique id attached to a request so that repeating it has no extra effect.

### Check yourself

**1. A 5-node cluster. An entry is on the leader and one follower when the leader crashes. Was it committed?**
No. Two of five is not a majority. The client was not told it succeeded, and a new leader may discard it.

**2. Why is it safe to answer the client before the third node has the entry?**
Two of three is a majority, and every future leader must win votes from a majority, which will include a node that has the entry.

## 5
### The price

Consensus buys a remarkable guarantee: the group **never** disagrees, through crashes, delays and lost messages. This step is what it costs, and what that means for how you use it.

### Lose the majority and it stops

Three nodes, one in each zone. A bad network change cuts off zones b and c at the same time. The node in zone a is perfectly healthy and has all the data.

1. A client asks it to store something.
2. It appends the entry and sends it out. **No one replies.**
3. It has 1 copy out of 3. That is not a majority.
4. **It cannot commit. The write fails.**

It will sit there, refusing writes, until a second node is reachable. This can feel absurd during an incident, with a healthy machine in front of you declining to work. But consider what it knows: **for all it can tell, the other two are fine, have elected a leader between themselves and are committing writes right now.** If it carried on alone, there could be two histories.

This is the CP choice from the CAP lesson, made concrete.

### How many nodes?

| Nodes | Majority | Can lose | Comment |
|---|---|---|---|
| 1 | 1 | 0 | No fault tolerance |
| 2 | 2 | **0** | Worse than one: either failing stops it |
| 3 | 2 | 1 | The usual minimum |
| 4 | 3 | **1** | No better than 3, and more to run |
| 5 | 3 | 2 | Survives a failure *during* maintenance |
| 7 | 4 | 3 | Rarely worth the extra latency |

Two patterns to take from the table. **Use an odd number.** And choose 5 when you want to take one node down for an upgrade and still survive an unexpected failure at the same time.

Placement matters as much as count. **Three nodes in one rack survive nothing that affects the rack.** Put them in three zones. And note that two regions are not enough for automatic survival: whichever region holds two of the three nodes is the one you cannot lose.

### Where you have already used this

You are unlikely ever to implement Raft, and very likely to depend on it:

| You use | For | Underneath |
|---|---|---|
| Kubernetes | All cluster state | etcd, which is Raft |
| Kafka | Cluster metadata | KRaft, a Raft variant. Older versions used ZooKeeper |
| Consul, Nomad | Service registry, scheduling | Raft |
| CockroachDB, TiKV | Each range of rows | A Raft group per range |
| Spanner | Each split of the data | Paxos, the older relative |

### When to reach for it

**Good uses**, which share a profile of small data that must never be contradictory:

- Who is the leader of this service
- Who holds this lock or lease
- Current configuration and feature flags
- Which shard lives on which machine

**Poor uses:**

- Product photos. Large, and no agreement is needed
- Click events at 200,000 a second. Far too much volume for one leader
- A like counter. Being briefly wrong is fine, so do not pay for never being wrong

A useful sentence: **put the decision in the consensus store and the data somewhere else.** etcd decides who owns shard 7. It does not hold shard 7.

### Do not write your own

The paper is readable and the happy path is a weekend. The bugs are in the combinations: a crash during an election during a disk stall with a delayed message from two terms ago. Mature implementations have years of fault-injection testing behind them. **Use etcd or ZooKeeper, or a database that has consensus built in.**

### One last trap: a lock is not enough by itself

You use etcd to give worker X a 30-second lease on the billing job. X freezes for 40 seconds. The lease expires, Y is given the job, and **X wakes up and continues charging customers**, because X does not know time has passed.

Consensus behaved perfectly. The system is still wrong. The fix is a **fencing token**: every grant carries a number that increases, X got 33 and Y got 34, and the resource being protected rejects anything carrying a number lower than one it has already seen.

```python
def charge(invoice, token):
    if token < storage.highest_token:
        raise StaleWorker()
    ...
```

Knowing this one is a strong senior signal.

### Reading the diagram

The same three nodes. Cover any one with your thumb and ask whether a majority remains: it does, and the system works. Cover any two and it stops. That is the entire availability story in one gesture.

### What an interviewer will push on

*"Design leader election for a job scheduler with 10 workers."* Do not run Raft among the workers. Have them compete for a lease in etcd, renew it while working, stop when they cannot renew, and pass a fencing token to whatever they write to. Ten workers, one small consensus store, and safety even with a paused worker.

> **New words**
> - **Fault tolerance:** the number of failures a system can survive while still working.
> - **Lease:** a time-limited grant, such as the right to act as leader.
> - **Fencing token:** an increasing number issued with each grant, which lets a resource reject requests from a previous holder.

### Check yourself

**1. You have a 4-node etcd cluster and a colleague wants to add it up "for safety" from 3 to 4. Is it safer?**
No. A majority of 4 is 3, so it still survives only one failure, with more machines that can fail.

**2. A 5-node cluster loses 3 nodes. The remaining 2 are healthy. Can it accept writes?**
No. It needs 3 for a majority.

**3. A worker holding a lease pauses for longer than the lease and then resumes writing. What stops it causing damage?**
A fencing token checked by the thing it writes to. The lease alone does not.
