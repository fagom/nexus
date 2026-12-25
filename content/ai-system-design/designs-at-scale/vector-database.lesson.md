---
title: "Design: a vector database for a hundred billion entries"
level: staff
minutes: 33
summary: Finding similar things among a hundred billion, in under 200 milliseconds and at a price that somebody can pay. The answer begins with an unexpected question, namely how large your customers really are.
outcomes:
  - Calculate what vectors cost in memory, on SSD and in object storage
  - Explain how clusters and one-bit vectors make a huge search small
  - Build filters that don't quietly lose results
  - Notice falling quality, although no error appears anywhere
key_points:
  - Most customers are tiny and asleep. That fact shapes the design more than the largest one does.
  - The truth lives in object storage. Everything faster is just a cache of it.
  - Searching with one bit per number and checking with full precision saves most of the memory traffic.
  - A filter applied after the search can leave you with almost nothing. Filter and search belong together.
  - An approximate search never reports an error. Whoever doesn't measure recall doesn't know if it works.
references:
  - {kind: article, title: "ANN v3: 200ms p99 query latency over 100 billion vectors", url: "https://turbopuffer.com/blog/ann-v3", source: turbopuffer, why: "A calculation from the disk to the CPU cache for precisely this size. The best text on the subject, and the source of several figures here."}
  - {kind: docs, title: turbopuffer architecture, url: "https://turbopuffer.com/docs/architecture", source: turbopuffer, minutes: 20, why: "How a database works whose only durable storage is object storage."}
  - {kind: paper, title: "SPFresh: Incremental In-Place Update for Billion-Scale Vector Search", url: "https://arxiv.org/abs/2410.14452", source: arXiv, why: "How to keep clusters in good shape while data is constantly being added."}
  - {kind: article, title: Filtered HNSW search in Lucene and Elasticsearch, url: "https://www.elastic.co/search-labs/blog/filtered-hnsw-knn-search", source: Elastic, why: "Why a filter can make a graph index slow or wrong, and what helps."}
  - {kind: code, title: pgvector, url: "https://github.com/pgvector/pgvector", source: GitHub, why: "Vectors in Postgres. For many projects that's enough, and you should know the limit."}
  - {kind: video, title: "turbopuffer: Object Storage-native Database for Search", url: "https://www.youtube.com/watch?v=pqoRNwNaxfs", source: CMU Database Group, minutes: 69, why: "The founder explains the decisions to database researchers, who ask awkward questions."}
interview:
  - q: How do you search a hundred billion vectors in 200 milliseconds?
    level: staff
    a: By looking at hardly any of them. The vectors are grouped into clusters, and the clusters again into larger ones, as a tree with around a hundred children per node. A query goes down the tree and only looks into the most promising few hundred clusters on each machine. It compares one-bit versions there, which are 16 times smaller than 16-bit numbers. Only for the best candidates, about one percent, does it fetch the exact vectors from SSD and sort again. The number of clusters is the dial between speed and recall.
  - q: A customer says the search is getting worse, but nothing's red. How do you proceed?
    level: staff
    a: First measure recall, separately for this customer. I take a sample of their real queries, compute the exact answer by brute force in the background, and compare. If recall is low, I look at what's changed, so a very selective filter, many deletions, clusters that have grown unevenly. If recall is good, the search does what it should and the problem's in the vectors, typically a changed embedding model or half-finished re-embedding. Those two look the same to the customer and need completely different repairs.
  - q: When would you advise against a vector database?
    level: staff
    a: Often. Up to about a hundred thousand vectors, comparing all of them is fast enough and exact. Up to some millions, an extension in the database that's already there is the simpler choice, because permissions, backups and transactions already work. A system of its own pays off with a very large number of vectors, a very large number of separate customers, or a need for cheap storage of rarely used data. I'd set this limit using our own data and measurements.
---
An **embedding** turns a text, an image or a sound into a row of numbers. Similar things have similar numbers. The search for "What fits this best?" becomes a search for "Which row is closest?".

For 10,000 rows you simply compare all of them. For a hundred billion, you'd have to read **200 terabytes per question**.

The usual answer in the interview is: "I'd use HNSW." That's the name of a well-known index. It's correct, and it's the point where the conversation begins and not where it ends. Because the next question is: *"It has to be entirely in memory. What does that cost?"*

Ten minutes for you. And don't begin with the index. Begin with who's using the thing.

## 1. What are we building?

We sell vector search as a service. Our customers build assistants, search and recommendations with it.

- **100 billion vectors** in total, 1,024 numbers each
- **5 million separate areas** (we call them *namespaces*), usually one per end customer of our customers
- 10,000 queries a second at peak
- 99th percentile under **200 ms** if the data's been used lately
- Newly written data can be found **immediately**
- Filters: "only documents from 2026 that Ana's allowed to see"

Now ask the most important question: **how are the 100 billion distributed over the 5 million?**

:::bars
title: Namespaces by size
unit: " %"
caption: "An assumed, but typical, distribution. On average it would be 20,000 per namespace, and hardly any is like that."
items:
  - {label: "Under 10,000 vectors", value: 90}
  - {label: "10,000 to 1 million", value: 9.5}
  - {label: "Over 1 million", value: 0.5}
:::

And on a typical day, perhaps **five percent** of them are queried. The rest are sleeping: the customer who tried it out once, the project that's finished.

This turns the task around. We're not building **one** gigantic index. We're building **five million mostly tiny ones**, plus a few giants. A design that only shows the giant has missed the greater part of the business.

## 2. The calculation

100 billion × 1,024 numbers × 2 bytes = **205 TB**. Where do you put them?

| Where | Assumed price per TB and month | 205 TB |
|---|---|---|
| Memory (RAM) | $3,000 | $615,000 |
| SSD | $100 | $20,500 |
| Object storage | $23 | $4,700 |

In addition you need two or three copies in memory, plus the index itself. So "everything in RAM" soon costs over a million a month, and 95 percent of it's for data that nobody's asking about today.

And now the small ones. 10,000 vectors are 20 MB. That's a photo or two. You can compare **all of them** in a few milliseconds. For 90 percent of our namespaces, the best index is therefore: **none**.

:::note
kind: insight
title: From this, the whole design follows
text: |
  Everything lies in object storage, because it's cheap and doesn't lose anything. What's being used moves up to SSD and into memory. Small things get searched completely, large ones get an index. That's three sentences, and each of them comes from a number.
:::

## 3. The simple design

:::slides
title: Store below, search above
nodes:
  c: client 0,1.6 Customer
  r: lb 4,1.6 Router | by namespace
  n: server 8.4,0 Search node | RAM and SSD
  m: server 8.4,3.2 Search node
  o: blob 13.2,1.6 Object storage | the truth
  i: worker 17.4,1.6 Index builder
frames:
  - title: Writing
    text: "The new vectors are written as a small file at the end of a log, in object storage. Only then is it confirmed. From now on nothing can be lost."
    links: ["c ~> r", "r ~> n", "n ~> o: log"]
    hot: [o]
  - title: Tidying up in the background
    text: "Later, the index builder reads the log, sorts the new ones into clusters, and writes new index files. Nobody waits for that."
    links: ["o <-> i"]
    hot: [i]
  - title: First query of the day
    text: "The namespace is cold. The node fetches the overview of the clusters, and then the right clusters. Two or three trips to object storage, about half a second."
    links: ["c -> r", "r -> n", "o ~> n: fetch"]
    hot: [n]
  - title: From then on it's fast
    text: "The files are on the SSD of this node. The router always sends this namespace to the same one. Now it's a matter of milliseconds."
    links: ["c ~> r", "r ~> n"]
    hot: [n]
  - title: A node dies
    text: "Nothing's lost. Another takes over, starts cold and warms up. No copying, no vote about who's the new leader."
    links: ["r ~> m", "o ~> m"]
    hot: [m]
:::

The beauty of it: the search nodes have **no state that matters**. You can add some, remove some, or replace all of them. The difficult parts of a database, such as replication and durability, have been handed over to object storage.

The price is honest too: writing takes 100 to 200 ms, since every confirmation goes there and back. For documents nobody notices. For a game with a thousand changes a second it would be wrong.

**"But newly written data should be found at once."** The index doesn't know it yet. So each query does two things: search the index, and compare the **unindexed end of the log** completely. As long as this end stays small, that's quick. If the index builder falls behind, it grows, and all queries get slower. Remember this point, it'll come up again.

## 4. Deep dive 1: the giants

Now to the 0.5 percent. One namespace has five billion vectors. How do you find the ten closest?

:::slides
title: Look at almost nothing
frames:
  - title: Group
    text: "Similar vectors come into one cluster. Each cluster has a centre. Here you can see six centres and one question."
    viz:
      - {type: table, title: Distance from the question to the centre, cols: [Cluster, Distance], cells: [[Bicycles, "0.12"], [Motorbikes, "0.31"], [Trains, "0.55"], [Recipes, "0.91"], [Taxes, "0.94"], [Plants, "0.97"]]}
  - title: Only look inside the nearest
    text: "Bicycles and motorbikes. The other four clusters aren't even read. That's where nearly all of the saving comes from."
    viz:
      - {type: table, title: Distance from the question to the centre, cols: [Cluster, Distance], cells: [[Bicycles, "0.12"], [Motorbikes, "0.31"], [Trains, "0.55"], [Recipes, "0.91"], [Taxes, "0.94"], [Plants, "0.97"]], tones: {"0,0": found, "0,1": found, "1,0": found, "1,1": found, "2,0": dim, "2,1": dim, "3,0": dim, "3,1": dim, "4,0": dim, "4,1": dim, "5,0": dim, "5,1": dim}}
  - title: Compare roughly
    text: "Inside, there's a tiny version of each vector, with only one bit per number: positive or negative. Sixteen times less to read. It gives an estimate with a known margin of error."
    viz:
      - {type: table, title: Inside the clusters, cols: [Vector, Estimate], cells: [[Brake pads, "0.05 to 0.11"], [Chain oil, "0.09 to 0.15"], [Tyre pressure, "0.20 to 0.26"], [Helmet, "0.33 to 0.39"]], tones: {"0,1": active, "1,1": active, "2,1": dim, "3,1": dim}}
  - title: Check exactly
    text: "The first two overlap, so the estimate can't decide. Only for those are the exact vectors fetched from SSD. In practice that's less than one percent."
    viz:
      - {type: table, title: Checked, cols: [Vector, Exact], cells: [[Brake pads, "0.08"], [Chain oil, "0.10"]], tones: {"0,0": found, "0,1": found}}
:::

With billions, the centres themselves become too many, so they're grouped again. This makes a **tree** with around 100 children per node. With four levels, you have 100 million clusters.

Why this and not the famous graph HNSW? A graph jumps from neighbour to neighbour. In memory, that's splendid. On a slow medium each jump waits for the previous one, and 20 jumps to object storage would be two seconds. A tree needs **as many trips as it has levels**, two or three, and each fetches a lot at once.

turbopuffer has published how this comes together. With clusters alone, it calculates around **100 queries a second** for each machine, limited by the SSD. With one-bit vectors as well, the small versions fit in memory and the centres even in the processor's cache. The limit is then no longer the disk, and throughput rises by many times. The result according to them: 100 billion vectors in one index, over 1,000 queries a second, 200 ms in the 99th percentile.

:::note
kind: definition
title: Recall
text: |
  Of the ten truly closest, how many did you find? Nine means a **recall of 90 percent**. An approximate search always gives something up here. How many clusters you look into is the dial: more clusters, better recall, more work.
:::

## 5. Deep dive 2: filters

*"Similar documents, but only from 2026."* It sounds like an additional line. It's the most frequent reason that vector search disappoints in practice.

Assume that you search for the 40 closest, and **then** apply the filter. If only 10 percent of the documents are from 2026, about **four** remain. With 1 percent, often none. The customer sees an empty page, although there are 50 million fitting documents. And nobody gets an error message.

:::compare
title: Three ways to filter
tabs:
  - label: Afterwards
    text: |
      Search first, then remove what doesn't fit.

      **Good** if the filter lets nearly everything through.

      **Bad** with strict filters: too few results, or you have to search again and again with larger numbers.
  - label: Beforehand
    text: |
      First collect everything that fits, then compare all of it.

      **Good** with very strict filters. With 2,000 matches it's fast and even exact.

      **Bad** if 50 million fit.
  - label: Meanwhile
    text: |
      For each cluster, the index knows **which attributes occur in it and where**. When searching, it skips clusters without a match, and counts only fitting vectors.

      So it goes on until enough has been found that fits.

      **Best** in between. It costs an additional index and work when writing.
:::

A good system decides **for each query**. It estimates how many vectors fit. Few: beforehand. Nearly all: afterwards. Otherwise: meanwhile.

One filter is special: **permissions**. "Only what Ana's allowed to see" must never depend on an estimate or a cache that's out of date. And if a customer's data has to be kept separate anyway, a namespace of its own is better than a filter. A forgotten filter shows other people's data. A wrong namespace shows nothing.

:::quiz
questions:
  - q: "A shop filters by “in stock”. Usually that's 95 percent of the goods. After a delivery problem it's 3 percent. What happens with filtering afterwards?"
    options: ["Nothing, the filter's the same", "The search gets faster", "Many pages are nearly empty, although there are fitting goods", "The database reports an error"]
    answer: 3
    why: "The same query, the same code, and suddenly bad results. That's why the decision has to be made for each query, with current numbers."
  - q: "Why is a namespace for each end customer better than a filter on `customer_id`?"
    options: ["It searches less, and a mistake shows too little instead of someone else's data", "It's a newer technique", "Filters don't work with vectors", "It needs less storage"]
    answer: 1
    why: "Both at once: quicker and safer. The price is that you have to manage millions of namespaces, and that's precisely what our design is made for."
:::

## 6. Deep dive 3: when data keeps coming in

Clusters are calculated from the data as it was. Then the customer uploads two million documents on a new subject, and all of them land in the same three clusters. These get huge. Every query on the subject has to read them, and it gets slow.

You could rebuild the index every night. With five billion vectors, that costs a fortune, and by noon it's out of date again.

The research (the system is called **SPFresh**) suggests small repairs instead:

- If a cluster gets too large, **split it into two**.
- Look at the neighbours. Some vectors at the edge are now closer to another centre. Move only those.
- If a cluster gets too small through deletions, dissolve it.

So the index stays good, and the work depends on what's **changed** and not on how much there is.

Deleting is a chapter of its own. At first, a deleted vector's only marked. It still takes up room and reading time, until the cluster's written anew. If a customer deletes half their data, the search gets **no faster at first**. And when someone demands deletion under data protection law, you need to know when it's really gone from the last file. So give the clean-up a deadline, and measure whether it's met.

## 7. Many customers on one machine

Each search node holds thousands of namespaces. If one of them goes wild, the neighbours suffer. What helps:

- **Limits per namespace** for queries, writing and SSD space.
- **Two nodes** for each busy namespace. The second one's warm, and takes over in case of failure.
- **The giants get nodes of their own.** An index with five billion entries is spread over several machines, and a query asks all of them and merges the results.
- **Warm up in advance.** If somebody opens the app, the front end sends a "wake up" to the namespace. By the time they've typed something, it's warm. That's a call that costs nothing, and hides the cold start completely.

That last one is one of those ideas that interviewers like: a technical problem solved by a small change in the product.

## 8. The bad day

This story is made up, but it's happened in some form to almost everyone who runs vector search.

A large customer reads that there's a better embedding model. It has 1,024 numbers as well. On Tuesday they switch their import over. New documents are now encoded with model B. The queries too. The 400 million old documents are still from model A.

Nothing crashes. The numbers have the right format. But the two models have **different languages**: 0.3 in the fifth place means something else for each. When comparing a query from B with a document from A, the result is noise.

On Thursday, their support is overflowing: "Your assistant only knows what happened this week." Your dashboards are green. Latency's perfect.

:::think
prompt: |
  It's Thursday, 11 o'clock. The customer blames your database. How do you show within half an hour what's going on? How do they get out of it, without two weeks of poor search? And what would you build into the **product**, so that it never happens again?
answer: |
  **Showing it.** Take 100 real queries and compute the exact answer by brute force. If the index gives the same results as the exact calculation, the database is innocent: recall's fine, and the *vectors* are the problem. Then the crucial graph: hits by date of writing. Everything before Tuesday has vanished from the results. That makes the cause obvious to everyone.

  **Getting out.** Immediately: send the queries to **both** worlds. Encode the question once with A and once with B, search old documents with A and new ones with B, and merge the lists by rank. That's twice the cost, but good within an hour. Then calmly: create a new namespace, encode all 400 million again with B, write new documents to both, compare the quality with a fixed set of questions, switch over, and keep the old one for two weeks.

  **In the product.** The model's name becomes a **property of the namespace**. Whoever writes or queries has to state it, and a different one is rejected with a clear message. An error on Tuesday morning would have been unpleasant for ten minutes. In addition, a ready-made way of switching: "Create a copy with a new model, fill it, compare, swap over." If the right way's easier than the wrong one, people will take it.
:::

The lesson behind it: **approximate systems fail quietly.** A normal database either finds the row or doesn't. Here there's always a result, and it always looks plausible.

:::order
prompt: How do you check the quality of the search in operation?
items:
  - Set aside a small share of real queries, for example one in a thousand
  - Compute the exact answer for those by brute force in the background
  - Compare with what the index delivered
  - Report recall per namespace, not only on average
  - If it's too low, look into more clusters or repair the index
why: "Per namespace is the important word. An average of 95 percent may consist of 98 for most and 40 for one."
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"It has to answer in 10 milliseconds, for recommendations.\"", back: "Then object storage is out as a direct source, and so is a cold start. All the data in memory, on fixed nodes, with one-bit vectors and probably a graph. That's a different class at a different price. Offer it for a few namespaces, instead of making everything expensive for it."}
  - {front: "\"Customers want keywords and vectors.\"", back: "Nearly everyone wants that, sooner or later. A keyword index is also made of files that you can put into object storage, so it fits into the same design. Merge both lists by rank. Important: both have to come from the **same state** of the data, otherwise a document appears in one and not in the other."}
  - {front: "\"Instead of one vector per document, there are now 300.\"", back: "Some models produce one per word. Better quality, 300 times as many vectors. So use them only in the second stage: first find 1,000 candidates with one vector each, then compare these precisely with their many vectors. That keeps the large index small."}
  - {front: "\"The data has to stay in the customer's own cloud account.\"", back: "Now it pays that the truth is in object storage: the bucket belongs to them, and the search nodes run there too. You only send the control signals. It gets difficult with support, as you can't look inside any more. So good, anonymous measurements are needed from the start."}
  - {front: "\"Ten times as much writing.\"", back: "Then the index builder's the bottleneck. The unindexed end of the log grows, and with it every query's time. More builders, larger batches, and a **brake**: beyond a certain backlog, writing is slowed down. Better slow writing with an announcement than slow searching without one."}
:::

## 10. What does each level sound like?

:::compare
title: "\"Which index would you use?\""
tabs:
  - label: Senior
    text: |
      "HNSW, since it has very good recall with low latency. If memory gets tight, I'd use quantisation, and shard by customer."

      Solid, and a good beginning.
  - label: Staff
    text: |
      "It depends on where the data is. In memory, HNSW. But at 205 TB, I don't want to pay for memory, so clusters, because they need few and large reads. And 90 percent of the namespaces are so small that I'd build no index at all for them. I'd set the limit by measuring, probably somewhere around 100,000."

      The choice follows from storage and distribution. And "none" is a permissible answer.
  - label: Principal
    text: |
      "The index can be swapped, as it's always built from the log. What I can't swap later are the namespace as a unit, the format in object storage and the promise about consistency. I'd spend my time on those. And I'd like a figure for recall in the contract. Nobody else offers that, and it forces us to measure it."

      Separates decisions that can be changed from those that last for years.
:::

:::quiz
questions:
  - q: "Why are clusters a better fit for object storage than a graph?"
    options: ["They're more exact", "They need no centres", "They need few large reads instead of many small ones in a row", "Graphs can't be saved"]
    answer: 3
    why: "Every trip takes tens of milliseconds, whether you fetch 4 KB or 4 MB. So count the trips."
  - q: "What do you do with a namespace of 5,000 vectors?"
    options: ["Compare all of them, without an index", "Build a four-level tree", "Give it its own machine", "Refuse it"]
    answer: 1
    why: "10 MB is read and compared in milliseconds, and the result is even exact."
  - q: "Recall is 97 percent, but the results are nonsense. What's the most likely reason?"
    options: ["The SSD is broken", "Too few clusters were searched", "The network is slow", "The vectors themselves don't match, for example from two different models"]
    answer: 4
    why: "Recall only compares with the exact search on the same vectors. If these are wrong, both find the same nonsense."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I ask about the **distribution** of sizes, and not only about the total?
- Did I state a price per month for memory, SSD and object storage?
- Can I explain in two sentences why it finds something without looking at everything?
- What happens with a filter that only lets 1 percent through?
- How do I find out that the search is getting worse?
- What did I say about switching to a new embedding model?

:::video
youtube_id: pqoRNwNaxfs
title: "turbopuffer: Object Storage-native Database for Search (Simon Eskildsen)"
channel: CMU Database Group
minutes: 69
why: "The same design from someone who's built it. Watch how they calculate before each decision."
:::
