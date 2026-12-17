## 1
### A coat check

You hand over a coat and get a ticket with a number. Later you hand over the ticket and get your coat. You do not know which rail it hung on, and you do not care.

An **object store** is that, for files.

```
PUT  /holiday-photos/goa/beach-014.jpg     here are 4 MB of bytes
GET  /holiday-photos/goa/beach-014.jpg     give me those bytes back
DELETE, LIST
```

Amazon S3, Google Cloud Storage and Azure Blob Storage are object stores. The interface has about four operations. **You store a whole thing under a name and get it back by that name.** You do not edit byte 4,000 in the middle. To change an object, you replace it.

This lesson is about what is behind the counter.

### Requirements

| Requirement | What it means |
|---|---|
| **Scale** | Trillions of objects, exabytes of data. An exabyte is a million terabytes |
| **Durability** | **Essentially never lose an object.** S3 advertises eleven nines: 99.999999999% per year |
| **Availability** | Reads and writes work through disk, machine and rack failures |
| **Consistency** | After a PUT succeeds, a GET returns the new object |
| **Cost** | Around ₹2 per gigabyte per month. **Margins live in the details** |

A word on the second, since the two middle words are often confused. **Durability** asks *will my bytes still exist?* **Availability** asks *can I reach them right now?* A region that is offline for an hour has an availability problem. If it comes back with all the data, its durability was perfect.

To feel eleven nines: **store ten million objects and you would expect to lose one roughly every ten thousand years.** At any scale where disks fail every few minutes, that is an ambitious promise.

### Look at what is being stored

Take the beach photo. Storing it actually creates two very different things.

**Something that describes it:**

```json
{
  "bucket": "holiday-photos",
  "key": "goa/beach-014.jpg",
  "size": 4194304,
  "owner": "asha",
  "created": "2026-12-17T10:42:00Z",
  "checksum": "9f2c…",
  "location": "extent 88123, offset 512000"
}
```

About **half a kilobyte.** This is **metadata.**

**And the photo itself:** 4 MB of bytes that mean nothing to the system. This is **data.**

### Now multiply each by a trillion

```
                    one object     a trillion objects

metadata               500 bytes          500 TB
data                     4 MB             4 EB
```

The data is **eight thousand times larger.** But size is the least of the differences:

| | Metadata | Data |
|---|---|---|
| Shape | **Billions of tiny records** | Huge streams of bytes |
| Typical operation | Look up one key. List a prefix. Update atomically | **Write once, read start to finish** |
| Needs | Indexes, ordering, transactions | **Throughput and cheap capacity** |
| Changes? | Yes | **Never.** Immutable once written |
| Belongs on | SSDs, in a partitioned database | **Large, cheap spinning disks** |
| Fails by | Becoming slow or inconsistent | Disks dying |

Nothing that is good at the left column is good at the right. A database would choke on exabytes of photos. A farm of cheap disks cannot answer "list everything under `goa/`".

### So split them

This is the first decision, and everything else hangs on it: **two separate systems.**

```
                 ┌──────────────┐
  client ──────▶ │  front end   │
                 └───┬──────┬───┘
                     │      │
          names      ▼      ▼      bytes
              ┌──────────┐ ┌──────────────┐
              │ metadata │ │   storage    │
              │ database │ │   nodes      │
              └──────────┘ └──────────────┘
```

- The **metadata service** maps a name to where the bytes are
- **Storage nodes** hold bytes and know nothing about names, buckets or users
- A stateless **front end** speaks HTTP, authenticates and coordinates the two

They are often called the **metadata plane** and the **data plane**, and each can now scale, fail and be improved on its own.

### Where else you have seen this

It is a pattern worth recognising, because it recurs: **a small, smart index pointing at large, dumb, immutable content.** A filesystem has inodes and disk blocks. File sync had file records and chunks. Git has a tree of names pointing at blobs. A library has a catalogue and shelves.

### Reading the diagram

Three boxes: a **client**, a **front end** and **metadata, range-partitioned.** The storage nodes appear in the next step. For now, take a GET of the beach photo and say what the front end must learn from the metadata box before it can fetch a single byte.

### What an interviewer will push on

*"Design S3."* Begin by splitting metadata from data and saying why: trillions of small records needing indexes and atomic updates against exabytes of immutable bytes needing cheap capacity. Then walk a write, and take durability, erasure coding and repair in turn.

> **New words**
> - **Object:** a named, immutable blob of bytes stored and retrieved as a whole.
> - **Metadata plane / data plane:** the part of the system that tracks names and locations / the part that stores the bytes.
> - **Durability:** the probability that stored data is not lost.

### Check yourself

**1. A data centre loses power for two hours and returns with every byte intact. Was that a durability failure or an availability failure?**
An availability failure. The data was unreachable for a while and none of it was lost.

**2. Give one reason not to store object bytes in the same database as the metadata.**
The bytes are thousands of times larger and need cheap sequential capacity, while metadata needs indexed, transactional access to small records.

## 2
### Two writes, and a crash between them

A PUT of the beach photo must do two things: **store 4 MB on disks, and record the name in the metadata database.** They are different systems, so there is no single transaction around both. The machine doing the work can die between them.

So there is one question: **which first?**

### Try the name first

```
1.  metadata:  goa/beach-014.jpg → extent 88123        ✓
        ── crash ──
2.  write the bytes to extent 88123                    ✗ never happened
```

What has been left behind? **A name that points at nothing.** Asha lists her bucket and sees `beach-014.jpg`. She clicks it and gets an error. The system is claiming to hold a file that it does not have, **and for a storage service that is about the worst thing it can say.**

### Try the bytes first

```
1.  write the bytes to extent 88123                    ✓
        ── crash ──
2.  metadata:  goa/beach-014.jpg → extent 88123        ✗ never happened
```

What has been left behind? **Four megabytes on disk that no name refers to.** Asha never received a success response, so she retries, and the retry works. **Nobody can see the orphaned bytes.** They waste a little space until a background job notices that nothing points to them and deletes them.

Compare the two:

| | Name first | **Bytes first** |
|---|---|---|
| After a crash | **A broken object, visible to the user** | Some unreferenced bytes |
| User's experience | "You lost my file" | "The upload failed. I tried again" |
| Cleanup | Hard, and urgent | **Easy, and whenever convenient** |

So the rule, which generalises far beyond this system:

> **Write the content first and publish the pointer to it last.** The metadata commit is the moment the object comes into existence.

### The full path of a PUT

```python
def put(bucket, key, stream):
    # 1. where should this go? three nodes, three racks
    nodes = placement.choose(replicas=3, spread_by="rack")

    # 2. stream the bytes to all three at once
    loc, checksum = write_to_all(nodes, stream)
    #    returns only when all three have it on disk

    # 3. only now, make it exist. one atomic write
    metadata.commit(bucket, key, location=loc, checksum=checksum)

    return 200
```

Three things to point at:

- **Placement spreads the copies over different racks.** A rack shares a power strip and a network switch. Three copies in one rack is one copy, as far as a tripped breaker is concerned
- **The front end does not answer until the bytes are durable.** A 200 is a promise
- **Step 3 is a single atomic write.** A reader sees the old object or the new one, never half of one

### Overwrites come out right for free

Asha re-uploads an edited `beach-014.jpg`. The same code runs: **new bytes go to a new place**, and then the metadata record is switched to point at them.

During the upload, readers get the old photo, complete. After the commit, they get the new photo, complete. **There is no moment at which anyone can read a mixture**, because the old bytes were never touched. They become unreferenced, and are collected later.

### Extents

One term from the code. Storage nodes do not keep a separate file per object. They append objects, one after another, into large files of perhaps a gigabyte called **extents.**

```
extent 88123  (1 GB, append-only)
┌──────────┬────────────┬───────┬──────────────┬───
│ obj A    │ beach-014  │ obj C │ obj D        │ ...
└──────────┴────────────┴───────┴──────────────┴───
           ▲
           offset 512,000, length 4,194,304
```

So an object's location is **an extent id, an offset and a length.** Once an extent is full it is **sealed** and never written again. Both facts, packing and sealing, will pay off in later steps.

### Checksums

One more field in the commit: a **checksum**, a short fingerprint computed from the bytes. On every read, it is recomputed and compared. Disks occasionally return wrong data without reporting any error, **and a storage system that does not check will serve corrupted photos with complete confidence.** If the check fails, read another copy.

### Reading the diagram

New boxes: **placement** and three **nodes**, in rack 1, rack 2 and rack 3, with the change marked **+ replicated extents.** Number the arrows for a PUT in the order they happen. **The arrow to the metadata box should get the last number.** Then kill the front end between each pair of numbers and say what Asha sees.

### What an interviewer will push on

*"In what order do you write the data and the metadata, and why?"* Data first, to replicas in different failure domains, then an atomic metadata commit. A crash in between leaves unreferenced bytes for garbage collection. The reverse order can leave a name that points at data which doesn't exist.

> **New words**
> - **Extent:** a large append-only file into which many objects are written.
> - **Checksum:** a short value computed from data, used to detect corruption.
> - **Failure domain:** a set of components that can fail together, such as machines in one rack.

### Check yourself

**1. The server crashes after the bytes are stored and before the metadata commit. Can any client read the object?**
No. Nothing references the bytes, so from a client's point of view the object was never created.

**2. Why place the three copies in three different racks?**
A rack shares power and networking, so a single failure can take out everything in it. Copies in different racks do not fail together.

## 3
### Three copies of an exabyte

Three copies on three racks is safe and simple. Now look at the bill.

```
customer data           1 EB
stored as 3 copies      3 EB
drives at 20 TB each    150,000 drives
```

For every byte a customer pays for, **we buy three.** At this scale, the extra two exabytes are **billions of rupees** in drives, plus the buildings and the electricity.

Can we get the same safety for less? Remarkably, yes.

### Start with a trick you already know

I give you two numbers, and tell you to keep both safe: **7 and 5.**

You could copy each: `7, 5, 7, 5`. Four numbers, and you can lose some.

Or keep a third number, **their sum: `7, 5, 12`.** Three numbers. Now lose **any one**:

- Lost the 7? `12 − 5 = 7`
- Lost the 5? `12 − 7 = 5`
- Lost the 12? `7 + 5 = 12`

**With 50% extra storage in place of 100%, we survive the loss of any one item.** The sum is called **parity.** That is the whole idea. The rest is doing it with more pieces and cleverer arithmetic.

### Erasure coding

Take a chunk of data and cut it into **6 equal pieces.** Compute **3 more** pieces from them, using a generalisation of the sum called **Reed-Solomon coding.** You now have 9 fragments, with a property that sounds too good:

> **Any 6 of the 9 are enough to rebuild the original exactly.** It does not matter which 6.

```
data fragments      parity fragments
┌──┬──┬──┬──┬──┬──┐ ┌──┬──┬──┐
│D1│D2│D3│D4│D5│D6│ │P1│P2│P3│
└──┴──┴──┴──┴──┴──┘ └──┴──┴──┘
  ✗        ✗           ✗         three lost
  
  D2 D4 D5 D6 P2 P3  ──▶  original, bit for bit
```

So **any three disks can fail** and nothing is lost. Each fragment goes on a different machine, spread over racks.

### Compare

| | 3 copies | **6 + 3 erasure coding** | 12 + 4 |
|---|---:|---:|---:|
| Stored per byte of data | 3.0× | **1.5×** | **1.33×** |
| Failures survived | 2 | **3** | **4** |
| For 1 EB of data, buy | 3 EB | **1.5 EB** | 1.33 EB |

Read the middle column against the first. **Half the drives, and it survives one more failure.** At 12 + 4, the scheme large providers are closer to, one exabyte of customer data needs 1.33 EB in place of 3. **The saving is about 80,000 drives.**

### So why not use it for everything?

Because it costs in other places, and being able to say where is the real answer.

- **Computation.** Encoding takes CPU, on every write
- **Small writes are awful.** To erasure-code a 10 KB object, you split it into six slivers and write nine tiny fragments to nine machines
- **Reads touch more machines.** A normal read gathers from six disks, and waits for the slowest of them
- **Repair is expensive.** With copies, replacing a lost copy means reading one. **With 6 + 3, rebuilding one lost fragment means reading six fragments** over the network

### The design that gets both

So do it in two stages, and this is where the sealed extents from the previous step come in.

1. **New data is written as three plain copies.** Fast, simple, good for small writes
2. **When an extent fills up and is sealed**, a background job reads it, **erasure-codes the whole gigabyte at once** and then deletes the copies

```python
for extent in sealed_extents(replicated=True):
    fragments = reed_solomon.encode(extent.read(), data=12, parity=4)
    locations = placement.spread(fragments, by="rack")

    verify_can_decode(locations)          # prove it before trusting it
    metadata.switch(extent, to=locations) # readers now use fragments
    extent.schedule_replica_deletion(after=days(7))
```

Each disadvantage has been avoided. Small writes hit the replicated tier. Encoding happens off the request path, **on a large block, where it is efficient.** And nearly all bytes in the system are old, **so nearly all bytes get the cheap representation.**

Note the order in the code: **write the fragments, verify that they decode, switch the pointer and delete the copies later.** It is "bytes first, pointer last" again, with a week's caution before anything is destroyed.

### A second dial

One more sentence, if the interviewer wants depth. Azure's storage team published a variant called **Local Reconstruction Codes**, which adds parity over smaller groups so that **the common case, one lost fragment, can be repaired by reading half as many fragments.** It spends a little space to make repair much cheaper.

### Reading the diagram

The boxes are the same as in the last step. **What changes is what is inside the three node boxes**: whole copies of an extent today, fragments of it next week. Draw sixteen small squares spread over the racks, cross out any four and convince yourself that a GET still works.

### What an interviewer will push on

*"How do you get high durability without paying for three copies of an exabyte?"* Erasure coding: split into k data fragments and compute m parity fragments, and any k rebuild the data, so 12+4 survives four failures at 1.33× overhead. Write new data replicated and recode extents once sealed. Name the costs: CPU, read fan-out and repair traffic.

> **New words**
> - **Erasure coding:** encoding data into fragments so that it can be rebuilt from a subset of them.
> - **Parity:** redundant data computed from the original, used to reconstruct lost parts.
> - **Storage overhead:** bytes stored per byte of customer data.

### Check yourself

**1. With 6 data and 3 parity fragments, four fragments are lost. Can the data be recovered?**
No. Five remain and six are needed.

**2. What is the storage overhead of 10 data plus 4 parity fragments?**
1.4×.

## 4
### A disk dies every few minutes

With 100,000 drives, and each failing perhaps once every five years:

```
100,000 drives ÷ (5 years)  ≈  55 failures a day
                            ≈  one every 26 minutes
```

**Disk failure is not an incident. It is background noise.** Nobody is paged. The system must notice and repair it by itself, all day, for ever.

### The race

When a drive dies, nothing is lost yet: the data has parity. But **the safety margin has shrunk.** An extent that could survive four failures can now survive three.

It stays that way until the missing fragments are rebuilt. So durability is, quite literally, a race:

> **Can we repair faster than failures accumulate?** Data is lost only if more drives fail, among the ones holding the same extent, before the repair finishes.

That makes **repair time** one of the most important numbers in the system.

### Repair it the obvious way

A 20 TB drive dies. Install a new one, and rebuild its contents onto it.

```
20 TB, written to ONE new drive at 200 MB/s
  = 100,000 seconds
  = 28 hours
```

**Over a day at reduced safety.** And the new drive is the bottleneck: it does not matter how many machines help with reading, because one spindle must write it all.

### Repair it in parallel

Now drop the assumption that the data must go back onto one drive. The dead drive held fragments of, say, **20,000 different extents.** Each of those extents has its other fragments on **different drives, all over the fleet.**

So make each repair a separate task, and **let each write its rebuilt fragment to a different drive that has space.**

```
drive 4117 dies. it held fragments of 20,000 extents

  extent 88123  → read 12 fragments, rebuild, write to drive 2201
  extent 88124  → read 12 fragments, rebuild, write to drive 9038
  extent 91007  → read 12 fragments, rebuild, write to drive 6612
  ...                                              (all at once)
```

A thousand drives each write 20 GB:

```
20 GB at 200 MB/s  =  100 seconds
```

**28 hours has become a couple of minutes**, or perhaps half an hour once it is throttled so as not to disturb customers. No new hardware is needed at the time. A technician replaces dead drives on a weekly round, and they join as empty capacity.

This is the reason that placement deliberately **scatters each drive's neighbours widely.** The more drives share extents with this one, the more drives can help when it dies.

### Do the most dangerous first

The repair queue is a priority queue, **ordered by how close each extent is to being lost.**

```python
def priority(extent) -> int:
    remaining = extent.healthy_fragments - extent.needed
    return remaining          # 0 = one more failure loses data
```

```
extent 55012   12 of 16 healthy, needs 12   margin 0   ◀── NOW. drop everything
extent 88123   15 of 16 healthy, needs 12   margin 3   ◀── routine
```

When a rack fails and millions of extents are degraded at once, **this ordering is the difference between a slow afternoon and data loss.**

### The failures that make no noise

There is a second kind of failure, and it is nastier. A drive is running happily. **One sector on it has silently gone bad**: it returns wrong bytes, or cannot be read.

No alarm fires, because **nobody has tried to read it.** The photo stored there was uploaded in 2019 and not viewed since. So the fragment can sit there, broken, for years. **You believe that you have 16 good fragments and you have 14.** And you find out on the day that two drives die and you need them.

These are called **latent errors**, and the defence is to go looking. A background process called a **scrubber** reads every byte in the system, continuously, and verifies checksums:

```python
for fragment in all_fragments(oldest_verified_first=True):
    if checksum(fragment.read()) != fragment.expected:
        repair_queue.add(fragment.extent)
    fragment.mark_verified(now())
    throttle()                      # a full pass takes a few weeks
```

A full pass might take two to four weeks. **So no corruption can hide for longer than that.**

It is the same logic as testing backups. **A copy that you have never read is a copy that you hope you have.**

### Failures that arrive together

One more point, which separates a good durability answer from an arithmetic one. The eleven nines calculation assumes that drives fail **independently.** They do not:

- **A batch of drives** from the same factory week, with the same firmware bug
- **A rack** losing power
- **A cooling failure** heating a whole row
- **A software bug**, which is perfectly correlated across every drive in the world

So placement also spreads fragments across racks, rooms and drive batches. The last bullet cannot be solved by placement at all, and is the subject of step 7.

### Reading the diagram

A new box: **repair + scrub**, with arrows into the storage nodes. Kill the node in rack 1 and draw where the reads for rebuilding come from and where the writes go. **If all your write arrows point at one box, you have designed the 28-hour version.**

### What an interviewer will push on

*"A disk fails. Walk me through what happens."* Its fragments are now missing, so affected extents go into a repair queue ordered by remaining redundancy. They are rebuilt in parallel from surviving fragments onto many different drives, which makes repair take minutes and not a day. Separately, a scrubber verifies checksums so silent corruption is found before it is needed.

> **New words**
> - **Scrubbing:** periodically reading stored data to verify its checksums and detect corruption.
> - **Latent error:** data corruption or unreadability that goes unnoticed until the data is read.
> - **Correlated failure:** failures of several components from a shared cause.

### Check yourself

**1. Why does shorter repair time improve durability?**
Data is lost only if further failures hit the same extent before it is repaired. A shorter window makes that less likely.

**2. Extent X can tolerate 0 more failures and extent Y can tolerate 3. Which is repaired first?**
X. One more failure would lose it.

## 5
### "Show me what's in the goa folder"

Asha opens her photo app, which calls:

```
LIST  holiday-photos/  prefix=goa/  max=1000
```

A first thing to know: **there are no folders.** There is a flat collection of keys that happen to contain slashes. `goa/` is not a thing that exists. It is the beginning of some strings. "Listing a folder" means **finding all the keys that start with `goa/`.**

How hard that is depends entirely on how the metadata is partitioned, and there are two obvious ways.

### Partition by hash

Hash each key and use the hash to choose a metadata server. Load spreads beautifully.

```
goa/beach-013.jpg   → server 7
goa/beach-014.jpg   → server 2
goa/beach-015.jpg   → server 9
```

Now serve the LIST. **Asha's keys are scattered over every server**, by design. So the query must be sent to all of them, say 5,000, and their answers sorted and merged. **To show one screen of photos.** Unworkable.

### Partition by range

Keep keys **in sorted order**, and give each server a contiguous span of them.

```
server 1   asha/…            →  holiday-photos/delhi/…
server 2   holiday-photos/goa/…  →  holiday-photos/kerala/…     ◀── all of goa/
server 3   holiday-photos/leh/…  →  invoices/2026/…
server 4   invoices/2027/…   →  zoya/…
```

In sorted order, **everything starting with `goa/` is next to each other.** The LIST goes to server 2, seeks to the first matching key and reads forward a thousand entries. One server, one sequential scan.

Pagination is natural too: *"give me the next thousand after `beach-1013.jpg`."*

So **the metadata is range partitioned**, which is the label that has been on that box since step 1.

### The trap

Range partitioning has a characteristic failure, and there is a classic way to hit it.

A company stores its application logs, with keys that any sensible person would choose:

```
logs/2026-12-17T10:42:01-host7.gz
logs/2026-12-17T10:42:01-host9.gz
logs/2026-12-17T10:42:02-host3.gz
logs/2026-12-17T10:42:02-host7.gz
```

They write 40,000 objects a second. Ask where each new key goes. **Timestamps only increase, so every new key sorts after all the previous ones. Every write lands at the same end of the same range.**

```
range 1   logs/2026-10…        idle
range 2   logs/2026-11…        idle
range 3   logs/2026-12-01…16   idle
range 4   logs/2026-12-17T10…  ████████████████  40,000 writes/s, one server
```

A system with 5,000 metadata servers is performing like a system with one. It is the same problem as a sequential primary key in the globally consistent SQL lesson.

### Splitting, and its limit

The system's first response is automatic. **A range that becomes too large or too busy is split in two**, and one half is moved to another server. There is no data to copy but metadata.

```python
for r in ranges:
    if r.size > MAX_SIZE or r.requests_per_sec > MAX_RATE:
        mid = r.median_recent_key()
        left, right = r.split_at(mid)
        balancer.move(right, to=least_loaded_server())
```

For most hot spots, this solves it. A bucket that suddenly becomes popular is split into twenty ranges over twenty servers within minutes. S3 does this, which is why its guidance on randomising key names has relaxed over the years.

**For purely increasing keys, though, splitting does not help.** Split range 4 in two, and a second later all new keys are beyond the split point, in the new right-hand half. **The hot spot moves with the clock.**

### So it is partly the user's schema

The fix for that case is in the key design: **put something that varies before the timestamp.**

```
bad    logs/2026-12-17T10:42:01-host7.gz
good   logs/host7/2026-12-17T10:42:01.gz
good   logs/a3/2026-12-17T10:42:01-host7.gz     (a3: hash of host)
```

With the host first, writes go to as many places as there are hosts. And notice the trade in the middle line: listing *"all of host 7's logs on the 17th"* has become easy, and listing *"all logs from 10:42, every host"* has become a scan of every host's prefix. **The key order decides which questions are cheap.**

### Listing and consistency

One more thing interviewers ask. **If Asha uploads a photo and immediately lists the folder, is it there?**

It should be. Because the object comes into existence with one atomic commit to the metadata, and LIST reads that same metadata, **a committed object appears in the next listing.** S3 was eventually consistent here for many years, which caused endless bugs in data pipelines, and became strongly consistent in December 2020. Designing the metadata store to provide it is the right default.

What is not promised is a **snapshot across pages.** A listing of a million keys takes a thousand calls over a minute, and objects may be added or removed while it runs.

### Reading the diagram

No new boxes. Open up the **metadata** box and draw four ranges inside it. Serve Asha's LIST from one of them. Then pour 40,000 timestamped log keys a second in, and shade the range that catches fire.

### What an interviewer will push on

*"How do you partition the metadata so that listing by prefix is efficient?"* By key range, so keys sharing a prefix are contiguous on one server, with automatic splitting of large or busy ranges. Then raise the trade: sequential keys such as timestamps concentrate writes on the last range, and splitting doesn't fix that, so the key needs a varying prefix.

> **New words**
> - **Range partitioning:** dividing data among servers by contiguous spans of sorted keys.
> - **Hot range:** a partition receiving a disproportionate share of traffic.
> - **Prefix listing:** returning all keys that begin with a given string.

### Check yourself

**1. Why is a prefix listing expensive if metadata is partitioned by hash?**
Keys with the same prefix are scattered over all partitions, so every partition must be queried and the results merged.

**2. A busy range keyed by timestamp is split in two. Why does the hot spot persist?**
New keys are always larger than existing ones, so they all land in the right-hand half.

## 6
### The other extreme

So far the example has been a 4 MB photo. Now a customer arrives who runs a fleet of temperature sensors. **Each reading is stored as its own object, of 2 KB.** There are fifty billion of them.

In total that is only **100 TB**, which is nothing for this system. And it can bring it to its knees.

### Why small is hard

Price what a naive system does for **one 2 KB object**:

- **A file on each of three disks.** Each needs a filesystem inode and at least one 4 KB block. **2 KB of data occupies 8 KB, per copy**
- **A disk seek to read it.** A spinning disk spends about 8 ms moving its head to the right place, and then **0.01 ms** actually reading 2 KB
- **A metadata record** of about 500 bytes, a quarter of the size of the object

Look at the middle bullet. **The disk spends 99.9% of its time getting there.**

```
time to read, one spinning disk

4 MB photo     seek 8 ms  + transfer 20 ms     →  70% useful
2 KB reading   seek 8 ms  + transfer 0.01 ms   →  0.1% useful
```

A disk can do about **120 seeks a second.** So a drive that can deliver 200 MB/s of large objects delivers **240 KB/s** of these. And fifty billion objects is fifty billion files for the storage nodes' filesystems to track, **whose own indexes no longer fit in memory**, so finding a file costs further seeks.

### Pack them

The answer was already introduced in step 2, and here is why it matters. **Do not store objects as files. Append them, one after another, into a large extent.**

```
extent 90211   (one 1 GB file)
┌──────┬──────┬──────┬──────┬──────┬──────┬────
│ r-01 │ r-02 │ r-03 │ r-04 │ r-05 │ r-06 │ ...   500,000 readings
└──────┴──────┴──────┴──────┴──────┴──────┴────
   0    2,048  4,096  6,144  8,192  10,240
```

and in the metadata, each object's location is three numbers:

```
sensor/8812/10-42-01  →  extent 90211, offset 6144, length 2048
```

To read it: **open the extent, seek to 6,144, read 2,048 bytes.**

Look at what changed:

| | One file per object | **Packed** |
|---|---|---|
| Files for 50 billion objects | 50 billion | **~100,000** |
| Writing 500,000 objects | 500,000 random writes | **One sequential 1 GB write** |
| Wasted space per object | ~6 KB | **Almost none** |
| Erasure coding | Absurd at 2 KB | **Natural, on the whole extent** |
| Reading objects written together | A seek each | **One read gets thousands** |

A single read still costs a seek, so a cache of hot objects on SSD helps. But the system is no longer drowning in files. Facebook built a system called **Haystack** on exactly this idea, for billions of photo thumbnails.

### Deleting from the middle

Now the price, which is the callout. A sensor owner deletes reading `r-03`.

**You cannot remove bytes from the middle of a gigabyte file** without rewriting everything after them. And if the extent is sealed and erasure coded, you cannot touch it at all. So deletion is done in the metadata only: the record goes, **and the bytes stay where they are, as a hole.**

```
extent 90211, six months later
┌──────┬░░░░░░┬░░░░░░┬──────┬░░░░░░┬░░░░░░┬────
│ r-01 │ dead │ dead │ r-04 │ dead │ dead │ ...   30% live
└──────┴░░░░░░┴░░░░░░┴──────┴░░░░░░┴░░░░░░┴────
```

The customer has deleted 70% of this extent **and we are still storing, and paying for, all of it.**

### Compaction

So a background job reclaims the space. It finds extents that are mostly holes, **copies the live objects into a new extent**, updates their locations and deletes the old one.

```python
for extent in sealed_extents():
    live = metadata.live_objects_in(extent)
    if size_of(live) / extent.size > 0.6:
        continue                                  # not worth it yet

    for obj in live:
        new_loc = writer.append(extent.read(obj))
        metadata.move_if_unchanged(obj, old=obj.location, new=new_loc)

    extent.delete_after(grace=days(3))            # let in-flight reads finish
```

Three details in it are worth pointing at:

- **The threshold.** Compacting an extent that is 95% live would copy a gigabyte to reclaim 50 MB. Wait until there is enough to gain
- **`move_if_unchanged`.** The customer may have overwritten or deleted the object while we were copying it. A conditional update means **compaction never resurrects a deleted object**
- **The grace period.** A reader may have looked up the old location a second ago and be about to read it

This trade is called **write amplification**: the system rewrites bytes that nobody changed, in exchange for space. It is the same bargain as compaction in an LSM tree.

### Put related things together

One refinement if there is time. **Objects that will be deleted together should be packed together.** If a day's sensor readings share extents, then when the 30-day retention rule removes that day, **whole extents become empty and are simply deleted**, with no copying at all. Placement by expected lifetime can remove most compaction work.

### Reading the diagram

No new boxes. Zoom into one **node** box and draw an extent with six objects in it. Read the fourth. Delete the second, third and fifth, and say what the disk looks like. Then run compaction and say **which box's contents had to be updated besides the disk.** It is the metadata.

### What an interviewer will push on

*"A customer stores 50 billion 2 KB objects. What goes wrong?"* Per-object files waste space, multiply filesystem metadata and make every access seek-bound. Pack objects into large append-only extents and store extent, offset and length per object. Deletes leave holes, so run compaction past a threshold, with conditional location updates.

> **New words**
> - **Compaction:** rewriting live data from partly empty files into new ones to reclaim space.
> - **Write amplification:** extra bytes written by the system beyond what clients wrote.

### Check yourself

**1. How is a single 2 KB object located inside a 1 GB extent?**
Its metadata record holds the extent id, the offset within the extent and the length.

**2. An extent is 95% live. Should it be compacted?**
No. Copying almost a gigabyte to reclaim about 50 MB is a poor trade. Wait until a larger share is dead.

## 7
### What actually loses data

We have been very thorough. Sixteen fragments over different racks, checksums on every read, repair in minutes, a scrubber looking for bit rot. The arithmetic says eleven nines.

So here is a Friday afternoon.

### The script

An engineer is cleaning up old test data. The job deletes every object whose key starts with the value of a variable.

```python
prefix = os.environ.get("CLEANUP_PREFIX", "")

for obj in store.list(bucket="prod-uploads", prefix=prefix):
    store.delete(obj.key)
```

The variable is not set in the new environment. `prefix` is the empty string. **Every key in the world starts with the empty string.**

The job runs for forty minutes before anybody looks. **Eleven million customer files are deleted.**

### Now ask what our safeguards did

Go through them one by one.

- **Sixteen fragments across racks?** **All sixteen were deleted.** Perfectly
- **Replication to a second region?** **The deletes were replicated to it**, within seconds
- **Checksums?** Nothing was corrupted
- **Fast repair?** There is nothing to repair. The system is in a consistent state
- **The scrubber?** Reports all healthy

Every mechanism worked exactly as designed. **Redundancy protects against hardware failing. It offers nothing against a valid instruction to destroy the data**, because to the system, a mistaken delete and an intended one are the same request.

That is the callout of this step: **a buggy cleanup job or a wrong lifecycle rule destroys all copies faithfully.** When large storage systems have lost customer data, the story is very often of this kind, and hardly ever "too many disks failed at once".

So durability needs a second set of defences, against **ourselves.**

### Defence 1: versioning

With versioning on, **a DELETE does not remove anything.** It adds a marker saying that the object is deleted. An overwrite does not replace. It adds a new version.

```
goa/beach-014.jpg
   v3   delete marker          ← what GET sees: "not found"
   v2   4.1 MB   17 Dec        ← still here
   v1   4.0 MB   02 Dec        ← still here
```

Undoing the Friday script becomes: **remove eleven million delete markers.** An hour's work, and no data was ever gone.

### Defence 2: delay the irreversible part

Even when bytes are meant to go, when versions expire or a bucket is deleted, **garbage collection waits.** Unreferenced data is kept for some days before its space is reused.

```python
def collect(extent):
    if extent.unreferenced_since > now() - days(7):
        return                     # not yet. a human may still want it back
    extent.destroy()
```

That week is the window in which somebody notices. **The principle is to separate "stop showing this" from "destroy this"**, and to put time between them. It also protects against a bug in the garbage collector itself, which is a program whose entire job is deleting data.

### Defence 3: rate limits and tripwires

Look at the shape of the accident: **eleven million deletes in forty minutes, on a bucket that normally sees two thousand a day.** That is detectable while it is happening.

```python
def check_delete_rate(bucket):
    rate = deletes.in_last(minutes=5, bucket=bucket)
    if rate > 100 * baseline(bucket):
        pause_deletes(bucket)
        page(owner(bucket), f"deletes on {bucket} are {rate:,} in 5 min")
```

The script would have been stopped after a few thousand objects. **Destructive operations deserve a speed limit even when each one is authorised.** The same applies to our own internal jobs: repair, compaction and lifecycle processing should all have caps on how much they may remove per hour.

### Defence 4: somewhere the mistake cannot reach

For the data that matters most, a copy that **the same credentials and the same code cannot delete**: object lock, which refuses deletion until a date even for an administrator, or a backup in a separate account. This is also the answer to ransomware, and to a disgruntled employee.

### Match the defence to the threat

It is a good table to be able to produce:

| Threat | Redundancy | Versioning | Delayed GC | Rate limit | Locked copy |
|---|:---:|:---:|:---:|:---:|:---:|
| A disk dies | **Yes** | | | | |
| A rack burns | **Yes** | | | | |
| Silent corruption | **Yes**, with scrubbing | | | | |
| **A wrong delete script** | **No** | **Yes** | **Yes** | **Yes** | **Yes** |
| **A bug in garbage collection** | **No** | | **Yes** | **Yes** | **Yes** |
| **A stolen admin password** | **No** | No, they can purge | Partly | Partly | **Yes** |

The top half is what people design for. **The bottom half is what happens.**

### And the number to have ready

The second callout asks for the overhead arithmetic, because it is the other thing you will be asked to defend:

```
1 exabyte of customer data

  3 copies                 3.00×     3.00 EB    150,000 drives
  12 + 4 erasure coding    1.33×     1.33 EB     66,500 drives
                                               ────────────────
  difference                         1.67 EB     83,500 drives

  at roughly ₹30,000 a drive                    ₹250 crore
```

That is why the complexity of steps 3 and 4 is worth carrying. **Say the multiplier, say the drives and say the money.**

### The whole answer, in one minute

> "I split names from bytes: a range-partitioned metadata store for trillions of small records with efficient prefix listing, and storage nodes holding large append-only extents. A PUT writes data to three racks first and commits metadata last, so a crash leaves only orphaned bytes. Sealed extents are erasure coded at about 1.33×, repaired in parallel in priority order and scrubbed for silent corruption. Small objects are packed into extents and compacted. And since the likeliest cause of loss is a valid delete, I'd add versioning, delayed garbage collection and rate limits on destructive operations."

### Reading the diagram

The complete system. Point to every box that would have helped on the Friday afternoon. **You should find that you cannot point to any**, which is why the four defences in this step are policies wrapped around the diagram and not boxes inside it.

### What an interviewer will push on

*"You have 11 nines of durability. How could you still lose a customer's data?"* A valid but wrong delete: a buggy job, a bad lifecycle rule or compromised credentials removes every fragment and replicates the deletion. Redundancy doesn't help. I'd add versioning, a delay before physical deletion, anomaly-based rate limits and locked copies for critical data.

> **New words**
> - **Versioning:** keeping previous versions of an object when it is overwritten or deleted.
> - **Delete marker:** a record that makes an object appear deleted while its earlier versions remain.
> - **Lifecycle rule:** a policy that moves or deletes objects automatically, usually by age.

### Check yourself

**1. A bucket is replicated to three regions and a script deletes all its objects. Do the replicas save it?**
No. The deletions are replicated too. Versioning or a delayed, separate copy is what would.

**2. Why keep unreferenced data for a week before reusing its space?**
It gives time to notice a mistaken delete or a garbage collection bug and recover, before the loss becomes permanent.

**3. Customer data is 100 PB. How much raw storage do 3 copies need, and how much does 12+4 erasure coding need?**
300 PB against about 133 PB.
