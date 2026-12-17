## 1
### The simplest database there is

A key-value store has, more or less, two operations:

```python
store.put("cart:asha", b'{"items": ["kettle", "tea"]}')
store.get("cart:asha")
# b'{"items": ["kettle", "tea"]}'
```

Give it a name and some bytes. Ask for the name, get the bytes back. No tables, no joins, no query language. **It is a dictionary.**

On one machine you could write it in an afternoon. The interview question is: **make it hold petabytes, on hundreds of machines, and keep it working while some of them are broken.** It is a favourite because almost every idea in distributed systems has to appear, each for an understandable reason.

### Where this design comes from

Around 2004, Amazon had a problem with exactly this shape. Shopping carts were stored in a relational database, and when the database was unavailable, **customers could not add things to their carts**, which during the holiday season is an extraordinarily expensive sentence.

They built a store called **Dynamo** and published the paper in 2007. Cassandra and Riak are its descendants. This lesson builds that design, and the founding decision is worth stating in their terms:

> **It should always be possible to add an item to a cart.** Even if machines are failing. Even if the network is split. We will sort out any mess afterwards.

That is choosing **availability over consistency**, the AP side of the CAP theorem, on purpose. Nearly everything that follows is a consequence.

### Scope and numbers

```
data              2 PB
keys              100 billion, values averaging 20 KB
traffic           1 million reads/s, 300,000 writes/s
latency           p99 under 10 ms
copies of each    3
```

Read them:

- **2 PB, times 3 copies, is 6 PB.** At 4 TB of usable disk per machine, **about 1,500 machines**
- **With 1,500 machines, something is always broken.** If a machine fails on average once in three years, **more than one fails every day.** Failure handling is not an edge case. It is Tuesday
- **10 ms at p99** means a request should touch as few machines as possible

The second bullet is the one to say aloud. It changes how every later decision is evaluated.

### What we will not offer

Being explicit about this is half the scoping:

- **No joins, no secondary indexes, no range scans across keys**
- **No transactions across keys**
- **Reads may occasionally be stale**, by design

If the interviewer wants bank balances, this is the wrong store, and saying so is a good answer.

### The problems, in order

With the requirements set, the questions almost ask themselves:

| Question | Answered by | Step |
|---|---|---|
| Which machine holds `cart:asha`? | Consistent hashing | 2 |
| What if that machine dies? | Replication | 2 |
| How many copies must answer? | **Quorums** | 3 |
| What if a replica is down during a write? | Sloppy quorum, hinted handoff | 4 |
| How does one machine store billions of keys quickly? | An LSM tree | 5 |
| What if the copies disagree? | Version vectors, read repair, Merkle trees | 6 |
| How do you delete anything? | Tombstones | 7 |
| How do you add machines? | Virtual nodes, throttled streaming | 8 |

It is a good table to have in your head, because it is also a plan for a 45-minute interview.

### Who does the client talk to?

One decision for the first step. There is **no master.** A master is a thing that can be down, and we promised that writes would not be.

Every node is the same. The client library knows the layout of the cluster and sends each request to a suitable node, which acts as the **coordinator** for that request: it forwards to the right replicas, waits for enough of them and replies. For the next request, the coordinator may be a different machine.

### Reading the diagram

Two boxes: a **client library** that *knows the ring*, and a **coordinator** with `W=2 · R=2` on it. The ring is step 2 and the two numbers are step 3. For now, notice that there is no box called "primary" or "master", and there never will be.

### What an interviewer will push on

*"Design a distributed key-value store."* Start by choosing the consistency model and saying why, for example always-writable for carts, then outline: consistent hashing for placement, N replicas, tunable quorums, hinted handoff for failures and anti-entropy for repair.

> **New words**
> - **Key-value store:** a database that stores and retrieves values by a unique key.
> - **Coordinator:** the node that handles a particular request on behalf of the client, contacting the replicas involved.
> - **CAP theorem:** during a network partition, a distributed system must give up either consistency or availability.

### Check yourself

**1. A cluster has 2,000 machines and each fails about once every two years. Roughly how many failures a day?**
About 3. Around 1,000 a year.

**2. Why does this design avoid a single primary node for writes?**
If the primary were unreachable, writes would stop, which violates the main requirement of always being writable.

## 2
### Which machine has Asha's cart?

We have 1,500 machines and a key, `cart:asha`. A request arrives to read it. **Which machine do we ask?**

It must be answerable by anyone, instantly, without looking it up in a central directory.

### The first idea, and why it fails

Hash the key and take the remainder:

```python
machine = hash("cart:asha") % 1500
```

Fast, even, no directory. **Then add one machine.** The divisor is now 1501, and `% 1501` gives a different answer from `% 1500` for almost every key.

> Adding one machine to 1,500 would move **more than 99.9% of the data.** At 6 PB, over the network, while serving traffic.

We add and lose machines every day, so this is unusable.

### Put the machines on a circle

The fix is **consistent hashing**, and the picture is the explanation. Imagine the range of hash values bent into a circle. **Hash each machine's name to a point on it.** Hash each key to a point on it too. A key belongs to **the first machine you meet walking clockwise.**

```
                    0
                    │
              D ●   ▼    ● A
                 ╲     ╱
                  ╲   ╱       cart:asha hashes to here ──┐
                   ring                                  │
                  ╱   ╲                                  ▼
                 ╱     ╲              walking clockwise, the
              C ●       ● B           first machine is B
```

Now add a machine E, which happens to land between A and B. **Only the keys between A and E change hands**, from B to E. Every other key on the ring is untouched.

Remove a machine, and only its keys move, to the next one along. **A change affects a slice of the data proportional to one machine**, and not all of it.

### Three copies

One copy on one disk is a promise to lose data, given that a machine dies every day. So store each key **three times**, and the ring gives the placement for free: **keep walking clockwise and take the first three machines.**

```
cart:asha  →  B, then C, then D
```

Those three are the key's **preference list.** Any client that knows the ring computes the same three, with no communication.

```python
import bisect

def replicas(key, ring, n=3):
    points, owners = ring              # sorted points, owner of each
    i = bisect.bisect(points, h(key))
    out = []
    while len(out) < n:
        node = owners[i % len(points)]
        if node not in out:            # distinct machines
            out.append(node)
        i += 1
    return out
```

### Different in the ways that matter

Three machines is not enough of a description. Suppose B, C and D **are in the same rack**, and the rack's power supply fails. Or all three are in one data centre, and it loses its network.

Failures come in groups, so **the three copies must be in three different failure domains**, typically three availability zones. The walk is modified slightly: *skip a machine if we already have a copy in its zone.*

```
cart:asha  →  B (zone a),  D (zone b),  G (zone c)
```

Now any single zone can disappear completely and **two copies of every key remain.** That is why the diagram labels its replicas with zones.

### Virtual nodes

One refinement, because plain consistent hashing has two weaknesses. With one point per machine, **the slices are very uneven** by chance, so one machine may own five times as much as another. And when a machine dies, **its entire load lands on a single neighbour**, which may then fall over too.

So give each machine **many points on the ring**, say 128, scattered. Each machine owns many small slices.

- Sizes average out, so **load is even**
- A dead machine's slices are inherited by **dozens of different machines**, each taking a little
- A bigger machine can simply be given more points

These are **virtual nodes**, and mentioning them after consistent hashing is the expected second sentence.

### How does everyone know the ring?

The membership list, which machines exist and where their points are, must be known to clients and nodes. Dynamo spreads it by **gossip**: every second, each node exchanges what it knows with one random other node, and news reaches all 1,500 in seconds with no central server. The same exchange carries heartbeats, so nodes learn who appears to be down.

### Reading the diagram

Three new boxes: **replica 1, zone a**, **replica 2, zone b** and **replica 3, zone c**, each with an arrow from the coordinator. Narrate a write of `cart:asha`: how the coordinator chose these three, and what the zone labels protect against.

### What an interviewer will push on

*"How do you decide which node stores a key, and what happens when you add a node?"* Consistent hashing with virtual nodes. The key goes to the first N distinct nodes clockwise, placed in different zones. Adding a node moves only about 1/N of the data, whereas modulo hashing would move almost all of it.

> **New words**
> - **Consistent hashing:** mapping keys and nodes onto a ring, so that adding or removing a node moves only nearby keys.
> - **Virtual node:** one of many positions a single machine occupies on the ring.
> - **Failure domain:** a set of machines that can fail together, such as a rack or a zone.
> - **Gossip:** spreading information by having nodes periodically exchange state with random peers.

### Check yourself

**1. A cluster of 100 nodes using consistent hashing adds one node. Roughly what share of keys moves?**
About 1%.

**2. Why place the three replicas of a key in three different zones?**
A zone outage takes out all machines in it at once. With one copy per zone, two copies survive.

## 3
### Three copies, and a new question

Asha adds a teapot to her cart. The coordinator sends the write to the three replicas. **When may it tell her "done"?**

And later she opens her cart. **How many replicas must it ask, to be sure of seeing the teapot?**

These two questions have one answer between them, and it is the most important piece of reasoning in the lesson.

### The two extremes

**Wait for all three.** Very safe. And then, on the day that one of the three is rebooting, **she cannot add a teapot.** With a machine failing somewhere every day, "all must answer" means writes fail every day. It also makes every write as slow as the slowest of three.

**Wait for one.** Very fast and very available. But look at what can happen:

1. The write reaches replica A and she is told *done.* B and C have not received it yet
2. A second later she opens her cart. **The read happens to ask C**
3. **No teapot**

### The middle, and why it works

**Write to two. Read from two.** Now draw it:

```
write "teapot", wait for 2 acks

   A  ✓ teapot
   B  ✓ teapot
   C  ✗ (slow, hasn't got it)

read, wait for any 2 answers

   could be  A + B   →  both have teapot
   could be  A + C   →  A has teapot     ✓
   could be  B + C   →  B has teapot     ✓
```

Look at all three possible pairs. **Every one contains at least one replica that has the teapot.** It is not luck. There are only three replicas, so **any two that you read from must share at least one with any two that were written to.**

That is the whole idea, and it has a one-line form:

> **R + W > N**
>
> N is the number of replicas, W how many must acknowledge a write, R how many must answer a read. If R + W exceeds N, **every read set overlaps every write set.**

Here, 2 + 2 > 3. A group of replicas large enough to count is called a **quorum.**

### The coordinator's part

The read returns two answers that may differ, so the coordinator picks the newer:

```python
async def get(key):
    answers = await first_n(
        [r.read(key) for r in replicas(key)],
        n=R, timeout=0.05,
    )
    if len(answers) < R:
        raise Unavailable()
    return newest(answers)
```

(How "newest" is decided is a real question. It is step 6.)

Note that it **sends to all three and waits for the first two.** A replica having a slow moment is simply not waited for, which does a great deal for p99.

### It is a set of dials

The values can be chosen per use, and each choice says something:

| N | W | R | R + W > N? | Character | Good for |
|---:|---:|---:|---|---|---|
| 3 | **2** | **2** | Yes | **Balanced.** One replica may be down for reads and writes | **The default** |
| 3 | 3 | 1 | Yes | Fast reads. **Any replica down blocks writes** | Rarely changed config |
| 3 | 1 | 3 | Yes | Fast writes. Any replica down blocks reads | Write-heavy, read rarely |
| 3 | **1** | **1** | **No** | **Fastest. Reads can be stale** | View counters, activity feeds |

The last row is the callout: **lower R or W for speed, and accept stale reads.** It is a legitimate choice where staleness is harmless. A product page showing 4,012 views and not 4,013 has harmed nobody.

### What survives what

With N=3, W=2, R=2, walk through failures, because this is how it is examined:

- **One replica down**: reads work, writes work
- **One replica slow**: nobody notices
- **Two replicas down**: **neither reads nor writes reach a quorum.** (Step 4 will do something about the writes)
- **A network partition leaving one replica alone**: the side with two carries on

### What a quorum does not give you

A good interviewer will check that you do not oversell this. **R + W > N is not the same as strong consistency.** Some gaps:

- **A write that failed to reach W replicas is not rolled back.** If it reached one and the client was told "error", a later read may still return it
- **Two writes at the same moment** can reach the replicas in different orders
- **During a read that overlaps a write**, one client may see the new value and a later client the old one
- And with the sloppy quorums of the next step, **the overlap itself can be lost**

If you need true linearizability, you need consensus, such as Raft, from that lesson. Saying "quorums make stale reads unlikely and bounded, and for linearizable operations I'd use consensus" is exactly the right calibration.

### Reading the diagram

The label on the coordinator, **W=2 · R=2**, is now readable, and so are the three arrows. Act out a write with replica 3 switched off, then a read with replica 1 switched off. Does the read still see the write? Say which machine guarantees it.

### What an interviewer will push on

*"Explain R + W > N."* With N replicas, if writes wait for W acknowledgements and reads for R responses, then R + W > N means every read set shares at least one replica with every write set, so a read sees the latest completed write. Give 3, 2, 2 as the example, and add that it is weaker than linearizability.

> **New words**
> - **Quorum:** the minimum number of replicas that must take part in an operation for it to succeed.
> - **N / W / R:** the number of replicas / acknowledgements required for a write / responses required for a read.
> - **Stale read:** a read that returns an older value than the most recent write.

### Check yourself

**1. N=5, W=3. What is the smallest R that guarantees overlap?**
3, since R + W must exceed 5.

**2. With N=3, W=1, R=1, a user saves a setting and immediately reloads the page. Can they see the old value?**
Yes. The read may go to a replica that has not received the write yet.

## 4
### 2 am, and two replicas are unreachable

Asha cannot sleep and is shopping. She adds a blanket to her cart.

Her cart's three replicas are B, D and G. **Tonight, a switch has failed, and the coordinator can reach B and nothing else of those three.** W is 2.

By the rules of step 3, the write fails. One acknowledgement is not two. **She is told: "Sorry, something went wrong."**

And now recall why this database exists. The founding requirement was that **it should always be possible to add an item to a cart.** There are 1,497 other machines in perfect health. It would be absurd to refuse.

### Ask somebody else to hold it

So the coordinator does the natural thing. **It keeps walking clockwise around the ring**, past the unreachable D, to the next healthy machine, K, and says:

> "Please store this for me. It belongs to D, who I can't reach. **When you see D again, pass it on.**"

K writes the blanket to its disk, with a note attached naming D. That note is a **hint.**

```
write "cart:asha + blanket"

   B   ✓  stored                      ack 1
   D   ✗  unreachable
   G   ✗  unreachable
   K   ✓  stored, hint: "for D"       ack 2   ──▶  W=2 reached
```

**Two acknowledgements. Asha sees her blanket in her cart.** She knows nothing about any of this.

It is a neighbour signing for your parcel while you are out, and bringing it round when your lights come on.

### The handoff

At 2:40 the switch is replaced. K notices, through gossip, that D is back. It does three things:

1. **Sends** the held write to D
2. Waits for D to confirm it is stored
3. **Deletes** its own copy and the hint

```python
async def deliver_hints():
    for hint in hints.all():
        if membership.is_up(hint.target):
            await nodes[hint.target].write(hint.key, hint.value)
            hints.delete(hint.id)      # only after the ack
```

The data is now where it belongs, as if nothing had happened. This is **hinted handoff.**

### The name for the relaxed rule

What the coordinator did was count an acknowledgement from a machine **that is not one of the key's three replicas.** That is called a **sloppy quorum**: W acknowledgements from *any* W healthy nodes, preferring the proper ones.

### What it costs

This is the part to be precise about, because it is where the previous step's guarantee quietly goes. **Look at where the blanket is at 2:15: on B and on K.**

Now suppose that at 2:15 the partition shifts, and a read can reach D and G and not B.

- R = 2. **D answers: no blanket. G answers: no blanket**
- Two responses. **The read succeeds, and it is stale**

R + W > N assumed that reads and writes draw from **the same three machines.** With a stand-in, they might not. **So a sloppy quorum trades the overlap guarantee for write availability.** For a shopping cart, that is a good trade: a blanket that appears a few minutes late is much better than a blanket that could not be added.

| | Strict quorum | Sloppy quorum |
|---|---|---|
| Write while 2 of 3 replicas are unreachable | **Fails** | **Succeeds** |
| A read right afterwards sees it | n/a | **Not guaranteed** |
| Right for | Data where a wrong read is costly | **Carts, sessions, preferences** |

### Hints are for short absences

A few operational limits keep this from going wrong:

- **Hints expire**, after a few hours. If D is gone for a week, K should not quietly accumulate a week of D's writes and fill its disk. A machine gone that long is repaired by other means, in step 6, or replaced
- **Deliver hints at a limited rate.** A machine that has just come back should not be flattened by forty neighbours handing it everything at once
- **Hints can be lost.** If K's disk dies before the handoff, that copy is gone. So hinted handoff is a convenience that repairs most gaps quickly, **and is not the mechanism that guarantees the replicas agree.** That is anti-entropy, again step 6

### How does the coordinator know D is down?

It does not, exactly. **It knows that D has not answered within a timeout.** D may be dead, or slow, or fine on the other side of a broken link. The beauty of the scheme is that **it does not need to know which.** In all three cases, the right thing to do is the same: get the write stored somewhere now and deliver it to D later.

### Reading the diagram

A new box: **stand-in node, holds a hint**, with two arrows. One comes in from the coordinator, labelled *sloppy quorum*. One goes out to replica 3, labelled *handoff*. **The first happens at 2:00 and the second at 2:40.** Narrate both.

### What an interviewer will push on

*"A replica is down when a write arrives. What do you do?"* Write to the next healthy node on the ring with a hint naming the intended replica, count it towards W and hand it off when the replica returns. Then volunteer the cost: with a sloppy quorum, R + W > N no longer guarantees reading your write.

> **New words**
> - **Sloppy quorum:** a quorum that may include nodes outside a key's normal replicas when those are unreachable.
> - **Hinted handoff:** temporarily storing a write on another node and forwarding it to the intended replica when it returns.

### Check yourself

**1. What does a stand-in node do with a hinted write once the intended replica is back?**
Sends it to the replica and, after the replica confirms, deletes its own copy and the hint.

**2. Why can a quorum read miss a write that was acknowledged under a sloppy quorum?**
Some of the acknowledgements came from nodes that are not among the key's replicas, so the read's replicas may not overlap with the nodes that have the value.

## 5
### Inside one box

We have talked about which machines hold `cart:asha`. Now open one of them up. **It holds 400 million keys and takes thousands of writes a second. How does it store them?**

### The problem is the disk

The obvious structure is a sorted file or a B-tree, as in a relational database: find where the key lives and update it in place. For every write, that means **a read and a write at some random location on disk.** Random access is the slow thing disks do. Sequential access, appending to the end of a file, is faster by a large factor, even on SSDs.

So the storage engine is designed around one rule: **never modify anything in place. Only append.** The structure that results is a **log-structured merge tree**, LSM, used by Cassandra, RocksDB and many others. It has four parts, and they make sense in the order a write meets them.

### 1. The commit log

A write arrives: `cart:asha → {kettle, tea, blanket}`. **First, it is appended to the end of a file on disk.**

That is all. One sequential write. Its only purpose is that **if the power fails a millisecond from now, the write is not lost.** On restart, the node replays the log. It is the write-ahead log from the storage lesson.

### 2. The memtable

Second, the write is put into a **sorted map in memory**, the memtable. Now it can be read. **And now the client is told "done."**

```
write ──▶ 1. append to commit log     (disk, sequential)
          2. insert into memtable     (memory, sorted)
          3. ack
```

A write has cost one append and one memory operation. That is why these stores take writes so fast.

### 3. SSTables

The memtable grows. When it reaches, say, 256 MB, **it is written out to disk in one go, as a file sorted by key**, and a fresh memtable is started. The old commit log can be deleted.

That file is an **SSTable**, a sorted string table, and it is **immutable.** It will never be changed. Over a day, a node produces many:

```
memtable    { asha: kettle, tea, blanket }          newest
SSTable 3   { asha: kettle, tea   · ravi: book }
SSTable 2   { asha: kettle        · meera: pen }
SSTable 1   { john: cable         · ravi: lamp }     oldest
```

Notice that **Asha's cart appears three times.** An update did not replace the old value. It wrote a newer one, and the newest wins.

### Reading is now the awkward part

`get("cart:asha")`. Check the memtable. If it is not there, check SSTable 3, then 2, then 1, newest first. **For a key in the oldest file, or a key that does not exist at all, we might read from dozens of files on disk.**

The fix is a small structure kept in memory for each file: a **Bloom filter**, which can answer *"is this key definitely not in this file?"*

```
get("cart:john")
  memtable        no
  SSTable 3       bloom says: definitely not   → skip
  SSTable 2       bloom says: definitely not   → skip
  SSTable 1       bloom says: maybe            → read. found
```

Four places to look, **one disk read.** At about 10 bits per key, the filters skip nearly all pointless reads. It is the same Bloom filter as in the web crawler lesson, doing the same job.

```python
def get(key):
    if key in memtable:
        return memtable[key]
    for table in sstables_newest_first:
        if table.bloom.might_contain(key):
            value = table.read(key)
            if value is not None:
                return value
    return None
```

### 4. Compaction

Left alone, the files accumulate for ever and Asha's cart is stored in 400 versions. So in the background, a process **merges several SSTables into one, keeping only the newest value of each key.**

```
SSTable 1  { john: cable · ravi: lamp }
SSTable 2  { asha: kettle · meera: pen }         ──▶   SSTable 4
SSTable 3  { asha: kettle, tea · ravi: book }          { asha:  kettle, tea
                                                         john:  cable
                                                         meera: pen
                                                         ravi:  book }
```

Because the inputs are all sorted, this is the merge step of merge sort: **sequential reads, one sequential write.** Ravi's lamp and Asha's older cart are gone, and their space is reclaimed.

### The three amplifications

This gives you the vocabulary for the trade, which is a good thing to have when asked "LSM or B-tree?":

| | Means | LSM tree | B-tree |
|---|---|---|---|
| **Write amplification** | Disk writes per logical write | Moderate to high, from compaction, **but sequential** | Random page writes |
| **Read amplification** | Places checked per read | **Can be several** | Usually one path down the tree |
| **Space amplification** | Disk used per byte of live data | **Old versions until compacted** | Some slack in pages |

So: **LSM for write-heavy workloads, B-tree for read-heavy ones**, as a first approximation.

And one operational fact worth a sentence: **compaction competes with live traffic for disk**, and if it falls behind, files pile up and reads slow down. "Pending compactions" is a graph that people who run these systems watch.

### Reading the diagram

A new box, **on each node**, hanging off replica 1. It is this entire step. Trace one write into it: log, memtable, later an SSTable, later still a compacted SSTable. Then trace one read of a key that does not exist, and count the disk reads.

### What an interviewer will push on

*"How does a single node store the data?"* An LSM tree: append to a commit log, insert into a sorted memtable, flush to immutable sorted files and compact them in the background, with Bloom filters so reads skip files. Explain that it turns random writes into sequential ones, at the cost of read and space amplification.

> **New words**
> - **LSM tree:** a storage structure that buffers writes in memory and flushes them to immutable sorted files, merged in the background.
> - **Memtable / SSTable:** the in-memory sorted table of recent writes / an immutable sorted file on disk.
> - **Compaction:** merging sorted files and discarding superseded values.

### Check yourself

**1. At what point is a write safe against a power failure?**
Once it has been appended to the commit log and flushed to disk. The memtable alone would be lost.

**2. Why do reads for keys that do not exist benefit so much from Bloom filters?**
Without them, the node would search every SSTable to conclude the key is absent. The filters rule out nearly all files from memory.

## 6
### The copies disagree

Given everything so far, disagreement between replicas is certain. A write reached two of three. A hint was lost. A node was down for a day. This step answers two separate questions: **how do we tell what happened**, and **how do we make the copies the same again?**

### Which value is newer?

A read asks two replicas and gets:

```
B says:  {kettle, tea, blanket}
D says:  {kettle, tea, teapot}
```

The tempting answer: **attach a timestamp to each write and keep the later one.** Cassandra does this, and it is called **last-write-wins.** It has two problems that you should be able to state:

- **Clocks on different machines disagree.** If B's clock is 3 seconds fast, a write at B beats a later write at D
- Worse, **these two writes may not be "older" and "newer" at all.** Asha added a blanket on her laptop and a teapot on her phone, during a partition. **Neither device had seen the other's change.** Picking one silently deletes something she put in her cart

### Track what each write knew about

The alternative is to record **causality.** Each value carries a small map: for each node that has coordinated writes to this key, how many. That is a **version vector.**

Follow the cart:

```
start                  {kettle, tea}              [B:2]

laptop, via B          {kettle, tea, blanket}     [B:3]
phone,  via D          {kettle, tea, teapot}      [B:2, D:1]
```

Now compare two vectors with one rule. **If every counter in X is at least the matching counter in Y, then X has seen everything Y has, and X supersedes it.**

- `[B:3]` against `[B:2]`: **newer.** The blanket write knew about the old cart. Keep it
- `[B:3]` against `[B:2, D:1]`: the first is ahead on B and **behind on D.** Neither contains the other. **These are concurrent**

```python
def compare(x, y):
    nodes = x.keys() | y.keys()
    x_ahead = any(x.get(n, 0) > y.get(n, 0) for n in nodes)
    y_ahead = any(y.get(n, 0) > x.get(n, 0) for n in nodes)
    if x_ahead and y_ahead:
        return "concurrent"
    if x_ahead:
        return "x is newer"
    if y_ahead:
        return "y is newer"
    return "same"
```

So the store can tell the difference between **"this replaced that"** and **"these happened in parallel"**, which a timestamp cannot.

### What to do with concurrent values

**Return both, and let the application decide**, because only it knows what the data means. For a cart, the answer is obvious: take the union.

```
{kettle, tea, blanket}  +  {kettle, tea, teapot}
        →  {kettle, tea, blanket, teapot}
```

Both things she added are there. (The famous side effect, noted in the Dynamo paper: **an item she had deleted can reappear** after such a merge. Amazon judged that far better than losing an addition.) CRDTs are the general theory of data types that merge themselves like this.

### Now, make the replicas agree

Detecting is half of it. D still does not have the blanket. Two mechanisms repair that, and they are complementary.

### Read repair: fix it when you notice it

The coordinator has just compared the replicas' answers in order to serve a read. **It already knows that one is behind.** So after replying to the client, it sends the good value to the stale replica.

```python
async def get(key):
    answers = await read_from_replicas(key)
    result = resolve(answers)
    for a in answers:
        if a.version != result.version:
            background(a.node.write(key, result))   # repair
    return result
```

Cheap and elegant. **And it only ever repairs keys that somebody reads.** A cart untouched for eight months can stay wrong for eight months, until the other copies are lost and the wrong one is all there is.

### Anti-entropy: go looking

So a background process periodically compares replicas with each other. The difficulty is size: **B and D share 2 billion keys.** Sending every key to compare them would cost more than the data is worth.

The trick is a **Merkle tree**: a tree of hashes. Hash each range of keys. Then hash pairs of those hashes, and pairs of those, up to a single hash for everything.

```
        replica B                  replica D

           9a3f                       71c0        ← roots differ
          ╱    ╲                     ╱    ╲
       44b1    c7e2               44b1    08dd    ← left same, right differs
       ╱  ╲    ╱  ╲               ╱  ╲    ╱  ╲
     a1   b2  c3   d4           a1   b2  c3   e9  ← only the last leaf
```

Now compare top down:

1. **Roots the same? Done.** Two billion keys verified identical by exchanging one hash
2. Roots differ? Compare the two children. **The left halves match, so half the data is ruled out at once**
3. Keep descending only where hashes differ, **until you reach the few small ranges that are actually different.** Sync those

The work is proportional to **how much differs**, and not to how much exists. Git uses the same idea to find what to fetch.

### What the client sees during a partition

The callout asks you to say this out loud, and it is a good summary of the whole model:

> "During a partition, both sides keep accepting writes. A client may not see a write made on the other side, and may read an older value. When the partition heals, non-conflicting writes propagate, and concurrent writes to the same key are either returned as siblings for the application to merge or resolved by last-write-wins, depending on how the table is configured. Nothing blocks, and convergence takes seconds to minutes."

### Reading the diagram

No new boxes. Put a different value on each of the three replicas in your head, then run a read through the coordinator. Which arrows carry data back, which carry a repair and **which repair would happen even if nobody ever read this key again?**

### What an interviewer will push on

*"Two clients write the same key on different sides of a partition. What happens?"* Both succeed. Version vectors show the writes are concurrent, so the store either returns both for the application to merge or applies last-write-wins and loses one. Replicas converge through read repair and periodic Merkle-tree comparison.

> **New words**
> - **Version vector:** per-node counters attached to a value, used to tell whether one version descends from another or they are concurrent.
> - **Last-write-wins:** resolving conflicts by keeping the value with the latest timestamp.
> - **Read repair:** updating stale replicas with the correct value when a read detects them.
> - **Merkle tree:** a tree of hashes that lets two parties find differing data by comparing few hashes.

### Check yourself

**1. Version A is `[X:2, Y:1]` and version B is `[X:2, Y:3]`. Which is it: A newer, B newer or concurrent?**
B is newer. It is equal on X and ahead on Y.

**2. Why is read repair alone not enough?**
It only fixes keys that are read. Rarely read keys can stay inconsistent indefinitely, so a background comparison is also needed.

## 7
### The item that would not die

Asha removes the blanket from her account's wishlist. Three days later **it is back.** She removes it again. The following week, it is back again.

This is one of the best bugs in distributed systems, and it follows with complete logic from the design so far.

### Watch it happen

The obvious implementation of `delete`: remove the key from the replicas.

1. `wish:asha` is on B, D and G
2. **G is down** for a few hours, with a failed disk controller
3. Asha deletes the key. **B and D remove it.** Two acknowledgements, success
4. G comes back. **G still has the key.** Nobody told it otherwise
5. That night, anti-entropy compares B with G

Now think like the anti-entropy process. **It sees a key that G has and B does not.** What does that mean?

> Either G received a write that B missed, and B needs it.
>
> Or the key was deleted while G was away, and G needs to drop it.

**The two situations look exactly the same.** And the process exists to repair missed writes, so it does its job: **it copies the key back to B and D.**

The delete has been undone, by the repair system, working correctly.

### Absence carries no information

That is the root of it. **"I have nothing for this key" cannot be distinguished from "I never heard of this key."** A delete expressed as an absence is invisible to the other replicas.

So a delete must be expressed as **a presence.** Write something that says it was deleted.

### Tombstones

To delete, **write a marker**, with a version like any other write:

```
before   wish:asha  →  {blanket}                     [B:4]
delete   wish:asha  →  ⚰ deleted at 2026-12-17       [B:5]
```

The marker is called a **tombstone.** Replay the story with it:

1. G is down
2. The delete writes a tombstone, `[B:5]`, to B and D
3. G comes back, holding `{blanket}` at `[B:4]`
4. Anti-entropy compares. **B has `[B:5]` and G has `[B:4]`. B is newer**
5. **The tombstone is copied to G.** The blanket stays gone

A deletion is now just another update, and all the existing machinery, versions, quorums, hints and repair, handles it with no special cases. A read that finds a tombstone returns *not found.*

```python
TOMBSTONE = object()

def delete(key):
    put(key, TOMBSTONE)

def get(key):
    v = resolve(read_replicas(key))
    return None if v is TOMBSTONE else v
```

(File sync needed the same thing, for the same reason: a phone that was offline must be told about a deletion.)

### But you cannot keep them for ever

A store where deletes only ever add data would fill up. So at some point **compaction removes old tombstones.** The question is when, and the answer has a trap in it.

Suppose tombstones are removed **after 1 hour**, and G was down **for 5 hours.** At hour 2, B and D throw away the tombstone. At hour 5, G returns with its blanket, **and there is once again nothing to say it was deleted.** The bug is back.

So the rule:

> **A tombstone must be kept until every replica is guaranteed to have seen it.**

In practice that is a fixed grace period that comfortably exceeds any outage you would tolerate. **Cassandra's default, `gc_grace_seconds`, is 10 days.** And it implies two operational rules, which are the callout:

- **Repair must run successfully within the grace period.** If anti-entropy takes 14 days to get round the cluster and tombstones live for 10, deleted data will return
- **A node that has been down longer than the grace period must not simply rejoin.** Its data may contain things whose tombstones are gone. Wipe it and rebuild it from its peers

That second rule has caught a lot of people: somebody powers on a machine that sat in a corner for a month, **and it reintroduces thousands of deleted records into production.**

### Tombstones cost something while they live

One more consequence, for the deep-dive conversation. They occupy space, and **a read has to step over them.** An application that uses the store as a queue, writing and deleting millions of items in one key range, ends up with a range that is almost entirely tombstones, and reads there become extremely slow. The usual advice is: **do not use an LSM store as a queue.**

### And "delete my data"

A last thought that a senior engineer might add. When a user invokes their right to erasure, **a tombstone does not erase anything.** The bytes remain in older SSTables until compaction rewrites those files, and in backups. A compliance deadline therefore needs either compaction guarantees or **crypto-shredding**: encrypt each user's data with their own key, and delete the key.

### Reading the diagram

The same boxes. Switch off **replica 3**, delete a key through the coordinator, wait and switch it back on. Then narrate that night's repair twice: once if deletes remove the key, and once if they write a tombstone.

### What an interviewer will push on

*"How do you delete a key in an eventually consistent store?"* By writing a versioned tombstone, because a replica that missed a plain delete would otherwise restore the key during repair. Tombstones are kept for a grace period longer than any tolerated outage, repair must complete within it and nodes down longer are rebuilt.

> **New words**
> - **Tombstone:** a marker recording that a key was deleted, replicated like a value.
> - **Grace period:** how long a tombstone is retained before it may be removed.
> - **Crypto-shredding:** making data unrecoverable by destroying the key it is encrypted with.

### Check yourself

**1. Why can't a replica simply remove a key to delete it?**
A replica that missed the delete still has the key, and during repair its copy looks like a write the others missed, so the key is restored.

**2. Tombstones are kept for 10 days. A node has been offline for 15. What should you do before bringing it back?**
Wipe its data and rebuild it from the other replicas. Otherwise it may resurrect keys whose tombstones have been removed.

## 8
### The cluster is 80% full

Capacity planning says that in six weeks the disks will be full. **We need to add 200 machines to a running cluster of 1,500, without the million reads a second noticing.**

This last step is mostly operations, which is a good place for a design interview to end, because it is where a candidate shows whether they have run anything.

### What adding a node actually involves

A new machine, N, joins. It takes positions on the ring, **and at that moment it becomes responsible for data it does not have.** Somebody has to send it several terabytes.

The sequence matters:

1. **N announces itself as joining.** It is given its ranges and **serves no reads for them yet**, since it would answer "not found" for everything
2. **Writes for those ranges go to both** the current owners and N, so that nothing written during the move is missed
3. **The existing owners stream the historical data to N**, in the background
4. When N has caught up and verified, **it is marked active** and begins serving reads
5. **Only then** do the previous owners delete their copies of those ranges

Note the shape: copy, keep both current, switch, clean up last. It is the same sequence as any live migration, from database resharding to moving a service.

### The naive version causes an outage

Do step 3 at full speed and watch. **The existing owners read terabytes off their disks as fast as they can.** Their disks are also serving live reads. p99 goes from 8 ms to 400 ms, requests time out, clients retry, **and an exercise in adding capacity has removed it.**

### Take a little from many

This is where virtual nodes from step 2 pay off. N takes **128 small ranges scattered around the ring**, so its data comes from **dozens of different machines, each giving up a small amount.**

| | One point on the ring | 128 virtual nodes |
|---|---|---|
| Who sends data to N | **One or two neighbours** | **~100 machines** |
| Each sender gives | ~2 TB | **~20 GB** |
| Impact on each | Severe, for hours | **Small** |
| Time to finish | Limited by one disk | Parallel |

### And throttle it

Even so, the transfer gets an explicit budget, **and live traffic always wins.**

```python
limiter = TokenBucket(rate_mb_s=40)

def stream(ranges, target):
    for chunk in read_chunks(ranges):
        while p99_read_latency_ms() > 15:
            sleep(5)                     # back off: users first
        limiter.wait(chunk.size_mb)
        target.receive(chunk)
        checkpoint(chunk.end)            # resumable
```

Three properties in eight lines: **a rate cap, a feedback loop on the latency users see and a checkpoint so that an interruption does not restart a six-hour transfer.** It is the same token bucket as the rate limiter lesson.

At 40 MB a second from each of 100 senders, 2 TB arrives in under ten minutes of pure transfer. With back-off during busy periods, call it an hour or two. Nobody is in a hurry.

### One at a time, or a few

And the 200 machines do not all join at once. **Add a few, wait for them to become active, look at the graphs, add a few more.** If something is wrong with the new hardware or the new image, you want to find out with 5 machines in the ring and not 200.

### Plan for a failure in the middle

The callout: **plan capacity so that losing a node during growth is still safe.** It is worth walking through why this is a distinct risk.

During the migration, some ranges are in motion. **Then a disk dies on one of the senders.** Now, at once:

- The ranges it held are down to two good copies, so **they must be re-replicated, which is more streaming**
- Its share of live traffic moves to its peers, **which are already working harder than usual**
- And if the cluster was at 80% of its disk, **there may not be room for the re-replicated data**

So the headroom rule: a cluster should be able to **lose a node, or better a zone's worth of capacity, and still hold all its data and serve its peak load.** In practice that means starting to expand at 50 to 60% and not at 80%. **The time to add capacity is while you do not yet need it**, because adding it consumes some.

### Removing is the mirror image

A machine to be retired **streams its ranges out first and leaves the ring last.** A machine that died unexpectedly cannot do that, so the other replicas of its ranges rebuild a third copy on new owners. It is worth waiting a little before starting that: a node that reboots in ten minutes should be handled by hinted handoff, and not trigger terabytes of copying.

### What to watch

The dashboard for running this store, roughly in order of how often it saves you:

1. **p99 read and write latency**, per node, to find the one bad machine
2. **Disk usage, and its forecast**
3. **Ranges with fewer than 3 healthy copies.** This should be zero, and it is the number that predicts data loss
4. **Time since the last successful repair**, because of the tombstone rule
5. Pending compactions and pending hints

### The whole answer, in one minute

> "Keys are placed with consistent hashing and virtual nodes, three replicas in three zones, and any node can coordinate. Reads and writes use quorums, 2 and 2 by default, and if replicas are unreachable a stand-in takes the write with a hint, so we stay writable. Each node is an LSM tree. Divergence is detected with version vectors and repaired by read repair and Merkle-tree anti-entropy, and deletes are tombstones kept longer than the repair cycle. Capacity changes stream small ranges from many peers, throttled, and we expand well before the disks are full."

### Reading the diagram

The complete picture. Add a fourth replica box in your head, labelled *joining*. Draw which arrows reach it in the first minute, when it receives writes and no reads, and which reach it an hour later.

### What an interviewer will push on

*"You need to double the cluster's capacity with no downtime. How?"* Add nodes incrementally. Each takes many small ranges, receives new writes immediately, is backfilled from many peers at a throttled rate and serves reads only once caught up. Keep enough headroom that a failure during the migration is safe.

> **New words**
> - **Rebalancing:** moving data between nodes so that load is spread over the current set of nodes.
> - **Re-replication:** creating new copies of data after a replica is lost.
> - **Headroom:** spare capacity kept available for failures and growth.

### Check yourself

**1. Why does a joining node receive writes before it serves reads?**
It must not miss writes made during the transfer, and it must not answer reads until it has the historical data, or it would report existing keys as missing.

**2. Why do virtual nodes make adding a machine less disruptive?**
The new machine takes small ranges from many existing machines, so each one sends only a little data, in parallel.

**3. Which single metric best predicts data loss in this system?**
The number of key ranges with fewer healthy replicas than intended.
