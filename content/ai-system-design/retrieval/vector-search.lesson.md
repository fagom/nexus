---
title: Vector search
level: intermediate
minutes: 13
summary: How to find the nearest meaning among millions in a few milliseconds, and how to choose where to store it all.
outcomes:
  - Explain why approximate search is good enough
  - Describe how an HNSW index finds its way
  - Choose between your existing database and a special one
key_points:
  - Search by meaning finds the stored vectors that are closest to the question's vector.
  - An index looks at a tiny part and still finds nearly everything. You choose how nearly.
  - Up to a few million vectors, the database you already have is usually enough.
  - Changing the embedding model means embedding everything again. Plan for it.
references:
  - {kind: article, title: Hierarchical Navigable Small Worlds, url: "https://www.pinecone.io/learn/series/faiss/hnsw/", source: Pinecone, minutes: 25, why: "The most common index explained with many drawings."}
  - {kind: code, title: pgvector, url: "https://github.com/pgvector/pgvector", source: GitHub, minutes: 15, why: "Vector search inside Postgres. The README is a complete practical guide."}
  - {kind: article, title: The Illustrated Word2vec, url: "https://jalammar.github.io/illustrated-word2vec/", source: Jay Alammar, minutes: 25, why: "If “closest in meaning” still feels like magic, start here."}
interview:
  - q: When would you use pgvector, and when a dedicated vector database?
    level: intermediate
    a: I start with the database that already holds the data. Vectors, metadata, permissions and transactions stay together, there is no second system to keep in sync, and a few million vectors are no problem. I'd move when I measure a reason. Tens or hundreds of millions of vectors, a very high write rate, heavy filtering at low latency, or an index that pushes the ordinary workload out of memory.
  - q: Your vector search is fast, but with a filter for one customer it returns too few results. Why?
    level: advanced
    a: The index looked for the nearest neighbours first and applied the filter afterwards. If only one percent of the data belongs to that customer, most of the candidates are thrown away. I can let the index keep searching until enough matches are found, use a database that filters while it walks through the index, or partition the data by customer. For a small customer, comparing with all their vectors exactly is often fastest.
deeper: [rag/vector-search, llm-platform/vector-db-at-scale]
---
You have 200,000 passages, each turned into a list of a thousand numbers. Now a question comes in, and it's turned into a thousand numbers as well. Which passages are closest?

You could compare it with every one of them. For 200,000 that takes a fraction of a second. For 200 million, with a hundred questions a second, it doesn't work any more. So you need a shortcut, and there's a lovely one.

## What “close” means

From the lesson on embeddings you know the picture: a map of meanings, with many more directions than two. Similar things lie in a similar direction. The usual measure looks at the **angle** between two vectors. If they point the same way, they're about the same thing.

You don't have to calculate anything yourself. But there are two rules:

- Question and passages must come from the **same embedding model**. Two models draw two different maps, and a position on one means nothing on the other.
- The number that comes out is good for **ranking**. It isn't a percentage. "0.82" doesn't mean "82% right", and the limit for "good enough" is different for each model.

## The shortcut: a web of neighbours

How do you find a house in a foreign city without a map of every street? You take the motorway to the right region, then a main road, then you ask in the neighbourhood.

The most popular index, **HNSW**, does just that. It connects each passage with some of its neighbours, and puts a few thinned-out layers on top, for long jumps.

:::slides
title: How the search finds its way
nodes:
  a: service 0,0 Start | top layer
  b: service 5,0 Region “cycling”
  c: service 5,2.4 “Brakes” | middle layer
  d: service 9,2.4 “Brake noise”
  e: doc 9,4.8 “Squeaking when wet” | all passages
  q: user 13,4.8 Question
frames:
  - title: At the top, big jumps
    text: Only a few points are here, far apart. The search looks which of the neighbours is closest to the question, and jumps there.
    links: ["a ~> b: closer"]
  - title: One layer down, smaller steps
    text: There are more points here. Again it always moves to the neighbour that's closest to the question.
    links: ["b ~> c: down", "c ~> d: closer"]
  - title: At the bottom, all of them
    text: Here every passage is present. After a few steps none of the neighbours is any closer. That's the result.
    links: ["d ~> e: down", "e ~> q: found"]
  - title: Only a few hundred comparisons
    text: Out of millions of passages, the search has looked at a few hundred. That's why it takes milliseconds.
    links: ["a -> b", "b -> c", "c -> d", "d -> e"]
:::

The price: it might **miss** something. Perhaps the very best passage lies behind a corner where the search never went. So it's called *approximate* search. You can turn a knob to look at more candidates. That finds more and takes longer.

How much it misses is called **recall**. If the search finds 97 of the 100 truly nearest, recall is 97%. This is usually enough, since the passage in third place is often as good as the one in second. And you can measure it: take a hundred questions, compare with everything exactly, and see what the index missed.

:::quiz
questions:
  - q: "Your index has a recall of 95%. What does it mean?"
    options: ["It finds 95 of 100 passages that an exact comparison would have found", "95% of the answers are correct", "95% of users are satisfied", "5% of the data is missing"]
    answer: 1
    why: "It measures the shortcut against the exact search. Whether those passages answer the question is another matter."
  - q: "You switch to a better embedding model. What do you have to do?"
    options: ["Only the questions use the new model", "Rebuild the index from the old vectors", "Embed all passages again with the new model", "Nothing"]
    answer: 3
    why: "Old and new vectors live on different maps. Build the new index next to the old one, compare them, and then switch."
:::

## Where to store it

There are dozens of vector databases, and the choice causes heated debates. For most projects the answer is dull.

:::compare
title: Three places
tabs:
  - label: In your database
    text: |
      Postgres with pgvector, or the vector functions in the database that you have.

      **Pros:** text, vectors, dates and permissions are together. One backup, one transaction, one thing to look after.

      **Enough for** up to several million vectors on an ordinary machine. That's most companies.
  - label: In your search engine
    text: |
      Elasticsearch, OpenSearch and relatives can do keywords *and* vectors.

      **Pros:** you'll want both, as the next lesson shows.

      **Good if** you already run one.
  - label: In a special database
    text: |
      Built only for this.

      **Pros:** hundreds of millions of vectors, many writes, quick filters.

      **Price:** a second system that must be kept in sync with the first. When a document is deleted here, it has to disappear there too.
:::

Do the sum before you decide. A vector with 1,000 numbers of 4 bytes needs 4 kilobytes. A million of them is **4 gigabytes**, plus the web of neighbours. That fits into the memory of a small server.

:::bars
title: Memory for the vectors alone
unit: GB
caption: "1,000 numbers of 4 bytes for each vector. Storing them with less precision cuts this to a quarter or less, at a small loss."
items:
  - {label: "1 million passages", value: 4}
  - {label: "10 million", value: 40}
  - {label: "100 million", value: 400}
:::

## Filters are the hard part

In real life nobody asks only "what is similar?", but "what is similar **and** belongs to this customer **and** is valid today?" This is where many systems stumble.

If the index first collects the hundred nearest and *then* throws away everything that isn't allowed, perhaps two are left, or none. The right passage was number 240. So check how your database handles filters: afterwards, or on the way. Test it with your smallest customer, because that's where it shows.

:::sort
prompt: Can vector search do this well?
buckets: [Good at it, Bad at it]
items:
  - {text: "“My brakes squeak” finds “noise when stopping”", into: Good at it, why: "Same meaning, different words."}
  - {text: "Find order BX-2281", into: Bad at it, why: "A code has no meaning. Keyword search finds it at once."}
  - {text: "Find documents that do *not* mention brakes", into: Bad at it, why: "“Not brakes” lies right next to “brakes” on the map."}
  - {text: "A question in Spanish finds an English passage", into: Good at it, why: "With an embedding model for several languages, both lie in the same place."}
:::

:::note
kind: insight
title: It always finds something
text: "A keyword search can return nothing. A vector search never does. There's always a nearest neighbour, even if it's far away. If someone asks Kite's assistant about tax law, it will still get five passages about bicycles. So the model must be allowed to say “that's not in here”."
:::

:::think
prompt: |
  You have 3 million passages from 4,000 business customers. Each question may only search the data of one customer. How would you store it?
answer: |
  First look at the sizes. On average it's 750 passages for each customer, probably with a few giants that have 200,000. For 750 vectors you need no index at all: filter by customer with an ordinary index, compare with all of them exactly, and you're done in a millisecond with a recall of 100%. For the giants, a vector index of their own is worthwhile. All of this works in Postgres, with the table partitioned by customer or with separate indexes for the large ones. As a bonus, the separation of customers is a hard condition of the query, and not a filter applied afterwards that somebody might forget.
:::
