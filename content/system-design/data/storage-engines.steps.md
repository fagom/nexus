## 1
### A question underneath every database

When you run `INSERT`, at some point a program has to decide **where on the disk to put those bytes, so that they can be found again later.** The part of a database that makes that decision is its storage engine. There are two dominant answers, and once you understand both, a lot of otherwise arbitrary facts about databases ("Cassandra is good at writes") become obvious.

### Two ways to run a filing cabinet

You manage paper records for a hospital, filed by patient name.

**Clerk one keeps the cabinet perfect.** A new document for Fernandes arrives. They walk to the F drawer, find the Fernandes folder, and put it in. If the folder is full, they split it into two. Finding anything later is effortless. But **every single arrival costs a walk to a different drawer.**

**Clerk two never walks anywhere.** New documents go in a tray on the desk. When the tray is full, they sort the pile, put it in a box labelled "Tuesday morning", and place the box on the shelf. Accepting a document takes a second. But finding Fernandes later means **looking in the tray, then in Tuesday's box, then Monday's, then last week's.** So on quiet evenings they merge boxes together, to keep the number down.

Clerk one is a **B-tree**. Clerk two is an **LSM-tree**. That is genuinely most of the lesson. Everything else is detail about why.

### Why "walking to a drawer" is expensive

The analogy works because disks behave this way. There are two very different kinds of writing:

- **Sequential:** writing a long run of bytes one after another. Very fast.
- **Random:** writing small pieces in many scattered places. Much slower.

On a spinning disk the gap is enormous, because a physical arm has to move. On an SSD it is smaller and still very real, because an SSD reads and writes in blocks and has to do housekeeping when data is overwritten in place.

| | Sequential writes | Random small writes |
|---|---|---|
| Spinning disk | ~150 MB/s | ~1 MB/s |
| SSD | ~500 MB/s or far more | often several times slower |

So the central design question is: **do you do your writes in scattered places, so that reads are easy, or all in one place, so that writes are easy?**

### Who uses which

- **B-tree:** Postgres, MySQL (InnoDB), SQL Server, SQLite.
- **LSM-tree:** Cassandra, ScyllaDB, RocksDB and the many systems built on it, LevelDB, and Bigtable.

### What both have in common

Both keep keys **sorted**, so both can answer "get key 42" and "get keys 40 to 60". They differ in *when* the sorting work is done. A B-tree sorts at the moment of every write. An LSM-tree accepts writes unsorted on disk terms, and sorts in bulk, later.

Keep that sentence. **B-tree: organise now. LSM: organise later.**

### Reading the diagram

The two designs, side by side, with all the numbers at the top still blank. By the end we will have filled in three for each: writes per second, how many places a read has to look, and write amplification, which is how many bytes hit the disk for each byte you asked to store.

> **New words**
> - **Storage engine:** the component of a database that decides how data is laid out on disk and read back.
> - **B-tree:** a sorted tree of fixed-size pages, updated in place.
> - **LSM-tree:** log-structured merge tree. Writes are buffered, written out as sorted files, and merged in the background.
> - **Sequential / random I/O:** reading or writing data in one continuous run / in scattered locations.

### Check yourself

**1. Which clerk would you hire for an office that receives 10,000 documents a minute and is asked for one about once an hour?**
Clerk two. Accepting work must be cheap, and occasional slow lookups are fine. That is the LSM choice.

**2. What is the one-phrase difference between the two designs?**
A B-tree organises data as each write arrives. An LSM-tree organises it later, in bulk.

## 2
### Follow one write through Postgres

You run:

```sql
UPDATE users SET city = 'Pune' WHERE id = 42;
```

You are changing a few bytes. Here is what the B-tree engine does.

**Step 1. Write down the intention.** Before touching anything, it appends a line to a file called the write-ahead log, or WAL:

```
txn 9917: users id=42: city 'Mumbai' -> 'Pune'
```

It waits until that line is safely on disk. This is a sequential append, so it is fast.

**Step 2. Find the page.** The table and its index are divided into pages of 8 KB or so. It walks the B-tree from the root down to the page that holds user 42, usually three or four steps, most of them already in memory.

**Step 3. Change the page in memory.** `Mumbai` becomes `Pune`. The page is now "dirty": different in memory from on disk.

**Step 4. Tell the client it is done.** Notice that the page has *not* been written to disk yet. It does not need to be, because the log has the change.

**Step 5. Later, write the whole page back.** A background process writes dirty pages to their place on disk. **The unit is the page.** To persist a 4-byte change, it writes 8,192 bytes, to a random location.

### Why log first?

Ask what happens if the power fails.

- **Without a log:** the engine might have written half of the 8 KB page when the lights went out. The page is now garbage, neither old nor new, and user 42 is unreadable.
- **With a log:** on restart, the engine reads the log, sees `txn 9917`, and **redoes the change.** Nothing is lost.

That is the meaning of "write-ahead": the description of the change reaches disk *ahead* of the change. Nearly every serious database does this, including LSM ones.

### When a page fills up

Keys are kept sorted, so a new user with id 42.5, so to speak, belongs on a specific page. If that page is full, the engine **splits it in two**, moves half the entries to a new page, and adds a pointer in the parent. One insert has just become three page writes. Occasionally the parent is full too.

### Counting the cost

The ratio of bytes actually written to bytes you meant to write is called **write amplification**. For our update:

- You changed about 100 bytes of row
- A log record was written
- An 8 KB page was eventually written
- Each index containing a changed column needs its own page written

Several writes and thousands of bytes, for 100 bytes of intent. In practice the multiplier depends a great deal on how many changes hit the same page before it is flushed. **If 50 updates land on one hot page, one page write covers all 50.** If 50 updates hit 50 different pages, you pay 50 times. Hold on to that for the next step.

### What you get for it

Reading user 42 is beautifully simple: walk down the tree to **exactly one page**, and there it is, current and complete. There is one copy of the truth and it is in a known place. Range scans are easy too, because neighbouring keys are in neighbouring leaf pages.

### Reading the diagram

A `put` comes in on the left. Arrow 1 goes to the WAL, marked sequential. Arrow 2 goes to one 8 KB leaf page, marked rewrite. At the top: write amplification around 10, reads touch 1 place, and about 20,000 writes a second, an illustrative figure for one machine.

### What an interviewer will push on

*"If the change is in the log and the client has been told it succeeded, why write the page at all?"* Because the log would grow for ever and recovery would take hours. Periodically the engine performs a **checkpoint**: it flushes dirty pages, after which the older part of the log is no longer needed. Checkpoints are bursts of I/O, and a badly tuned one shows up as a latency spike every few minutes.

> **New words**
> - **Write-ahead log (WAL):** an append-only file recording changes before they are applied, used to recover after a crash.
> - **Dirty page:** a page that has been modified in memory and not yet written to disk.
> - **Page split:** dividing a full B-tree page into two to make room.
> - **Checkpoint:** flushing dirty pages to disk so the log before that point can be discarded.
> - **Write amplification:** bytes written to storage divided by bytes the application asked to write.

### Check yourself

**1. The database crashes one second after confirming your update, before the page was written. Is the update lost?**
No. The log record was on disk before the confirmation. On restart the engine replays it.

**2. Why is updating the same row 1,000 times much cheaper per update than updating 1,000 random rows?**
The same page absorbs all the changes in memory and is written once. Random rows dirty up to 1,000 different pages.

## 3
### The workload that breaks it

You are building the backend for a fleet-tracking company. There are 5 million sensors in trucks, and each reports its temperature every 10 seconds.

Do the division: **500,000 writes a second**, all day, every day. You point them at your B-tree database. Let us watch what happens.

### Minute one

Each reading has a key something like `(sensor_id, timestamp)`. Sensors report in no particular order, so consecutive writes belong to **completely different parts of the tree**:

```
write: sensor 4,881,202 → page 912,004
write: sensor        17 → page        3
write: sensor 2,330,981 → page 441,870
write: sensor 3,999,414 → page 790,115
...
```

Remember what made the B-tree affordable in the last step: many changes landing on the same page before it is written. **Here that never happens.** With millions of sensors, nearly every write dirties a different page. Each 50-byte reading eventually costs an 8 KB page write in a random location.

### Multiply it out

- 500,000 readings × 50 bytes = **25 MB a second** of actual data. That sounds easy.
- But if each one dirties its own 8 KB page: 500,000 × 8 KB = **4 GB a second** of page writes, scattered across the disk.

Batching in the engine softens this, and the shape of the problem survives: the disk is being asked to do **a hundred times more work than the data justifies**, in the access pattern it is worst at.

### Minute twenty

The symptoms arrive in a recognisable order:

1. **The cache stops helping.** The set of pages being touched is far larger than memory, so even *finding* the right page to modify needs a disk read first. Every write is now a read and a write.
2. **Dirty pages pile up** faster than the background writer can flush them.
3. **Checkpoints take for ever**, because there is so much to flush. Latency graphs develop large periodic spikes.
4. **Writes start queueing.** The sensors' requests time out and they retry, adding load.
5. **Reads die too.** The operations dashboard that queries this database times out, because the disk has nothing left to give.

### "Buy a faster disk?"

It moves the wall. A very fast NVMe drive might get you a few times further. But you are paying to do 100 units of work for every unit of data, and the fleet is growing. It is worth asking whether **the work itself can change shape.**

### Look at the workload again

It has some very particular properties:

- Writes are **enormous in volume**.
- Each write is **new data**. Nobody goes back and edits a temperature from last Tuesday.
- Reads are **comparatively rare**, and mostly for recent data.
- Losing a little read speed would be completely acceptable.

So here is the question that leads to the other design. **What if we refused to do any random writes at all?** What if every byte that hit the disk was written sequentially, and we were willing to make reads do some extra work to compensate?

That is clerk two, with the tray and the boxes, and it is the next step.

### A cheaper trick worth mentioning first

If the keys can be arranged so that new writes are *adjacent*, a B-tree copes far better. Keying by `(timestamp, sensor_id)` makes every new reading go to the right-hand edge of the tree, where the same few pages absorb thousands of writes. The cost is that "all readings for sensor 17" becomes a scattered query. It is a real option, and it shows that **the key design and the engine choice are the same conversation.**

### Reading the diagram

Agents on the left, firing 500,000 writes a second at a B-tree engine. Compare the top row with the previous step: the same engine, the same amplification of about 10, and 25 times the write rate it was comfortable with.

### What an interviewer will push on

*"Our Postgres ingest was fine for a year and fell off a cliff over one week, with no change in traffic."* A good hypothesis: an index grew past the size of memory. While it fit, finding the page for each insert was free. The week it stopped fitting, every insert began needing a random disk read. Capacity cliffs like this are characteristic of random-write workloads.

> **New words**
> - **Ingest:** taking in incoming data and storing it.
> - **Working set:** the pages a workload touches regularly. Performance changes sharply when it no longer fits in memory.
> - **NVMe:** a fast interface for SSDs.

### Check yourself

**1. The raw data is only 25 MB/s and the disk can write 500 MB/s sequentially. Why is the database struggling?**
Because it is not writing sequentially. Each small record dirties a different page, so it writes whole pages in random locations.

**2. Which key is friendlier to a B-tree under heavy inserts: a random UUID or an increasing timestamp?**
The increasing timestamp. New rows land on the same few pages at the end of the tree, while random UUIDs touch pages all over it.

## 4
### Clerk two, in detail

The LSM-tree has three moving parts. We will add them one at a time, following the same sensor readings.

### Part 1: the memtable

A write arrives. The engine does two things:

1. Appends it to a log on disk, so it survives a crash. **Sequential.**
2. Inserts it into a sorted structure **in memory**, called the memtable.

And it replies "done". That is the entire write path: one append and one memory operation. No searching for a page. No reading anything. No random I/O at all.

```
memtable (in RAM, kept sorted)
  sensor:17      19:04:10  → 4.1 °C
  sensor:2330981 19:04:10  → 3.8 °C
  sensor:4881202 19:04:09  → 5.0 °C
  ...
```

### Part 2: the SSTable

After a while the memtable reaches its size limit, say 64 MB, about a million readings. The engine starts a fresh memtable for new writes, and writes the full one to disk **in one go, from start to end**. Because it was already sorted in memory, the file on disk is sorted.

That file is an **SSTable**, a sorted string table. It has one very important property: **it is never modified again.** It is immutable.

This is where the trick pays off. A million scattered little writes have become **one large sequential write**, the thing disks are best at.

### "Then how do you update or delete anything?"

If files never change, this is the obvious question, and the answer is neat.

- **An update is just a newer write.** Sensor 17's label was "Truck A" in an old file and is "Truck B" in a new one. When reading, **the newest wins.**
- **A delete is also a write.** You write a special marker saying "key 17 is deleted". It is called a **tombstone**. Readers who find the tombstone first know to return nothing.

Which means the disk gradually fills with things that are no longer true: old versions, and data that has been deleted.

### Part 3: compaction

So a background process tidies up. It takes several SSTables and merges them into one. Because each is already sorted, this is the easy kind of merge, like combining two sorted stacks of cards, and it reads and writes sequentially.

```
SSTable A (older)       SSTable B (newer)
  k1 → "Truck A"          k1 → "Truck B"
  k5 → "Van"              k5 → (tombstone)
  k9 → "Bike"             k7 → "Lorry"

            merged result
              k1 → "Truck B"     newer value kept
              k7 → "Lorry"
              k9 → "Bike"        k5 is gone entirely
```

Files are organised into **levels**. Fresh flushes land in level 0. They are merged into level 1, which is merged into a much larger level 2, and so on. New data is in small recent files, old data in large settled ones.

### The score

| | B-tree | LSM-tree |
|---|---|---|
| On the write path | Find a page, log, modify | Log, insert into memory |
| Pattern on disk | Random page writes | Large sequential writes |
| 500,000 small writes/s | Struggles badly | Comfortable on suitable hardware |
| Where a current value lives | One known page | **Memory, or one of several files** |

The last row is the bill, and the next step is about paying it.

### A side benefit: compression

A large sorted file of similar readings compresses extremely well, and since it is never edited, compressing it costs nothing later. LSM stores often hold the same data in much less disk space than a B-tree would.

### Reading the diagram

Writes enter the memtable on the left, marked as sorted and in RAM. It flushes into level 0 SSTables. An arrow labelled compact merges two of those into a larger level 1 file. At the top, writes per second is 500,000 and it is coping. Write amplification is 20, which might surprise you: compaction rewrites data more than once. It is still far cheaper, because **those rewrites are sequential.** And reads now touch about 3 places.

### What an interviewer will push on

*"An LSM store has higher write amplification than the B-tree. How can it be better for writes?"* Because the number of bytes is not the only cost. The LSM's extra bytes are written in large sequential runs, in the background. The B-tree's are written in small random pages. Moving 20 units sequentially can easily beat moving 10 units randomly.

> **New words**
> - **Memtable:** the sorted, in-memory buffer that receives new writes in an LSM-tree.
> - **SSTable:** an immutable, sorted file of key-value pairs on disk.
> - **Immutable:** never changed after it is created.
> - **Tombstone:** a marker recording that a key has been deleted.
> - **Compaction:** merging SSTables in the background, keeping the newest value for each key and dropping deleted ones.

### Check yourself

**1. You delete a billion rows from an LSM database to free disk space, and disk usage goes up. Why?**
Each delete is a new write, a tombstone. The space is reclaimed only when compaction later merges the tombstones with the old data.

**2. Key `k` has value 1 in an old SSTable and value 2 in the memtable. What does a read return?**
2. The newest version wins, and the memtable is newest.

## 5
### Now find something

Writes are solved. Ask the LSM-tree a question: **what is the current label of sensor 17?**

In a B-tree you would walk to one page. Here, the value could be in:

1. the memtable
2. the newest level 0 file
3. the next level 0 file
4. ...
5. a level 1 file
6. a level 2 file
7. or **nowhere at all**, if sensor 17 does not exist

So you search newest to oldest and stop at the first place that has the key. In the worst case, **including the very common case of a key that does not exist**, you check every file. With 10 files, that could be 10 disk reads for one lookup.

This is **read amplification**, and left alone it would make the design unusable.

### The trick that saves it: a Bloom filter

What we want is a way to ask a file "do you contain sensor 17?" **without opening it.** That is what a Bloom filter does. It is a small bit array kept in memory, one per file, and it is worth seeing how it works because it is so simple.

Start with a row of bits, all zero:

```
[0 0 0 0 0 0 0 0 0 0]
```

To add a key, hash it to a few positions and set those bits. Suppose `sensor:9` hashes to 2 and 7, and `sensor:40` hashes to 4 and 7:

```
[0 0 1 0 1 0 0 1 0 0]
     ^   ^     ^
```

Now ask questions:

- **Is `sensor:17` here?** It hashes to 1 and 4. Bit 1 is **0**. If the key had been added, that bit would be 1. So the answer is **definitely not.** Skip the file.
- **Is `sensor:9` here?** Bits 2 and 7 are both set. Answer: **probably.** Go and look.
- **Is `sensor:88` here?** It hashes to 2 and 4, which happen to have been set by *other* keys. Answer: probably. We look, and it is not there. A **false positive**, costing one wasted read.

So a Bloom filter gives exactly two answers: **"definitely not"** and **"probably"**. It never wrongly says no. With about 10 bits per key, it wrongly says probably only about 1% of the time.

### Replay the read

`get(sensor:17)`, with Bloom filters:

1. Memtable: not here.
2. File 1: filter says definitely not. **Skipped, no disk access.**
3. File 2: filter says definitely not. **Skipped.**
4. File 3: filter says probably. Read it. Found.

**One disk read.** At the top of this step, average places a read touches has dropped from 3 to about 1.2.

### Where it does not help

A Bloom filter answers questions about **one exact key.** It cannot answer "is there anything between sensor 10 and sensor 20?" So **range scans still have to consult several files and merge the results.** If your workload is mostly range scans over data that is constantly rewritten, this counts against an LSM.

### The other bill: compaction itself

Compaction is not free, and most of the operational pain of these databases lives here.

- **It rewrites the same data several times** as it moves down the levels.
- **It competes with your traffic** for disk and CPU. A large compaction at peak time shows up as a latency spike.
- **It can fall behind.** If writes arrive faster than compaction can merge, files accumulate, reads touch more and more of them, and eventually the database deliberately slows or stalls writes to catch up.

There are two main strategies, and knowing that there is a choice is enough for most interviews:

| | Leveled | Size-tiered |
|---|---|---|
| Idea | Keep few, non-overlapping files per level | Wait until several similar-sized files exist, then merge |
| Reads | Better | Worse, more files to check |
| Writes | More rewriting | Less rewriting |
| Disk space | Efficient | Needs a lot of spare room |

### Three amplifications

You now have the vocabulary for the general trade-off:

- **Write amplification:** bytes written per byte stored.
- **Read amplification:** places checked per read.
- **Space amplification:** disk used per byte of live data.

Every storage design improves some of these **by making another worse.** There is no setting that wins all three.

### Reading the diagram

A `get` for key 42 comes in. The memtable misses. Two SSTables have Bloom filters that say no and are never read. The third says maybe, and is the only one touched.

### What an interviewer will push on

*"p99 read latency on our Cassandra cluster doubles every afternoon and recovers at night."* Think compaction: daytime writes outpace it, the number of files per read climbs, and it catches up overnight. You would confirm with the count of pending compactions and SSTables per read, then consider more compaction throughput, more nodes, or a different strategy.

> **New words**
> - **Bloom filter:** a compact probabilistic structure that answers "definitely not present" or "probably present".
> - **False positive:** an answer of "probably present" for a key that is not there.
> - **Read amplification:** the number of places that must be checked to serve one read.
> - **Space amplification:** disk space used divided by the size of the live data.

### Check yourself

**1. Can a Bloom filter cause a database to report that an existing row is missing?**
No. It has no false negatives. It can only cause an unnecessary read.

**2. Writes to an LSM database suddenly stall for several seconds while the disk is busy. What is a likely cause?**
Compaction has fallen behind, and the engine is throttling writes until it catches up.

## 6
### Choosing, without memorising a list

You do not need to remember which engine is "better". You need to ask four questions about the workload, and the answer falls out of everything above.

**1. Are writes mostly new data or changes to existing data, and how many per second?**
A very high rate of new data points to LSM. A moderate rate of updates to existing rows is comfortable in a B-tree.

**2. How are reads shaped?**
Lots of range scans, many secondary indexes and a need for steady latency point to a B-tree. Lookups by key, mostly of recent data, suit an LSM.

**3. How much do you care about predictable latency?**
An LSM has background work that occasionally shows up in the tail. A well-run B-tree tends to be steadier.

**4. How big is the data, and does storage cost matter?**
Very large datasets favour an LSM, which compresses well.

### Try it on four systems

| System | Choice | Because |
|---|---|---|
| Orders for an online shop | **B-tree** | Moderate writes, updates in place, transactions, many different queries |
| 500k sensor readings a second | **LSM** | Huge volume of new data, rarely read back |
| Messages in a chat app | **LSM** | Append-mostly, enormous, read as "recent messages in this conversation" |
| User accounts and settings | **B-tree** | Small, read far more than written, looked up in several ways |

Notice that the chat app and the accounts for that same chat app get different answers. That is normal.

### The default

If nothing about the workload is unusual, **use a B-tree database**, which in practice means Postgres or MySQL. It handles mixed work well and its behaviour is easy to reason about. Move to an LSM store when you have a specific dataset whose write volume or size demands it, and move only that dataset.

### The comparison on one page

| | B-tree | LSM-tree |
|---|---|---|
| Writes | Random page updates | Sequential, very high throughput |
| Point reads | One place, predictable | Usually one, thanks to Bloom filters |
| Range scans | Excellent | Good, but merges several files |
| Deletes | Space reusable fairly soon | Space returns only after compaction |
| Background work | Checkpoints, vacuuming | Compaction, often significant |
| Disk space | More | Often much less |
| Typical home | OLTP, business data | Events, metrics, messages, time series |

### How to say it in an interview

The weak version is *"I'd use Cassandra because it's good for writes."* It states a conclusion with no mechanism.

The strong version is about thirty seconds:

> "This is 500k small writes a second and almost all of it is new data. On a B-tree each one would dirty a random page, so we'd be bound by random I/O. An LSM turns that into sequential flushes. The price is read amplification, which Bloom filters mostly fix for point lookups, and compaction, which I'd need to monitor. Since we mostly read the last hour for one device, that trade suits us."

That answer names the workload, gives the mechanism, states the cost, and checks the cost against the requirements. You can reuse its structure for almost any technology choice.

### Things people get wrong

- **"LSM is faster."** It is faster at a particular thing and pays elsewhere.
- **"SSDs make this irrelevant."** SSDs shrink the random-write penalty. They do not remove it, and write amplification also wears them out.
- **"NoSQL means LSM."** These are different axes. The data model is what the database looks like to you. The storage engine is how it uses the disk. There are SQL databases built on LSM storage.

### Reading the diagram

Two boxes: when to choose each. Before reading them, try to produce both lists from memory, starting only from "organise now" and "organise later". If you can derive them, you will still be able to in six months.

### What an interviewer will push on

*"You chose an LSM store for messages. Product now wants users to be able to delete their account and have all messages erased within 24 hours, for legal reasons."* This is a good test. A delete in an LSM is a tombstone, and the old bytes stay on disk until compaction reaches them. You would need to guarantee compaction of affected data within the window, or encrypt each user's messages with their own key and destroy the key, which is called crypto-shredding.

> **New words**
> - **OLTP:** online transaction processing. The ordinary workload of many small reads and writes behind an application.
> - **Time series:** data points recorded over time, such as metrics or sensor readings.
> - **Vacuuming:** Postgres's background process for reclaiming space left by updated and deleted rows.
> - **Crypto-shredding:** making data unreadable by destroying the key it was encrypted with.

### Check yourself

**1. A bank ledger does 800 writes a second, needs transactions and is queried in many different ways. Which engine family?**
B-tree. The write rate is modest and the query needs are rich.

**2. State the main price of an LSM-tree in one sentence.**
Reads may have to check several files, and background compaction uses disk and CPU and must keep up with writes.

**3. Why is "it's NoSQL, so it uses an LSM-tree" a faulty inference?**
The data model and the storage engine are independent choices. A document database can use a B-tree, and a SQL database can use an LSM.
