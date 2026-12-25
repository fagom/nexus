## 1
### "That red thing for making dosas"

Somebody opens a shopping app with 100 million listings and types:

> flat pan for dosa non sticky

The listing they want says:

> **Anti-adhesive tawa, 28 cm, hard anodised**

Count the words the two have in common. **None.** *Pan* against *tawa*, *non sticky* against *anti-adhesive.* A search engine that matches words will not show them the product, and they will conclude that the app doesn't sell it.

This lesson is about search that would find it, **and specifically about making that search fast when there are a hundred million items.**

### Turning meaning into position

The starting point is from the embeddings lesson. An **embedding model** takes a piece of text and returns a fixed-length list of numbers, a **vector**, arranged so that **texts with similar meanings get similar vectors.**

The easiest way to hold this is as a map. Imagine every product placed as a dot, with related things near each other:

```
                 kitchen
          ● anti-adhesive tawa
         ● cast iron dosa pan
           ★ "flat pan for dosa non sticky"
              ● crepe pan
      ● pressure cooker

  
                                        ● running shoes
                                      ● walking sandals
                                          footwear


        ● phone case
      ● screen guard
        electronics
```

The query is turned into a dot too, the ★, **by the same model.** And now searching has become a geometric question:

> **Which dots are nearest to the star?**

The answer is the tawa, the cast iron pan and the crepe pan. **No word matching took place at any point.**

### How many dimensions?

The picture has two dimensions so that it can be drawn. Real embeddings have several hundred or more. **This lesson's system uses 1,024**, so each product is a list of 1,024 numbers:

```
"Anti-adhesive tawa, 28 cm, hard anodised"
   → [ 0.031, -0.118, 0.442, 0.007, ... 1,020 more ]
```

You can't picture 1,024 dimensions and nobody can. It doesn't matter, because **distance is computed the same way in 1,024 dimensions as in 2.**

### Measuring "near"

Three measures appear in vector databases, and you should recognise all three:

| Measure | Question it asks | Larger means |
|---|---|---|
| **Cosine similarity** | Do the two arrows point the same way? | More similar |
| **Dot product** | Same, but longer arrows score higher | More similar |
| **Euclidean (L2) distance** | How far apart are the tips? | **Less** similar |

If you scale every vector to length 1 first, called **normalising**, **all three produce the same ranking.** Most text embedding models are used this way, and then similarity is just a dot product:

```python
import numpy as np

def normalise(v):
    return v / np.linalg.norm(v)

q = normalise(embed("flat pan for dosa non sticky"))
d = normalise(embed("Anti-adhesive tawa, 28 cm"))

float(q @ d)     # 0.78  close
```

The practical rule: **use the measure the embedding model was trained for**, which its documentation will state.

### A complete vector search, in eight lines

It is worth seeing that the basic thing is tiny. For a catalogue of a few thousand items, this is a working semantic search engine:

```python
docs = np.stack([normalise(embed(t)) for t in titles])

def search(query, k=10):
    q = normalise(embed(query))
    scores = docs @ q                  # similarity to every item
    top = np.argsort(-scores)[:k]
    return [(titles[i], float(scores[i])) for i in top]

search("flat pan for dosa non sticky")
# [('Anti-adhesive tawa, 28 cm', 0.78),
#  ('Cast iron dosa pan', 0.74), ...]
```

**Embed everything once. For each query, compare with all of them and take the best.** There is no database here and no index.

### So where is the problem?

It is in the comment on one line: **similarity to every item.** With 5,000 products, `docs @ q` takes a millisecond. With 100 million, it is a very different story, and that is the next step.

### What the embedding doesn't know

Before going on, one caution that will matter in production. **The vector captures what the text is broadly about.** Properties that hang on one word or digit are captured badly:

```
"iPhone 15 case"    vs   "iPhone 16 case"     very close. won't fit
"shoes under ₹2000" vs   "shoes under ₹20000" very close
"sugar-free"        vs   "sugar"              closer than you'd like
"SKU-88213"         vs   "SKU-88231"          nearly identical
```

So a real product search combines vector search with **filters** for things like price, and with **keyword search** for model numbers. The first is in step 5 and the second is the next lesson.

### Reading the diagram

Two boxes: a **query**, and **embed, 1,024 dims.** Say what goes into the second box and what comes out of it, including the size of the output. Then answer: **was the query embedded before or after the products were, and why does it have to be the same model?**

### What an interviewer will push on

*"How does semantic search work?"* Documents are embedded offline into vectors such that similar meanings are close, the query is embedded with the same model and retrieval is finding the nearest vectors by cosine or dot product. At small scale that's a brute-force matrix product. At large scale it needs an approximate nearest neighbour index, and in production it's combined with filters and keyword search.

> **New words**
> - **Vector search:** finding the stored vectors most similar to a query vector.
> - **Nearest neighbours:** the stored vectors closest to the query under the chosen measure.
> - **Normalised:** scaled to length 1.

### Check yourself

**1. Two vectors are normalised and their dot product is 0.95. What does that say?**
They point in nearly the same direction, so the two texts are very similar according to this model.

**2. A user searches "charger for Samsung S24" and gets chargers for the S22. Why might vector search alone do this?**
The two product descriptions are almost identical in meaning, and the model number is a small detail in the vector. Use a filter or keyword matching for the model.

## 2
### Now with a hundred million

The eight-line search works perfectly on 5,000 products, and you are asked to launch it on the whole catalogue: **100 million listings.** Before writing anything, do the sums. There are two, one for time and one for memory, and both are bad.

### Time

The search compares the query with every vector. Each comparison is a dot product over 1,024 numbers: 1,024 multiplications and 1,024 additions.

```
100,000,000 vectors × 2,048 operations  ≈  2 × 10¹¹ operations
```

Two hundred billion operations, **for one query.** And the arithmetic isn't even the worst part. Every vector has to be read from memory:

```
100,000,000 vectors × 1,024 numbers × 4 bytes  =  410 GB
read at ~100 GB/s, a good server               =  about 4 seconds
```

**Four seconds per search, using the entire memory bandwidth of the machine.** The app's budget for search is perhaps 100 milliseconds, and it receives 3,000 searches a second.

### Memory

Look at the other number in that calculation. **410 GB.** To be searched quickly, the vectors want to be in RAM, so this is a machine with half a terabyte of memory, per replica, for the raw vectors alone.

### This is called brute force

Comparing with everything is **exact nearest neighbour search**, also called flat search or brute force. It has one great virtue: **it always finds the true closest items.** And its cost is linear:

| Vectors | Time per query | Verdict |
|---:|---:|---|
| 10,000 | < 1 ms | **Use it** |
| 100,000 | ~5 ms | **Use it** |
| 1 million | ~40 ms | Fine at low traffic |
| 10 million | ~400 ms | Too slow for most products |
| **100 million** | **~4 s** | **No** |

Read the top of that table as carefully as the bottom. **Up to a few hundred thousand vectors, brute force is the right answer**, and proposing a distributed vector database for a company wiki of 40,000 chunks is a mistake in the other direction.

### Would an ordinary index help?

If you come from databases, the instinct is *add an index.* It is worth seeing why a B-tree doesn't work, because it explains why this needs special structures at all.

**A B-tree works because values can be sorted.** To find a price of ₹499, you go left or right, discarding half the data each time.

**Vectors can't be sorted by closeness**, because closeness depends on the query. You could sort by the first of the 1,024 numbers, but two vectors can have nearly the same first number and be far apart in the other 1,023. Spatial trees such as k-d trees handle two or three dimensions well, **and in high dimensions they degrade until they visit almost every point.** This has a name, the **curse of dimensionality.**

### Could we parallelise it?

Another reasonable idea. Shard the 100 million vectors over 40 machines, search all of them at once and merge the results.

**Latency becomes fine: 100 ms each, in parallel.** But every query still does all the work. At 3,000 queries a second:

```
each machine can do ~10 queries/s by brute force
3,000 queries/s ÷ 10  =  300 copies of the 40-machine fleet
                      =  12,000 machines
```

**Parallelism divides the latency and does nothing for the total work.** To fix throughput, each query has to look at fewer vectors.

### The bargain

So here is the question that unlocks everything:

> **What if we don't insist on the exact ten nearest items?**

Think about the shopper. If the true results are tawas 1 through 10 and we show tawas 1 through 9 and number 12, **they will never know, and they will buy a tawa.**

That permission changes the problem completely. There are index structures that look at **perhaps 0.01% of the vectors** and return nearly all of the right answers. This is **approximate nearest neighbour** search, or **ANN**, and its quality is measured with one number:

> **Recall**: of the true top k, what share did we return?

```python
def recall(approx_ids, exact_ids):
    return len(set(approx_ids) & set(exact_ids)) / len(exact_ids)

recall([1,2,3,4,5,6,7,8,9,12], [1,2,3,4,5,6,7,8,9,10])  # 0.9
```

Recall of 0.95 means that, on average, 19 of every 20 true results are found. **Good systems get that or better, in a few milliseconds.** You measure it by running brute force offline on a sample of queries and comparing, which is another reason brute force stays useful.

### Three quantities, pick your balance

Everything in the rest of the lesson is a trade among these three:

```
                 recall
                   ▲
                  ╱ ╲
                 ╱   ╲
                ╱     ╲
               ╱       ╲
     latency  ◀─────────▶  memory
```

Want higher recall? Spend time or memory. Want less memory? Spend recall or time. **Naming these three dials is half of a good interview answer on vector search.**

### Reading the diagram

A new box: **full vectors on SSD.** It isn't connected to the query path yet. Compute its size for 100 million vectors of 1,024 dimensions, and then say why it says *SSD* and not *RAM.* How it eventually gets used, without being searched, is step 4.

### What an interviewer will push on

*"Why not just compare the query with every vector?"* It's exact and fine up to hundreds of thousands of vectors, but cost is linear: at 100 million 1,024-dimension vectors each query reads about 400 GB, which is seconds of latency and hopeless throughput. So we use approximate nearest neighbour indexes that visit a tiny fraction of the vectors, and measure what we give up as recall.

> **New words**
> - **Brute-force (flat) search:** comparing the query with every stored vector.
> - **ANN:** approximate nearest neighbour search.
> - **Recall (for ANN):** the share of the true nearest neighbours that the approximate search returns.

### Check yourself

**1. How much memory do 20 million 768-dimension float32 vectors take?**
About 61 GB.

**2. A team has 60,000 document chunks and plans to spend a sprint evaluating ANN databases. What would you say?**
At that size brute force, or pgvector in their existing Postgres, takes milliseconds. They don't need to solve this problem yet.

## 3
### Finding a house in a city you don't know

You are looking for a friend's house in Chennai, and you have never been. You don't knock on every door in the city. What you do has three stages:

1. **Take the highway** to roughly the right part of town. Huge jumps
2. **Take the main roads** to the right neighbourhood. Medium jumps
3. **Walk the lanes**, asking, until you find the house. Small steps

**You looked at a few hundred buildings out of a million.** The most widely used vector index works in exactly this way. It is called **HNSW**, for Hierarchical Navigable Small World, and each word in that name is one idea.

### Idea 1: connect each point to its neighbours

Start with the lanes. When building the index, **link every vector to a handful of the vectors nearest to it**, say 16. The result is a graph.

```
        tawa ●────────● dosa pan
           ╱ ╲        │
          ╱   ╲       │
  crepe  ●─────● griddle
         │            
         │            
  wok    ●────────● kadai
```

Now you can search by walking. **Stand on any node, look at its neighbours, move to whichever is closest to the query and repeat.** When no neighbour is closer than where you stand, stop.

```python
def greedy(graph, start, q):
    here = start
    while True:
        best = max(graph[here], key=lambda n: similarity(n, q))
        if similarity(best, q) <= similarity(here, q):
            return here
        here = best
```

It is the game of *warmer, colder.* **This is the "navigable" part.**

### Idea 2: add long-distance links

One problem. If the walk starts at *running shoes* and the answer is *tawa*, **and every link is to a near neighbour, it will take millions of small steps to cross the catalogue.**

The fix is to include some links to far-away points. A few long edges make it possible to get from anywhere to anywhere in a small number of hops. That property is called a **small world**, after the observation that any two people are connected by about six acquaintances.

### Idea 3: stack layers

HNSW organises the long and short links into levels, like the road system:

```
LAYER 2   very few points, long jumps             "highways"

          ●━━━━━━━━━━━━━━━━━━━━━━━━━━●
        shoes                      tawa region
                                     │ descend
                                     ▼
LAYER 1   more points, medium jumps               "main roads"

          ●━━━━━●━━━━━━━●━━━━━━━●━━━━●
                      cookware     pans
                                     │ descend
                                     ▼
LAYER 0   every point, short links                "lanes"

          ●─●─●─●─●─●─●─●─●─●─●─●─●─●─●
                                  ★ tawa
```

Every vector is in layer 0. **A random few are also in layer 1, and a few of those are in layer 2.** That is the "hierarchical".

A search starts in the sparse top layer, does the greedy walk there, **drops down a layer at the point it reached**, walks again and drops again. At layer 0 it looks around more carefully and returns the best k.

### What it costs

For our catalogue, the change is dramatic:

| | **Brute force** | **HNSW** |
|---|---:|---:|
| Vectors compared per query | 100,000,000 | **~5,000** |
| Latency | ~4 s | **~5 ms** |
| Recall@10 | 100% | **~97%** |
| Work grows with catalogue size | Linearly | **Roughly logarithmically** |

**Twenty thousand times less work, for 3% of recall.**

### The three settings you'll actually meet

Any HNSW index exposes these, under roughly these names:

| Setting | Means | Raise it for | At the cost of |
|---|---|---|---|
| `M` | Links per point | Better recall | **Memory** |
| `ef_construction` | How carefully to search while building | A better graph | **Build time** |
| `ef_search` | How many candidates to keep while querying | **Better recall, tunable live** | **Query latency** |

The last is your main production dial. In Postgres with pgvector:

```sql
CREATE INDEX ON products
  USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 200);

SET hnsw.ef_search = 100;

SELECT id, title
FROM   products
ORDER  BY embedding <=> $1
LIMIT  10;
```

A typical curve as you turn it:

```
ef_search   recall@10   p95 latency
    40         91%         3 ms
   100         97%         5 ms
   400         99.3%      14 ms
  1000         99.8%      31 ms
```

**You pick the row that fits your latency budget.** Note the shape: the last half a percent is expensive.

### What HNSW is bad at

It is the default for good reasons, and it has real weaknesses:

- **Memory.** It wants the vectors *and* the graph in RAM. For us, 410 GB of vectors plus roughly 25 GB of links
- **Building is slow.** Hours for 100 million points
- **Deletes are awkward.** A removed point may be a stepping stone for searches, so it is usually marked as deleted and cleaned up by a later rebuild. **A catalogue with heavy churn needs periodic reindexing**

### The main alternative: IVF

The other family worth knowing is **IVF**, inverted file, and it fits in a paragraph. **Cluster the vectors in advance into, say, 10,000 groups with k-means. At query time, find the few clusters whose centres are nearest to the query and brute-force only inside those.** It is like going to the cookware aisle and searching the shelf.

| | **HNSW** | **IVF** |
|---|---|---|
| Structure | Layered graph | Clusters |
| Recall at a given latency | **Usually better** | Good |
| Extra memory | Higher | **Low** |
| Build time | Slower | **Faster** |
| Main dial | `ef_search` | Clusters probed, `nprobe` |
| Weak spot | Memory, deletes | Points near a cluster boundary get missed. Clusters go stale as data shifts |

In an interview: **default to HNSW, mention IVF when memory is tight.**

### Reading the diagram

A new box in the path: **HNSW layers**, after **embed.** Narrate a search for the dosa pan through it: where the walk starts, what happens at each layer and what comes out at the bottom. Then say which single setting you'd change if the product team complained that good items are sometimes missing from results.

### What an interviewer will push on

*"How does HNSW work?"* It's a multi-layer proximity graph. Each vector links to near neighbours, and a random subset appears in sparser upper layers. Search starts at the top, greedily moves towards the query, descends and finishes with a wider search at the bottom layer. M controls links and memory, ef_search trades recall against latency. Query cost grows roughly logarithmically.

> **New words**
> - **HNSW:** hierarchical navigable small world, a layered graph index for approximate nearest neighbour search.
> - **IVF:** inverted file index, which clusters vectors and searches only the clusters nearest the query.
> - **ef_search:** the size of the candidate list during an HNSW search.

### Check yourself

**1. Recall@10 is 92% and you have 20 ms of latency budget unused. What do you change first?**
Raise `ef_search`. It can be tuned at query time and trades latency for recall.

**2. Why does HNSW have upper layers at all?**
They provide long jumps, so a search can reach the right region in a few hops instead of walking there through short links.

## 4
### The memory bill

HNSW solved the time problem: 5 milliseconds a query. Then you price the servers. **The index wants about 435 GB of RAM**, and you need three replicas for availability, so call it **1.3 terabytes of memory.** Somebody from finance would like a word.

This step is how to cut that by an order of magnitude or more, with very little loss. It uses an idea you use yourself every time you open a photo gallery.

### Thumbnails

You have 20,000 photos and you want the one of your sister at Hampi. **You don't open 20,000 full-resolution images.** You scroll through thumbnails, which are tiny and blurry and entirely good enough to narrow it to six. **Then you open those six properly.**

Vector search can work the same way:

1. **Search over small, rough copies** of the vectors, held in RAM
2. Take the best 200 candidates
3. **Re-score those 200 with the full-precision vectors**, read from SSD
4. Return the best 10

### Making the thumbnails

Making a vector smaller by storing it less precisely is **quantisation.** There are three common ways, in increasing order of aggression.

**Scalar quantisation: 4 bytes per number → 1 byte.** Map each float onto one of 256 levels, as in the model quantisation lesson.

```python
def to_int8(v, scale):
    return np.clip(np.round(v / scale), -127, 127).astype(np.int8)

# [ 0.031, -0.118,  0.442,  0.007]
# [     9,    -34,    127,      2]
```

4× smaller, with very little loss.

**Product quantisation: describe chunks of the vector by reference.** Cut the 1,024 numbers into 64 pieces of 16. For each piece position, learn a codebook of 256 typical patterns in advance. **Then store, for each piece, only the number of the closest pattern**: one byte.

```
original   [ 16 numbers | 16 numbers | 16 numbers | ... 64 pieces ]
                 │            │            │
                 ▼            ▼            ▼
codes      [   #47    |     #203   |     #12    | ... 64 bytes   ]

4,096 bytes  ──▶  64 bytes
```

It is like describing a face to a police artist: *nose 47, eyes 203, jaw 12.* **64× smaller**, with a more noticeable loss. This is **PQ.**

**Binary quantisation: keep only the sign.** Is each number positive or negative? One bit each.

```
[ 0.031, -0.118, 0.442, 0.007, ...]
[   1,      0,     1,     1,   ...]     128 bytes
```

32× smaller, and comparing two is an extremely fast bit operation. It works surprisingly well **with models trained to tolerate it**, and poorly with some that weren't.

### The bill, recomputed

For 100 million vectors of 1,024 dimensions:

| Stored in RAM | Per vector | Total | Recall@10, search only | **With re-scoring** |
|---|---:|---:|---:|---:|
| float32 | 4,096 B | **410 GB** | 97% | — |
| int8 | 1,024 B | 102 GB | 95% | **97%** |
| binary | 128 B | **13 GB** | 80% | **95%** |
| PQ, 64 bytes | 64 B | **6 GB** | 72% | **93%** |

(Illustrative. The exact recalls depend on the data and the embedding model.)

Look at the last two columns. **On its own, binary search loses a lot. With the second stage, almost all of it comes back**, at a thirtieth of the memory.

### Why re-scoring works

It is worth understanding, because the same pattern appears all over search and recommendation systems.

**The rough vectors are bad at deciding whether an item is 3rd or 40th. They are good at deciding whether it is in the top 200.** The errors reshuffle nearby items. They rarely throw a great match out of a generous shortlist.

So the cheap representation does the job it can do, **eliminating 99,999,800 items**, and the expensive one does the job it must, **ordering the last 200.**

```python
def search(q, k=10, shortlist=200):
    # stage 1: approximate, in RAM, over 100M vectors
    ids = index.search(quantise(q), k=shortlist)

    # stage 2: exact, on 200 vectors read from SSD
    full = vector_store.read(ids)             # 200 × 4 KB
    scores = full @ q
    best = np.argsort(-scores)[:k]
    return [ids[i] for i in best]
```

### What the second stage costs

Very little, which is the other half of why this is a good deal:

```
read 200 vectors × 4 KB from NVMe, in parallel   ~ 2   ms
200 dot products                                 ~ 0.1 ms
                                                 ───────
added latency                                    ~ 2 ms
```

And SSD storage for the full 410 GB costs a small fraction of what the same amount of RAM does.

### DiskANN, and friends

If you push this idea further, you get indexes designed to live mostly on SSD from the start. Microsoft's **DiskANN** keeps compressed vectors in RAM and the graph and full vectors on disk, and **serves a billion vectors from one machine with 64 GB of RAM.** It is a good name to know for the *"and what if it were a billion?"* follow-up.

### Another lever: fewer dimensions

One more, which combines with all of the above. Some embedding models are trained so that **the first part of the vector is a good embedding by itself**, called Matryoshka embeddings, after the nesting dolls. You can keep the first 256 of 1,024 numbers and pay a quarter of the memory. It only works with models trained for it, so check the model card.

### In practice

You rarely implement any of this. **It is configuration in Qdrant, Milvus, Weaviate, Elasticsearch and others**, typically a quantisation type and an oversampling factor. What you bring is the sizing and the judgement: how much memory, how large a shortlist and **a recall measurement to prove the settings are acceptable.**

### Reading the diagram

The path is nearly complete: **HNSW layers**, then **exact rescoring, top 200 → 10**, with **full vectors on SSD** feeding the rescoring box from below. Narrate a query through it, and at each box say **how many vectors are being considered and where they live.** That sentence, with numbers, is an excellent whiteboard answer.

### What an interviewer will push on

*"You need semantic search over 500 million vectors on a reasonable budget. How?"* Raw float32 at 1,024 dimensions would be about 2 TB, so I'd keep quantised vectors in memory, int8, binary or PQ, search those for a few hundred candidates and re-score them with full-precision vectors from NVMe. I'd shard the index and validate recall@k against brute force on sampled queries. DiskANN-style indexes are another option.

> **New words**
> - **Scalar quantisation:** storing each vector component in fewer bits, such as 8.
> - **Product quantisation (PQ):** encoding sub-vectors as ids into learned codebooks.
> - **Binary quantisation:** storing one bit per component, typically its sign.
> - **Re-scoring:** recomputing exact similarities for a shortlist found with an approximate representation.

### Check yourself

**1. How much RAM do 50 million 1,024-dimension vectors need as int8?**
About 51 GB, before index overhead.

**2. After switching to binary quantisation, recall@10 fell from 96% to 78%. What would you try before reverting?**
Fetch a larger shortlist, for example 300, and re-score it with full-precision vectors.

## 5
### Three results, then none

The search ships and it is fast. Then a ticket arrives from the team that runs stores for individual sellers:

> *"On a seller's own store page, searching 'tawa' shows nothing. The seller has 14 tawas."*

The store page does something that sounds completely harmless. **It searches the index, and keeps the results that belong to this seller.** This last step is why that is broken, and it is one of the most practically important things to know about vector search.

### Watch it fail

The code:

```python
hits = index.search(q, k=10)                       # top 10 overall
hits = [h for h in hits if h.seller_id == 4821]    # then filter
```

Trace it. There are 2.3 million tawas in the catalogue. **The ten most similar to the query belong to large sellers.** Seller 4821 is a small shop in Madurai, and their best tawa is ranked 6,400th overall.

```
100 million listings
        │  search: top 10
        ▼
   10 tawas, all from big sellers
        │  filter: seller_id = 4821
        ▼
   0 results                          ◀── "No products found"
```

**The filter ran after the search had already thrown the right answers away.** This is called **post-filtering**, and it fails in proportion to how selective the filter is:

| Filter keeps | Of a top 10, you can expect |
|---|---:|
| 50% of the catalogue | ~5 results |
| 10% | ~1 |
| 1% | **Usually 0** |
| One seller, 0.001% | **Effectively always 0** |

### Fix 1: fetch more, then filter

The first patch people try is `k=1000`. It helps for mild filters. **For seller 4821, whose tawa is at rank 6,400, it still returns nothing**, and you have made every query slower.

### Fix 2: filter first

The opposite order. **Find the items that match the filter, then search only those.** For a seller with 900 listings, this is wonderful: brute force over 900 vectors takes well under a millisecond and is exact.

```sql
SELECT id, title
FROM   products
WHERE  seller_id = 4821
ORDER  BY embedding <=> $1
LIMIT  10;
```

The problem is the other end. **A filter like `in_stock = true` matches 80 million items**, and brute-forcing those is the four-second search again.

### Fix 3: filter during the search

The general solution is to push the condition **into the index traversal.** As HNSW walks the graph, it may pass through any node, **but only nodes that satisfy the filter are allowed into the result list**, and it keeps walking until it has k of them.

```python
def search(q, k, allowed):
    results, frontier = [], start_points(q)
    while frontier and not done(results, k, frontier):
        node = frontier.pop_closest()
        frontier.add(neighbours(node))   # walk through anything
        if allowed(node):                # but only keep matches
            results.add(node)
    return results.best(k)
```

Qdrant, Weaviate, Milvus, Elasticsearch and recent pgvector versions have forms of this. **Real engines also switch strategy by selectivity**: brute force when the filter leaves very few items, filtered graph search otherwise.

So the decision looks like this:

```
How many items pass the filter?
│
├─ a few thousand or fewer   ──▶  filter first, brute force
├─ a moderate share          ──▶  filtered HNSW
└─ almost all of them        ──▶  plain HNSW, light post-filter
```

### Fix 4: build it into the layout

If nearly every query carries the **same** filter, go further and make it a property of the storage. In a B2B product where each search is within one company's documents, **partition the index by tenant.** A search touches only that tenant's partition.

```sql
CREATE TABLE chunks (
  tenant_id  bigint,
  embedding  vector(1024),
  body       text
) PARTITION BY HASH (tenant_id);
```

### Filters that are security

One category of filter deserves to be called out. **`tenant_id` and access-control lists are not preferences.** If the condition is dropped, one company sees another's contracts.

So: they are applied **inside the query, on the server, from the authenticated session**, they are enforced in one place that every search path goes through and **there is a test that tries to break them.** Recall can be approximate. Permissions can't.

### Operating it

A few things that are true of every production vector search, and that round out an interview answer:

- **Measure recall continuously.** Sample real queries nightly, run them with brute force offline and compare. **A degraded index returns results happily.** Nothing alerts you unless you built this
- **Measure it per filter class**, because overall recall can look fine while small-seller searches are broken
- **Plan for re-embedding.** A new embedding model means new vectors for all 100 million items, in a second index, switched over when complete
- **Handle churn.** New listings must appear in minutes, and deleted ones must disappear. Schedule compaction or rebuilds
- **Shard by size, replicate by traffic.** More vectors means more shards. More queries means more replicas

### The three dials

The callout on this step is the summary of the lesson: **name the dials: recall, latency and memory.** Every technique has been a move on them.

| Move | Recall | Latency | Memory |
|---|:---:|:---:|:---:|
| Brute force → HNSW | ↓ slightly | **↓↓↓** | ↑ |
| Raise `ef_search` | **↑** | ↑ | — |
| Quantise | ↓ | ↓ | **↓↓↓** |
| Add re-scoring | **↑** | ↑ slightly | — |
| Filter during search | **↑↑** for filtered queries | ↑ slightly | — |

### The whole answer, in one minute

> "Items and queries are embedded into the same space and search is finding nearest neighbours. Brute force is fine up to a few hundred thousand vectors. Beyond that I'd use an ANN index, usually HNSW, a layered neighbour graph that visits a few thousand vectors instead of millions, with ef_search trading recall for latency. To control memory I'd keep quantised vectors in RAM and re-score a shortlist with full vectors from SSD. Filters, especially tenant and ACL, go inside the search, since post-filtering destroys recall. And I'd monitor recall against brute force on sampled queries."

### Reading the diagram

The complete system: **query, embed, HNSW layers, exact rescoring** and **full vectors on SSD**, with a new box, **filter, tenant · ACL**, feeding **into the HNSW search.** Note where its arrow points. Then redraw it incorrectly, with the filter after rescoring, and tell the story of seller 4821.

### What an interviewer will push on

*"Semantic search works, but returns nothing when users filter by their own workspace. Why?"* It's probably post-filtering: the index returns the global top-k and the filter removes all of them because the workspace is a tiny share of the data. I'd apply the filter during the search, brute-force when the filtered set is small or partition the index by workspace, and track recall per filter class.

> **New words**
> - **Post-filtering:** applying conditions to results after the nearest neighbour search has returned.
> - **Pre-filtering:** restricting to matching items before searching.
> - **Selectivity:** the share of items that satisfy a filter.

### Check yourself

**1. A filter keeps 2% of items and you post-filter a top 20. How many results do you expect on average?**
Fewer than one: 0.4.

**2. Each query is restricted to one of 40 enterprise customers, each with about 2 million vectors. What layout would you choose?**
An index or partition per customer. Every query searches only its own, and isolation is structural.

**3. A nightly job shows recall@10 slid from 97% to 88% over two months, with no code changes. Give a plausible cause.**
Churn or drift in the data: many inserts and deletes have degraded the graph, or IVF clusters no longer fit the data. Rebuild the index.
