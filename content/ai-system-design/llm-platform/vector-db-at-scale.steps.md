## 1
### A billion photographs

A company in Bengaluru hosts product photos for online sellers across India: sarees, phone covers, pressure cookers, a billion images. They want one feature. **A shopper uploads a picture of a chair they saw at a friend's house, and within a tenth of a second sees the fifty most similar chairs on the platform.**

This lesson designs the system underneath. It begins with a calculation that rules out the obvious approach, and it helps to do that calculation slowly.

### Similar, as arithmetic

First, the idea everything rests on. **A model can turn an image into a list of numbers, called an embedding or a vector**, in such a way that images which look alike get lists which are close together.

Imagine it with only two numbers, so we can draw it:

```
        wooden
           ▲
           │   • teak chair
           │     • rosewood chair
           │  • cane chair
           │
           │                    • steel stool
           │                       • plastic chair
           │
           └──────────────────────────────▶  modern
```

The two wooden chairs are neighbours. The plastic one is far away. **"Find similar chairs" has become "find the nearest points".** A real model uses hundreds or thousands of numbers instead of two, so it can capture shape, colour, material and much else, and the idea is unchanged.

So the problem is:

> **Given a query vector, find the k stored vectors closest to it.** It is called nearest neighbour search.

### The obvious solution

Compare the query with every stored vector and keep the best fifty:

```python
import numpy as np

def search(query: np.ndarray, vectors: np.ndarray, k=50):
    scores = vectors @ query                  # similarity to every one
    top = np.argpartition(-scores, k)[:k]
    return top[np.argsort(-scores[top])]
```

Five lines, and **perfectly accurate.** For 100,000 vectors it takes a few milliseconds and you should use it and go home. Now put our numbers in.

### How big is a vector?

Our image model outputs 1,024 numbers, each a 32-bit float:

```
one vector     1,024 numbers × 4 bytes   =  4 KB

a thousand                                  4 MB
a million                                   4 GB
a billion                                   4 TB   ◀── us
```

**Four terabytes of raw vectors**, before any index, any ids or any copies for reliability.

### What the brute force costs

Every query has to read all of it:

```
read 4 TB from memory at ~200 GB/s     =  20 seconds per query
our target                             =  0.1 seconds
                                          200× too slow

and at 2,000 queries a second, each reading 4 TB ...
```

So spread it over more machines? **It can be done, and look at the bill.** To hold 4 TB in RAM, with three copies for reliability and traffic:

```
12 TB of RAM  ÷  512 GB per machine   ≈  24 large-memory machines
at ~₹2.5 lakh a month each            ≈  ₹60 lakh a month

before we have made a single query fast
```

That is the summary of this step: **a billion embeddings do not fit cheaply in memory.**

### So there are two problems

It is useful to separate them, because they have different solutions and the lesson takes them one at a time:

1. **It is too big.** 4 TB won't fit in affordable RAM. → *Compress the vectors.* Step 2
2. **It is too slow.** Even if it fit, comparing against a billion is too much work. → *Don't compare against all of them.* Step 3

Then three problems that only appear once those are solved and the thing is in production:

3. Sellers add 2 million photos a day. → step 4
4. Shoppers want *similar chairs, under ₹5,000, that deliver to Mysuru.* → step 5
5. Next year there will be a better image model. → step 6

### The bargain

Before designing anything, there is one concession to state explicitly, because the whole field is built on it. **We will accept answers that are slightly wrong.**

The exact fifty nearest chairs, and a list containing 48 of them plus two that are very nearly as close, are indistinguishable to a shopper. **Giving up that last few per cent makes the search thousands of times cheaper.** This is *approximate* nearest neighbour search, ANN, and its quality measure is **recall:**

```python
def recall_at_k(approx: list[int], exact: list[int]) -> float:
    return len(set(approx) & set(exact)) / len(exact)

# found 48 of the true top 50
recall_at_k(approx, exact)   # 0.96
```

*Recall@50 of 0.96* means: on average, 48 of the true fifty nearest are in our answer.

### Clarify

Now the requirements have a vocabulary:

```
"How many vectors?"        1 billion, +2M a day
"Dimensions?"              1,024
"Queries?"                 2,000 a second at peak
"Latency?"                 p99 under 100 ms
"Recall?"                  0.95 at k=50 is fine
"How fresh?"               a new listing searchable
                           within a minute
"Filters?"                 price, category, pincode
"Deletes?"                 yes. sold-out and removed items
```

### The shape

The diagram starts with three boxes. **A query arrives at a router, which sends it to shards**, each responsible for a slice of the billion:

```
              query: [0.12, -0.83, ...]
                         │
                    ┌────▼────┐
                    │ router  │
                    └────┬────┘
              ┌──────────┼──────────┐
              ▼          ▼          ▼
          shard 1     shard 2    shard 3   ...
          125M        125M       125M
          best 50     best 50    best 50
              └──────────┼──────────┘
                         ▼
                 merge → best 50 overall
```

Every shard searches its own vectors in parallel and returns its best fifty. The router merges them. **This is scatter-gather**, and merging is a few lines:

```python
import heapq

def merge(shard_results, k=50):
    return heapq.nlargest(k, (hit for res in shard_results for hit in res),
                          key=lambda h: h.score)
```

One consequence worth noticing now: **a query is as slow as its slowest shard**, so tail latency on any one shard matters.

### Reading the diagram

Three boxes: a **query**, a **router, planner**, and **shard 1, codes in RAM.** That label contains a clue to the next step: what the shard holds in memory is described as *codes*, and not as vectors. **Before reading on, write down how many bytes per vector you could afford if a billion of them had to fit in 128 GB of RAM.** Then compare it with 4,096.

### What an interviewer will push on

*"Design similarity search over a billion embeddings."* Start with the arithmetic: a billion 1,024-dimensional float vectors is 4 TB, so brute force is too slow and RAM too expensive. I'd use approximate search: compressed codes in memory with a proximity index and exact rescoring from SSD, sharded with scatter-gather. Then handle fresh writes separately, filters with a query planner and re-embedding with a parallel index, and monitor recall continuously.

> **New words**
> - **Embedding (vector):** a list of numbers representing an item, such that similar items have nearby lists.
> - **Approximate nearest neighbour (ANN) search:** finding most of the closest vectors without comparing against all of them.
> - **Recall@k:** the fraction of the true k nearest items that appear in the returned k.

### Check yourself

**1. How much memory do 200 million 768-dimensional float32 vectors need?**
768 × 4 bytes is about 3 KB each, so about 600 GB.

**2. A search returns 45 of the true 50 nearest neighbours. What is its recall@50?**
0.9.

## 2
### A passport photo

At an airport, an officer has to find one person in a crowd of five thousand. **They don't interview five thousand people. They walk through with a description**: tall, red bag, glasses. That gets them to eight candidates, and then they look at those eight properly, face against passport.

A coarse, cheap description to narrow things down, and an exact, expensive check on the few that remain. **That is the whole design of this step**, and it is what makes a billion vectors affordable.

### Make the vectors smaller

The problem was 4,096 bytes per vector. **Can we describe a vector in far fewer bytes, roughly?** Yes, and the techniques are called *quantisation.* Three of them, from simplest to cleverest.

**Scalar quantisation.** Each of the 1,024 numbers is stored as a 32-bit float, with seven significant digits. For comparing chairs, we don't need seven digits. **Store each as one byte, 256 levels:**

```python
def to_int8(v: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return np.round((v - lo) / (hi - lo) * 255).astype(np.uint8)

# 0.4172839  →  181
```

4 KB becomes 1 KB. **Four times smaller, with very little loss.**

**Binary quantisation.** Go all the way: keep only the **sign** of each number. Positive is 1, negative is 0.

```python
def to_bits(v: np.ndarray) -> np.ndarray:
    return np.packbits(v > 0)

# [ 0.41, -0.83,  0.12, -0.05, ...]  →  1 0 1 0 ...
```

1,024 bits is **128 bytes. 32 times smaller**, and comparing two of them is an XOR and a bit count, which CPUs do absurdly fast. It is crude, and works surprisingly well with embedding models that have many dimensions.

**Product quantisation**, PQ, which is the clever one. Cut the vector into 64 pieces of 16 numbers each. For each piece, learn 256 typical patterns from the data. **Then describe each piece by the number of the pattern it most resembles:**

```
vector     [ 16 numbers ][ 16 numbers ][ 16 numbers ] ... 64 pieces
                 │             │             │
nearest          ▼             ▼             ▼
pattern        no. 17        no. 203       no. 88
                 │             │             │
code           [ 17 ]        [ 203 ]       [ 88 ]   ...   64 bytes
```

It is like describing a face with a police identikit: *nose number 17, eyes number 203, chin number 88.* **4,096 bytes become 64.** It is the standard choice at this scale.

### What that does to the bill

| Stored as | Bytes per vector | A billion | Fits in |
|---|---:|---:|---|
| float32 | 4,096 | 4 TB | 8+ large machines |
| int8 | 1,024 | 1 TB | 2 large machines |
| binary | 128 | 128 GB | One machine |
| **PQ, 64 bytes** | **64** | **64 GB** | **One ordinary server** |

**From a room full of memory to one server.**

### But the answers got worse

Of course they did. We threw away 98% of the information. **Search using only the 64-byte codes and recall might be 0.70**: 15 of the true fifty chairs are missing, pushed down the list by rounding errors.

This is where the airport officer comes in. **The codes are good at getting the right answers into the top 500. They are bad at ordering them.** So use them for the first job only:

```
1. SEARCH     compare the query with the CODES, in RAM
              take the best 500                         ~15 ms
                          │
2. FETCH      read the full 4 KB vectors for those 500
              from SSD                                  ~10 ms
                          │
3. RESCORE    compute the exact similarity for the 500
              return the best 50                         ~2 ms
```

```python
def search(query, codes, store, k=50, shortlist=500):
    ids = approx_top(query, codes, shortlist)      # in memory, rough
    full = store.read_many(ids)                    # from SSD, exact
    scores = full @ query
    order = np.argsort(-scores)[:k]
    return ids[order], scores[order]
```

### Why the second stage is cheap

Because it touches so little:

```
500 vectors × 4 KB  =  2 MB read from SSD per query

against 4 TB for brute force: two million times less
```

An NVMe drive does hundreds of thousands of random reads a second, **and SSD costs roughly a twentieth of what RAM costs per gigabyte.** So the full-precision truth lives there, and only the codes need to be in memory. That is the summary of the step: **small codes in RAM, truth on disk.**

### And the recall comes back

Measure it, on real queries:

```
                              recall@50   p99 latency
codes only (PQ-64)              0.71         21 ms
codes + rescore top 100         0.89         26 ms
codes + rescore top 500         0.962        34 ms   ◀── chosen
codes + rescore top 2,000       0.991        71 ms
```

The figures are illustrative and the shape is reliable. **`shortlist` is a dial: more candidates to rescore means better recall and more time.** Note that you can change it at query time, per request, with no rebuilding.

### What lives where

Putting the storage picture together, for one shard of 125 million vectors:

```
RAM     codes              125M × 64 B       8 GB
        ids                125M ×  8 B       1 GB
        index structure    step 3          ~ 30 GB
                                           ──────
                                           ~ 40 GB

SSD     full vectors       125M × 4 KB     512 GB
        ────────────────────────────────────────
× 8 shards, × 3 replicas:  ~1 TB RAM and ~12 TB SSD
```

Against 12 TB of RAM for the naive version. **Roughly a fifth of the cost.**

### Sharding, briefly

How are vectors assigned to shards? **The simple answer is by hash of the id, so every shard gets a random eighth and every query goes to all eight.** It is even and easy.

The alternative, grouping similar vectors into the same shard so a query can visit only two or three, saves work and creates hot shards: during Diwali, everyone searches for diyas. **Start with random.** Step 5 adds one more important dimension to this choice, partitioning by tenant.

### Reading the diagram

The change line reads **quantised index with disk rescoring.** There are now two shards and a box for **full vectors · SSD**, with an arrow labelled **rescore.** **Follow the chair photo: what is compared inside a shard box, how many things travel along the rescore arrow and what is computed at the end of it.** Then say what would happen to latency if that arrow carried all 125 million.

### What an interviewer will push on

*"A billion vectors won't fit in memory affordably. What do you do?"* Two-stage search. Keep compressed codes in RAM, for example product quantisation at 64 bytes per vector, use them to retrieve a few hundred candidates and then fetch those candidates' full-precision vectors from SSD and rescore exactly. That cuts RAM by around 60 times and recovers most of the recall, with the shortlist size as a tunable recall-latency dial.

> **New words**
> - **Quantisation:** representing vectors in fewer bits, with some loss of precision.
> - **Product quantisation (PQ):** compressing a vector by splitting it into pieces and replacing each piece with the id of its nearest learned pattern.
> - **Rescoring:** recomputing exact similarity for a shortlist of candidates found approximately.

### Check yourself

**1. How much RAM do 500 million 32-byte codes need, and how does that compare with the same vectors at 768 float32 dimensions?**
16 GB, against about 1.5 TB. Roughly a hundred times less.

**2. Recall with codes alone is 0.72. You add rescoring of the top 500 and it becomes 0.96. Why does this help so much?**
The codes usually place the true neighbours somewhere in the top few hundred but misorder them. Exact rescoring of that shortlist fixes the ordering.

## 3
### How do you find someone in a city?

You arrive in Chennai with a letter for a person called Lakshmi who makes brass lamps. You have no address. **There are eight million people in the city, and you won't knock on eight million doors.**

You ask at the railway station: *who knows about brasswork?* They send you to Mylapore. In Mylapore you ask a temple shopkeeper, who sends you to a street. On the street, a neighbour points at a door. **Four conversations.** Each person you asked knew someone closer to the answer than they were.

That is how the second problem gets solved: we compressed the vectors, and **we still can't compare a query with a billion codes.** We need to look at very few of them.

### A graph of neighbours

Build the city. **Connect each vector to a few dozen others that are close to it.** That gives a graph, and searching it is the walk you just took:

```
                 start
                   ●
                  ╱ ╲
                 ●   ●─────●
                     │      ╲
                     ●       ●────●
                    ╱             │╲
                   ●              ● ●
                                  │
                                  ★  nearest to the query

from wherever you are: look at your neighbours,
move to whichever is closest to the query, repeat
```

In code, the heart of it is short:

```python
import heapq

def graph_search(query, entry, neighbours, dist, k=50, ef=200):
    seen = {entry}
    d = dist(query, entry)
    frontier = [(d, entry)]              # closest unexplored first
    best = [(-d, entry)]                 # worst of the best on top

    while frontier:
        d, node = heapq.heappop(frontier)
        if len(best) >= ef and d > -best[0][0]:
            break                        # nothing closer is left
        for n in neighbours[node]:
            if n in seen:
                continue
            seen.add(n)
            dn = dist(query, n)
            if len(best) < ef or dn < -best[0][0]:
                heapq.heappush(frontier, (dn, n))
                heapq.heappush(best, (-dn, n))
                if len(best) > ef:
                    heapq.heappop(best)

    return sorted((-d, n) for d, n in best)[:k]
```

`ef` is how many promising candidates to keep in mind while walking. **A larger `ef` explores more, finds more of the true neighbours and takes longer.** Out of 125 million vectors in a shard, a search typically touches a few thousand.

### Adding motorways

One problem with the graph as drawn: **if every link is short, crossing the city takes a very long time.** Starting on the wrong side means thousands of small hops.

The fix is what roads do. **Add layers with longer links**: a sparse top layer with a few vectors far apart, a denser one below and all the vectors at the bottom.

```
layer 2    ●─────────────────────────●              motorways
                                     │
layer 1    ●────────●───────●────────●──────●       main roads
                                     │
layer 0    ●──●──●──●──●──●──●──●──●──●──★──●──●    every street

search: cross the city on top, drop down,
        cross the neighbourhood, drop down, find the door
```

This is **HNSW**, hierarchical navigable small world, and it is the index behind most vector databases you have heard of. It is excellent: **very high recall at a millisecond or two, in memory.** Its weakness is the last two words. The graph itself takes memory, often a few hundred bytes per vector, on top of the vectors or codes.

### The other two designs

At a billion scale, an interviewer will expect you to know the alternatives, and each has a one-sentence idea.

**IVF**, inverted file. **Cluster the vectors into, say, 100,000 neighbourhoods in advance. At query time, find the 50 nearest neighbourhood centres and search only inside those.** It is a library: walk to the right shelves and read those shelves. Combined with PQ codes it is called **IVF-PQ**, and it is very compact.

```
query ──▶ nearest 50 of 100,000 centres ──▶ scan only their members
                                            ~0.05% of the data
```

**DiskANN.** A proximity graph designed to **live on SSD**, from Microsoft Research. It is laid out so that a search needs only a few dozen disk reads, with PQ codes in RAM to decide which way to walk. A billion vectors on a single machine with 64 GB of memory.

### Choosing

| | **HNSW** | **IVF-PQ** | **DiskANN** |
|---|---|---|---|
| Idea | Layered graph | Clusters + codes | Graph on SSD |
| Memory, 1B vectors | **Very high** | Low | Low |
| Query latency | **~2 ms** | ~10–30 ms | ~5–15 ms |
| Recall | Excellent | Good, with rescoring | Very good |
| Building it | Slow | **Fast** | Slow |
| Good fit | Up to ~100M, latency-critical | Huge, cost-sensitive | **Huge, on a budget** |

For our chairs, a billion vectors and a 100 ms budget, **either IVF-PQ with rescoring or DiskANN is a defensible answer.** Pure in-memory HNSW is not, on cost. Saying which and why is the point.

### The dials

Now the callout on this step: **name the dials: recall, latency, memory, cost.** Every knob in every one of these indexes trades between those four, and being able to say *which way each moves* is most of what makes an answer sound experienced:

```
turn this up                recall   latency   memory   build time
──────────────────────────  ──────   ───────   ──────   ──────────
HNSW: links per node (M)      ↑        ↑         ↑↑         ↑
HNSW: ef at query time        ↑        ↑         —          —
IVF:  clusters probed         ↑        ↑         —          —
PQ:   bytes per code          ↑        ↑         ↑          —
rescoring shortlist           ↑        ↑         —          —
```

Notice that some can be changed per query and some need a rebuild. **That distinction matters operationally**: `ef` can be lowered at 9 pm when traffic spikes, and `M` cannot.

### Tune by measurement

Which values? **Not from a blog post.** Take a few thousand real queries, compute their exact answers once by brute force and sweep:

```python
def sweep(index, queries, truth, settings):
    for s in settings:
        t0 = time.perf_counter()
        got = [index.search(q, k=50, **s) for q in queries]
        ms = (time.perf_counter() - t0) / len(queries) * 1000
        rec = np.mean([recall_at_k(g, t) for g, t in zip(got, truth)])
        print(s, f"recall={rec:.3f}  {ms:5.1f} ms")
```

```
{'nprobe': 16}   recall=0.874   7.9 ms
{'nprobe': 32}   recall=0.931  12.4 ms
{'nprobe': 64}   recall=0.964  21.0 ms   ◀── meets 0.95
{'nprobe': 128}  recall=0.983  38.6 ms
```

Pick the cheapest row that meets the requirement, and keep the script, because step 7 runs it forever.

### Don't write one

A last practical note. **These are implemented well in FAISS, hnswlib, Milvus, Qdrant and others.** In a real project you choose and configure. In the interview, the value is in explaining why the walk works and what the dials do.

### Reading the diagram

The boxes haven't changed, and you now know what is inside a shard. **Draw it: inside "shard 1", sketch either a layered graph or a set of clusters, and show the path the chair query takes.** Then write the four words from the callout beside the diagram and, for one dial of your choosing, draw an arrow up or down next to each.

### What an interviewer will push on

*"Explain how HNSW works and when you wouldn't use it."* It builds a graph connecting each vector to near neighbours, in layers: sparse upper layers with long links to cross the space quickly and a dense bottom layer to refine. Search greedily walks towards the query, dropping down layers. I wouldn't keep it fully in memory at a billion vectors because of RAM cost. There I'd use IVF-PQ with rescoring or a disk-resident graph like DiskANN.

> **New words**
> - **HNSW:** an in-memory ANN index made of a hierarchy of proximity graphs.
> - **IVF:** an ANN index that clusters vectors and searches only the clusters nearest the query.
> - **DiskANN:** a proximity-graph ANN index designed to serve from SSD with compressed vectors in RAM.

### Check yourself

**1. You double the number of IVF clusters probed per query. Which way do recall and latency move?**
Both go up: more of the true neighbours are found, and more vectors are scanned.

**2. A team needs 2 ms search over 5 million vectors and has plenty of RAM. Which index would you suggest?**
HNSW. At that size it fits in memory comfortably and gives high recall at very low latency.

## 4
### The seller is refreshing the page

Fathima makes cane furniture in Thrissur. They photograph a new chair, upload it at 11:02 and, naturally, **search for it at 11:03 to see how it looks next to the competition.** It isn't there. They upload it again. Still not there. They write to support.

The index from the last two steps was built from a snapshot of a billion vectors, **in a job that took nine hours.** Fathima's chair will be in the next one. This step is about the minute between.

### Why not just insert it?

The obvious question. The answer depends on the index, and it is mostly uncomfortable:

- **IVF-PQ** can append to a cluster, but the clusters were learned from old data and drift as new kinds of product arrive
- **DiskANN** is laid out on disk in large optimised blocks. Inserting one node means rewriting pages scattered across the file
- **HNSW** does support inserts, at a cost of milliseconds each, with concurrent readers walking the same graph
- **All of them hate deletes.** Removing a node from a graph can disconnect the paths that went through it

These structures are fast to search **because** they are carefully arranged, and careful arrangements are expensive to modify. The tension is familiar. **It is the same one databases solved with LSM trees.**

### Two indexes

The solution: **don't modify the big index at all. Keep a second, small one for new things, and search both.**

Think of a library. New books don't get shelved into the stacks the hour they arrive. **They go on a "new arrivals" table by the door**, which is small enough to look through. Once a week, they are shelved properly.

```
                    query
                      │
              ┌───────┴────────┐
              ▼                ▼
     ┌────────────────┐  ┌────────────┐
     │   BIG INDEX    │  │   FRESH    │
     │  1 billion     │  │   INDEX    │
     │  built, frozen │  │ 2 million  │
     │  on SSD        │  │ in memory  │
     └───────┬────────┘  └─────┬──────┘
             │ top 50          │ top 50
             └───────┬─────────┘
                     ▼
               merge → top 50
```

Two million vectors, a day's worth, is small enough for an in-memory HNSW, or even brute force. **Fathima's chair is searchable seconds after they upload it.**

### The write path

Follow 11:02 through the diagram:

```
11:02:00  upload
11:02:01  embedding model produces the vector
11:02:01  ① append to the LOG (Kafka)               durable
11:02:02  ② fresh index consumes it and inserts it   searchable  ✓
          ...
02:00     ③ segment builder takes yesterday's vectors
04:40     ④ builds an optimised segment, writes it to SSD
04:41     ⑤ query nodes load the segment; the fresh index
            drops those vectors
```

The **log comes first.** The fresh index is in memory, and memory is lost when a process restarts. **Because every write is in the log, a restarted node rebuilds its fresh index by replaying it.** The log is the truth and every index is a derived view of it.

### Segments

Point ④ deserves a moment. **The big index isn't really one index. It is a collection of immutable segments**, each a self-contained index over some of the vectors:

```
shard 1
├── segment 0001   60M vectors   built in November
├── segment 0002   45M vectors   built in November
├── segment 0003   18M vectors   merged last week
├── segment 0004    2M vectors   built last night
└── fresh          0.4M vectors  in memory, today so far
```

A search asks each and merges the results. Once a segment is written, **it never changes**, which makes it easy to cache, copy to a replica and reason about. Periodically, small segments are merged into bigger ones, so their number stays manageable. If you know how Lucene or an LSM tree works, you know this already.

### Deletes

A chair sells out and the listing is removed. It is inside segment 0002, which is immutable. **So we don't remove it. We record that it is gone.** A *tombstone*: a set of deleted ids, checked against every result.

```python
class Shard:
    def search(self, query, k=50):
        hits = []
        for seg in [*self.segments, self.fresh]:
            hits += seg.search(query, k=k + self.overfetch)
        alive = [h for h in hits
                 if h.id not in self.deleted
                 and h.version == self.latest_version[h.id]]
        return heapq.nlargest(k, alive, key=lambda h: h.score)
```

Two details in there. **`overfetch`**: if we ask each segment for exactly 50 and then remove 6 deleted ones, we return 44, so ask for a few extra. And **`version`**: when Fathima replaces the photo, the old vector still exists in a segment and the new one is in the fresh index. **The version check ensures that only the newest vector for an id can appear.**

Tombstoned vectors are physically dropped later, when their segment is merged. **If a segment gets to 20% tombstones, rebuild it**, since dead nodes waste memory and degrade the graph.

### Deletion that must be fast

One product requirement deserves separate attention. **A photo taken down for being illegal, or removed under a privacy request, must disappear from results now.** The tombstone gives you that: it takes effect on the next query. Physical erasure from segments and backups follows on a deadline, and the system should be able to report that it has happened.

### The builder

The last new box, the **segment builder**, is a batch job, and it runs on different machines from the ones serving queries. **Building an index saturates CPU and disk for hours, and you don't want that competing with shoppers.** Its output goes through one check before it is served:

```python
def publish(segment, queries, truth, min_recall=0.95):
    r = measure_recall(segment, queries, truth)
    if r < min_recall:
        raise BadSegment(f"recall {r:.3f} < {min_recall}")
    storage.upload(segment)
    manifest.add(segment)          # query nodes pick it up
```

A segment built with a wrong parameter would otherwise go live and quietly return worse chairs.

### What to watch

```
freshness lag (upload → searchable)     p99   4 s      target < 60 s
fresh index size                              0.4M     alert  > 5M
tombstone ratio, worst segment                11%      alert  > 20%
segments per shard                            5        alert  > 15
```

The second line is the early warning. **If the builder fails for a week, the fresh index grows until it isn't small any more**, and query latency climbs for reasons that look mysterious unless this number is on a dashboard.

### Reading the diagram

Four boxes have appeared: **writers**, a **log**, a **fresh index, in memory**, and a **segment builder.** **Trace Fathima's chair twice: at 11:03 today and at 11:03 tomorrow.** In each case say which box answers for it. Then pull the plug on the fresh index at noon and say how it gets its contents back.

### What an interviewer will push on

*"How do you make newly added vectors searchable within seconds?"* An LSM-style split. Writes go to a durable log and into a small in-memory index that's searched alongside the main one. In the background, a builder turns them into immutable, optimised segments that replace them. Deletes and updates use tombstones and versions, filtered at query time and cleaned up during compaction.

> **New words**
> - **Segment:** an immutable, self-contained index over a subset of the data.
> - **Tombstone:** a marker recording that an item has been deleted, applied at query time until the item is physically removed.

### Check yourself

**1. A user updates a product photo and search shows both the old and the new image. What is missing?**
Version checking or a tombstone for the old vector. The old one still exists in an immutable segment and must be filtered out.

**2. Query latency has doubled over a week with stable traffic, and the segment builder has been failing silently. Connect the two.**
New vectors have piled up in the fresh in-memory index instead of being built into optimised segments, so that index has grown large and slow to search.

## 5
### Under ₹5,000, delivers to Mysuru

A shopper uploads the photo of their friend's chair and ticks two boxes: **price under ₹5,000, and delivers to 570001.** The system finds the fifty most similar chairs, removes the ones that don't match the filters and shows the results.

**The page is empty.** *No similar products found.*

There are eleven thousand similar chairs under ₹5,000 that deliver to Mysuru. This step is about how the system managed to show none of them, and it is one of the best interview topics in vector search, because the naive design looks completely reasonable.

### What happened

Trace it. The friend's chair was a designer teak armchair.

```
step 1   vector search: 50 most similar chairs
         → 50 designer teak armchairs. ₹28,000 to ₹95,000

step 2   apply filter: price < ₹5,000
         → 0 remain

result   empty
```

**The fifty most similar chairs were all expensive, so filtering them afterwards removed every one.** This is **post-filtering**, and it fails whenever the filter and the similarity point in different directions.

### Try the other order

Fine: filter first, then search within what is left. This is **pre-filtering.**

For a very tight filter, it is perfect. *Chairs from seller 88123* matches 40 items: **take those 40 ids, compute all 40 similarities exactly and you are done in a millisecond.**

But try it with *price under ₹5,000*, which matches **600 million items.** "Search within those" means running nearest-neighbour search over 600 million vectors, and our graph index was built over all billion. **If the walk may only step on items that pass the filter, the paths it relies on are broken wherever a filtered-out item used to be.** Recall collapses, or the search degenerates into a scan.

So:

```
                  works when                 fails when
POST-FILTER       the filter keeps MOST      the filter keeps few
                  items                      → empty results

PRE-FILTER        the filter keeps VERY FEW  the filter keeps many
                  items                      → scanning millions
```

**Neither is right. Each is right for a different query.**

### So decide per query

The deciding quantity has a name: **selectivity, the fraction of items that pass the filter.** It can be estimated before running anything, from the same kind of statistics a SQL query planner keeps:

```python
def selectivity(filters, stats) -> float:
    s = 1.0
    for f in filters:
        s *= stats.fraction_matching(f)    # assumes independence
    return s

selectivity([price_under(5000), delivers_to("570001")], stats)
# 0.60 × 0.34  ≈  0.20
```

And then choose:

```python
def search(query, filters, k=50):
    s = selectivity(filters, stats)
    matching = s * TOTAL

    if matching < 100_000:
        # few enough to check exactly
        ids = attribute_index.ids(filters)
        return exact_search(query, ids, k)

    if s > 0.5:
        # most pass: search normally, over-fetch, then filter
        hits = ann.search(query, k=int(k / s * 2))
        return [h for h in hits if filters.match(h)][:k]

    # the middle: filter during the walk
    return ann.search(query, k=k, predicate=filters.match, ef=int(200 / s))
```

Three strategies:

| Matching items | Strategy | Why |
|---|---|---|
| **Very few** | Fetch them and compare exactly | A short scan beats any index, and recall is 100% |
| **Most** | Search, over-fetch, filter after | Almost nothing is wasted |
| **In between** | **Filter during the search** | Walk through any node, **but only collect matching ones** |

The third line is the subtle one. **The walk is allowed to step on a ₹60,000 chair, to keep the graph connected. It just isn't allowed to put it in the results.** It runs with a larger `ef`, because many of the nodes it visits won't count. Qdrant, Milvus and others implement variations of this.

This is why the router in the diagram is labelled **planner.**

### The shopper, again

```
filters: price < 5,000 and delivers to 570001
estimated selectivity: 0.20  →  filter during the walk

result: 50 chairs, ₹1,800 – ₹4,950, all deliverable,
        cane and sheesham armchairs that look like the teak one
        latency 58 ms
```

### Filters need their own index

`attribute_index.ids(filters)` assumed something: **that we can answer "which ids have price under 5,000?" quickly.** That is an ordinary inverted index, or a bitmap per value, kept alongside the vectors in each segment:

```
category = chair     → bitmap  1 0 0 1 1 0 1 ...
price    < 5,000     → bitmap  1 1 0 0 1 0 1 ...
pincode  570001      → bitmap  1 0 0 1 1 0 0 ...
                                 AND
                               1 0 0 0 1 0 0 ...   ← matching ids
```

Combining bitmaps is extremely fast. Structured libraries such as Roaring bitmaps exist for exactly this.

### The most important filter is who is asking

Now the second half of the step's summary: **partition by tenant.** Suppose the same platform offers a private feature, where each seller searches *their own* catalogue. The filter `seller_id = 88123` is on every query and matches 0.00004% of the data.

**Don't treat that as a filter at all. Make it the layout.** Store each tenant's vectors together, in their own partition, and a query for seller 88123 opens that partition and never sees anything else:

```
big tenants     own shard or own index
medium tenants  own partition within a shard
tiny tenants    grouped together; brute force within a tenant
                (400 vectors is nothing)
```

Two benefits, and the second matters more. **It is fast**, since the search space is tiny. And **it is safe**: a bug in a filter expression can't return another seller's private photos, because they were never in the data being searched. **Security boundaries belong in the layout, and not in a `WHERE` clause that someone can forget.**

```python
def search_private(caller, query, k=50):
    partition = partitions.for_tenant(caller.tenant_id)   # from auth
    return partition.search(query, k=k)                   # nothing else is reachable
```

Note where `tenant_id` comes from: **the authenticated session, and never the request body.**

### Correlated filters

One refinement, if there is time. The selectivity estimate multiplied fractions, assuming the filters are independent. **`category = chair` and `material = teak` are not**, and `brand = Godrej` and `category = saree` match nothing at all. Estimates can be badly off, so add a safety net: **if a search returns far fewer than k results, retry with the next strategy.** A second attempt at 40 ms is much better than an empty page.

### Reading the diagram

The boxes haven't changed, and one label now makes sense: **router, planner.** **Give it three queries: similar chairs with no filter, similar chairs under ₹5,000 and similar chairs from seller 88123.** For each, say which strategy it picks and roughly how many vectors get compared. Then say which of the three should never have reached the shared index at all.

### What an interviewer will push on

*"How do you combine vector similarity search with metadata filters?"* It depends on selectivity. Very restrictive filters: get matching ids from an inverted index and search them exactly. Loose filters: ANN with over-fetch, then filter. In between: apply the filter during the graph walk, traversing non-matching nodes but only returning matching ones. A planner picks from cardinality statistics. Tenant isolation I'd do by partitioning and not by filtering.

> **New words**
> - **Selectivity:** the fraction of items that satisfy a filter.
> - **Pre-filtering / post-filtering:** applying a filter before, or after, the similarity search.
> - **Tenant partitioning:** storing each customer's data separately so that searches are confined to it.

### Check yourself

**1. A filter matches 3,000 of a billion items. Which strategy, and why?**
Fetch the 3,000 ids from the attribute index and compare them exactly. It is faster than walking a billion-node index and gives perfect recall.

**2. Post-filtering returns 4 results when 50 were requested and thousands of matching items exist. Explain.**
The nearest neighbours mostly failed the filter. Only a few of the top candidates matched. Filter during the search, or over-fetch far more, according to the filter's selectivity.

## 6
### A better model

It is a year later. The ML team has trained a new image model, and it is much better: **it understands that a cane chair photographed from behind is the same chair.** They want it in production this quarter.

A junior engineer proposes a sensible-sounding plan. *Switch new uploads to the new model today, and re-embed the old photos gradually in the background. In a few months, everything will be on v2.*

**Search would be broken from the first afternoon.** Understanding why is the callout on this step, and it takes one picture.

### Two maps

Recall what an embedding is: a position on a map, where nearby means similar. **Each model draws its own map.** They are not the same map.

```
model v1's map                 model v2's map

  • cane chair                        • pressure cooker
     • teak chair                        • kadhai
                                  
         • pressure cooker         • teak chair
           • kadhai                  • cane chair
```

Both maps are good. The chairs are together on each, and so are the pans. **But the chairs are top-left on one and bottom-left on the other.** A coordinate from the first map means nothing on the second.

Now run the junior engineer's plan. A shopper's photo of a cane chair is embedded with v2, and compared against an index that is 98% v1. **The point where v2 puts "cane chair" is, on v1's map, somewhere among the pressure cookers.** The shopper is shown kadhais.

> **Vectors from different models are not comparable.** Not approximately, not with a normalisation step. A similarity score between them is noise.

And it fails silently. No error, no exception, the right number of results with plausible-looking scores.

### So: build a second index

Which dictates the procedure completely. **The new model gets its own index, built from scratch alongside the old one, and traffic moves only when it is complete.** It is a blue-green deployment, for data.

```
1. BUILD      create an empty v2 index next to v1
2. DUAL-WRITE every new upload is embedded twice, into both
3. BACKFILL   embed the existing billion photos with v2
4. CATCH UP   verify v2 has everything, including deletes
5. EVALUATE   is search actually better?
6. SWITCH     move queries to v2, gradually
7. CLEAN UP   delete v1, after a week of being able to go back
```

Queries stay entirely on v1 until step 6. **At no moment does a query vector from one model touch stored vectors from the other.**

### Dual-write first

The order of 2 and 3 matters. **Start writing new items to both before starting the backfill.** Otherwise every photo uploaded during the weeks of backfilling is missing from v2.

```python
async def on_upload(photo):
    for version in config.write_versions:          # ["v1", "v2"]
        vec = await models[version].embed(photo)
        await log.append(topic=f"vectors.{version}",
                         id=photo.id, vector=vec, ts=photo.updated_at)

async def on_delete(photo_id, ts):
    for version in config.write_versions:
        await log.append(topic=f"vectors.{version}",
                         id=photo_id, deleted=True, ts=ts)
```

Deletes go to both as well. **And the timestamp on each write matters**: the backfill will reach a photo that a seller replaced yesterday, and it must not overwrite the newer vector with one computed from the old image. Newest `ts` wins.

### The backfill

This is the expensive part, and an interviewer will want numbers:

```
1,000,000,000 photos
÷ ~800 images per second per GPU for this model
= 350 GPU-hours … per 1 billion at 800/s ≈ 347 hours

on 32 GPUs        ≈  11 hours of pure inference
reading 1B images
from object store ≈  the real bottleneck: plan for 4–6 days
at ₹250/GPU-hour  ≈  ₹87,000 of compute
building indexes  ≈  2 more days
                     ────────────────
about a week, and well under ₹5 lakh all in
```

It is a long-running batch job, so it has the properties of one. **Split into chunks, checkpointed, idempotent and throttled** so it doesn't starve production reads from the image store:

```python
async def backfill(version: str):
    async for chunk in chunks(after=progress.load(version), size=10_000):
        async with throttle:
            vecs = await models[version].embed_many(chunk.photos)
            await writer.write_if_newer(version, chunk.ids, vecs, chunk.timestamps)
        progress.save(version, chunk.last_id)
```

And keep the original images. **You can only ever re-embed what you still have.** A pipeline that stored vectors and discarded the sources has locked itself to its first model.

### Evaluate before switching

A better model on the ML team's benchmark is a hypothesis about your search. **Test it on your traffic, while v2 is complete and not yet live:**

```
10,000 real queries from last week, run against both

                                  v1      v2
clicked item appears in top 10   41.2%   48.9%   ▲
  furniture                      38.0%   52.4%   ▲▲
  sarees                         55.1%   49.3%   ▼   ◀── look at this
  electronics accessories        33.7%   41.0%   ▲
p99 latency                      62 ms   71 ms
```

Better overall, **and noticeably worse for sarees, which are a fifth of the company's revenue.** The new model weights shape over fine pattern, and for a Kanjeevaram the pattern is the product. That is far better to learn here than from sellers. The team fine-tunes on textiles, rebuilds and runs it again.

Note also that **tuning doesn't carry over.** The `nprobe`, the shortlist size and any similarity threshold in product code were chosen for v1's map and need re-measuring for v2's.

### Switch, with a way back

The switch is a config change, ramped by share of traffic:

```yaml
search:
  image_index:
    v1: 95
    v2: 5        # then 25, 50, 100 over two weeks
```

```python
def route(user_id: str) -> str:
    v = bucket(user_id, salt="image-index-v2")
    return "v2" if v < config.v2_percent else "v1"
```

One rule in there that is easy to miss: **the query must be embedded with the same version as the index it is routed to.** So the version is chosen once per request, and both the model call and the index lookup use it.

```python
version = route(user.id)
vec = await models[version].embed(photo)
hits = await indexes[version].search(vec, k=50)
```

Because v1 is still complete and still receiving writes, **rolling back is setting a number to zero.** That is worth a week of double storage.

### Record the version

Finally, a small habit that prevents a large class of incident. **Every index stores which model produced its vectors, and every query carries which model produced it, and a mismatch is an error:**

```python
def search(self, query_vec, model_id: str, k: int):
    if model_id != self.model_id:
        raise ModelMismatch(f"index is {self.model_id}, query is {model_id}")
    ...
```

That turns the silent kadhai bug into an exception on the first request.

### Reading the diagram

No new boxes: **this step is the whole diagram, twice.** Draw a second copy of everything below the router and label the two v1 and v2. **Then mark which arrows are active on day 1 of the backfill, and which on the day of the switch.** There should be a period in which writes go to both and reads go to one.

### What an interviewer will push on

*"You want to upgrade the embedding model behind a billion-vector index. How?"* Vectors from different models aren't comparable, so it's a parallel index. Start dual-writing to old and new, backfill existing items with a throttled, resumable job that won't overwrite newer writes, evaluate on real queries by segment, then shift reads gradually with each query embedded by the matching model. Keep the old index until you're sure, for instant rollback.

> **New words**
> - **Backfill:** computing and writing values for existing data under a new scheme.
> - **Dual-write:** writing each change to both the old and the new system during a migration.
> - **Blue-green deployment:** running two complete versions side by side and switching traffic between them.

### Check yourself

**1. Why must dual-writing begin before the backfill?**
Items created or changed while the backfill runs would otherwise be missing or stale in the new index.

**2. After switching to a new embedding model, a "duplicate listing" detector that flags similarity above 0.93 stops finding anything. Why?**
Similarity scores are model-specific. A threshold chosen for the old model doesn't transfer and has to be re-calibrated on the new one.

## 7
### Nothing is on fire

Every dashboard is green. Latency is 58 ms at p99. Error rate, zero. Uptime, 99.99%. **And for three weeks, search has been returning 31 of the true fifty most similar chairs instead of 48.**

A config change on the 4th set `nprobe` to 8 instead of 64, during an incident, to shed load. Nobody changed it back. Queries got faster, which looked like good news. **Sellers in one category have seen their sales fall by a sixth and don't know why.**

This last step is about the defining operational property of these systems, and it is the summary: **recall fails silently.**

### Why nothing noticed

Think about how other systems fail. A database that loses rows returns errors or obviously wrong counts. A web server that breaks returns 500s.

**An approximate index that breaks returns fifty chairs.** They are chairs. They look similar. The response has the right shape, the right status code and reasonable scores. The only thing wrong is that better chairs exist and weren't found, **and you can't see the absence of a result you never knew about.**

The list of ways to get here is long, and none of them throws:

- A dial turned down and not turned back up
- A segment built with wrong parameters
- One shard of eight failing to load, so an eighth of the catalogue is invisible
- Tombstones accumulating until graph paths degrade
- The catalogue drifting away from the clusters IVF learned a year ago
- A bug in quantisation after a library upgrade

### So compute the right answer and compare

There is exactly one way to know whether approximate search is returning the right things: **run the exact search and compare.** We said brute force over a billion was too slow to serve. **It is not too slow to do a few hundred times an hour, offline.**

That is the check, and it runs forever:

```python
async def audit(sample_size=200):
    queries = await query_log.sample(sample_size, since=hours(1))

    exact = await brute_force.search_many(queries, k=50)   # batch job
    scores = []
    for q, truth in zip(queries, exact):
        got = await production.search(q.vector, q.filters, k=50)
        scores.append(recall_at_k([h.id for h in got], truth))

    metrics.gauge("search.recall_at_50", np.mean(scores))
    metrics.gauge("search.recall_at_50.p5", np.percentile(scores, 5))
```

Three details make it trustworthy:

- **Queries come from real traffic**, with their real filters
- **It goes through the production path**, router, planner and all, so it catches routing bugs as well as index bugs
- **It reports the 5th percentile as well as the mean**, because a mean of 0.95 can hide a category that is at 0.4

### Making brute force affordable

A billion comparisons per query sounds alarming for something run continuously. **Batching makes it cheap**: read each block of vectors once and compare it against all 200 sampled queries at the same time.

```python
def exact_batch(queries: np.ndarray, blocks, k=50):
    best = TopK(len(queries), k)
    for ids, vectors in blocks:                 # stream 4 TB once
        best.update(ids, queries @ vectors.T)   # 200 queries per read
    return best.ids()
```

One pass over the data answers all 200. **On a GPU node it is minutes of work**, and the cost is a rounding error against the infrastructure it is protecting.

### The dashboard that would have caught it

```
search health, last 24 h

p99 latency                58 ms      ✓
errors                     0.001%     ✓
recall@50, mean            0.62       ✗  target ≥ 0.95   ◀──
recall@50, p5              0.31       ✗
  └ furniture              0.58
  └ sarees                 0.64
shards answering           8 / 8      ✓
freshness lag p99          4 s        ✓
empty-result rate          0.4%       ✓

change log: 4 Dec 02:14  nprobe 64 → 8  (incident 2291)
```

With an alert on the third line, **the incident lasts one hour instead of three weeks.** And note the last line: config changes plotted on the same screen as the metric they affect.

### Alert, and gate

The same measurement is used in two places:

```yaml
alerts:
  - name: recall_dropped
    when: search.recall_at_50 < 0.93 for 30m
    severity: page
  - name: recall_segment
    when: search.recall_at_50.p5 < 0.80 for 2h
    severity: ticket

gates:
  - on: segment_publish        # step 4
    require: recall_at_50 >= 0.95
  - on: index_switch           # step 6
    require: recall_at_50 >= 0.95
```

**Continuously, to catch drift. And as a gate, before anything new goes live.**

### Recall isn't relevance

One distinction to keep clear, because an interviewer may probe it. **Recall measures whether the index finds what the embedding model considers nearest. It says nothing about whether the model's idea of nearest is any good.** A perfect index over a bad model returns the wrong chairs with 100% recall.

So there are two measurements, owned differently:

| | Question | Measured by | If it drops |
|---|---|---|---|
| **Recall** | Is the index working? | Comparison with brute force | An engineering problem |
| **Relevance** | Are these good results? | Clicks, purchases, human judgement | A model or product problem |

### And now, the most useful thing in the lesson

The second callout on this step, and the one that will make an interviewer trust you: **for a few million vectors, use your existing database and stop there.**

Everything in this lesson, quantisation, disk indexes, segments, planners, parallel re-embedding, exists because of the number *one billion.* **Most companies asking for vector search have 800,000 help articles.** For them the entire design is:

```sql
CREATE EXTENSION vector;

ALTER TABLE articles ADD COLUMN embedding vector(1024);

CREATE INDEX ON articles
  USING hnsw (embedding vector_cosine_ops);

SELECT id, title
FROM   articles
WHERE  lang = 'kn' AND published
ORDER  BY embedding <=> $1
LIMIT  10;
```

pgvector, in the Postgres they already run. **The vectors sit next to the data, so filters are a `WHERE` clause, deletes are a `DELETE`, backups already exist and there is no second system to keep in sync.** A rough guide:

```
< 100k vectors     brute force is fine
< 5–10M            pgvector, or the vector support in your search engine
< 100M             a dedicated vector database
~1B and beyond     this lesson
```

*"Before I design this, how many vectors do we have?"* is a very strong first sentence in this interview.

### The whole answer, in one minute

> "A billion 1,024-dimensional vectors is 4 TB, so I'd keep quantised codes in memory, search them with IVF or a disk-based graph and rescore a few hundred candidates from full vectors on SSD, sharded with scatter-gather. Writes go to a log and a small fresh index, later built into immutable segments, with tombstones for deletes. A planner picks a filtering strategy by selectivity, and tenants are partitioned. Model upgrades are a parallel index. I monitor recall continuously against brute force. And at a few million vectors, I'd use pgvector."

### Reading the diagram

The finished system. **For each box, invent one way it could be subtly broken while every request still succeeds.** You should be able to do all of them, which is the argument of this step. Then say which single measurement would catch most of your list.

### What an interviewer will push on

*"How would you know if your vector search was returning bad results?"* Continuously measure recall: sample real queries with their filters, compute exact nearest neighbours offline with batched brute force and compare against what production returns, alerting on the mean and a low percentile. The same check gates new segments and index migrations. Separately I'd track relevance through clicks, since perfect recall over a poor embedding is still poor search.

> **New words**
> - **Recall monitoring:** continuously comparing approximate search results with exact results on sampled queries.
> - **Silent failure:** a fault that degrades results without producing errors.

### Check yourself

**1. p99 latency improved by 60% after an incident last month and nobody shipped an optimisation. Why might that be bad news?**
A search parameter may have been turned down, reducing how much of the index is explored. Latency falls and so does recall. Check recall and recent config changes.

**2. Recall@10 is 0.99 and users say search results are irrelevant. Where do you look?**
At the embedding model, the data or the product. The index is faithfully returning the model's nearest neighbours, so the problem is what the model considers near.

**3. A startup with 600,000 documents asks you to design a sharded vector search cluster. What do you say?**
That they don't need one. Use pgvector or the vector support in a database they already run, measure and revisit if they grow by one or two orders of magnitude.
