## 1
### Finding a sentence in a library

You remember reading a recipe that used **kokum and coconut.** It is somewhere among a hundred million pages that your company has stored. How do you find it?

### The way that cannot work

```python
for doc in all_documents:
    if "kokum" in doc.text and "coconut" in doc.text:
        results.append(doc)
```

It is correct. It reads **every document, for every search.** A hundred million pages of 10 KB is a terabyte, and reading a terabyte takes many minutes. We want the answer in **200 milliseconds**, and there are thousands of other people searching.

`WHERE text LIKE '%kokum%'` in a database is the same loop in different clothes. An ordinary index is sorted by how a value *begins*, so it cannot help with a word in the middle.

### Turn it inside out

Open the back of any cookbook. There is a list:

```
coconut ........ 12, 44, 87, 102, 230
kokum .......... 44, 230, 318
turmeric ....... 3, 12, 44, 90, ...
```

*Kokum: see pages 44, 230 and 318.* Somebody read the whole book once, so that no reader ever has to. **That is the data structure behind essentially every search engine**, and it is called an **inverted index.**

"Inverted" because the natural direction of the data is *document → the words in it*, and this stores the opposite: **word → the documents that contain it.** The list for one word is called its **posting list.**

### Build one

Three tiny documents:

```
doc 1   Goan fish curry with kokum
doc 2   Coconut chutney for dosa
doc 3   Sol kadhi: kokum and coconut milk
```

Split each into words and file the document id under each word:

```
coconut  →  [2, 3]
curry    →  [1]
dosa     →  [2]
fish     →  [1]
kokum    →  [1, 3]
milk     →  [3]
...
```

```python
index = defaultdict(list)

def add(doc_id, text):
    for term in set(tokenise(text)):
        index[term].append(doc_id)
```

### Now search

`kokum coconut`. **Look up each word and intersect the two lists.**

```
kokum    →  [1,    3]
coconut  →  [   2, 3]
              ─────
both     →  [3]          Sol kadhi
```

Two lookups and a comparison. **We never touched documents 1 or 2's text**, and we would not have touched the other hundred million either.

Posting lists are kept **sorted by document id**, which makes the intersection a single pass with two fingers, like the merge in merge sort:

```python
def intersect(a, b):
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            out.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    return out
```

A useful optimisation falls out: **start with the rarest word.** `kokum` appears in 40,000 documents and `with` in 90 million. Beginning from the short list means almost all of the long one can be skipped.

### What goes into "split into words"

The `tokenise` call hides decisions that determine whether search feels good. The same processing is applied to documents when indexing and to the query when searching:

| Step | Example | So that |
|---|---|---|
| Lowercase | `Kokum` → `kokum` | Case does not matter |
| Strip punctuation | `kadhi:` → `kadhi` | |
| **Stemming** | `curries` → `curry` | Singular finds plural |
| Normalise accents | `café` → `cafe` | |
| Synonyms | `brinjal` ↔ `eggplant` | Both communities find the dish |

### What else a posting stores

Real postings carry more than an id, because later steps need it:

```
kokum → [ (doc 1, count 1, positions [4]),
          (doc 3, count 1, positions [2]) ]
```

**The count** is used for ranking, in step 4. **The positions** make phrase search possible: `"coconut milk"` matches only where *milk* is at the position after *coconut.*

Compressed well, an index like this is often **a fraction of the size of the text.** Since ids are sorted, one stores the gaps between them, which are small numbers and take few bits.

### Building it at scale: segments

A last piece, which the diagram's label mentions. New documents arrive constantly, and inserting into the middle of huge compressed lists is painful. So the indexer **builds a small, complete, immutable index for each batch of new documents**, called a **segment**, and background jobs **merge** small segments into larger ones. A search consults all current segments.

It is the same idea as the LSM tree in the key-value store lesson. Lucene, underneath Elasticsearch, works this way.

### Reading the diagram

Two boxes: **documents**, and an **indexer** marked *segments · merges.* All the work on this side happens before anybody searches. That is the bargain of the whole system: **pay at write time, so that reads are cheap.**

### What an interviewer will push on

*"How does full-text search work?"* An inverted index: each term maps to a sorted posting list of documents containing it, with frequencies and positions. A query intersects or merges the lists for its terms. Mention that text is normalised the same way at index and query time, and that new data is added as immutable segments that are merged later.

> **New words**
> - **Inverted index:** a mapping from each term to the documents that contain it.
> - **Posting list:** the list of documents, and associated details, for one term.
> - **Segment:** an immutable, self-contained portion of a search index.
> - **Stemming:** reducing words to a common base form.

### Check yourself

**1. `apple → [2, 5, 9, 14]` and `pie → [5, 7, 14, 20]`. Which documents match "apple pie", if both words are required?**
5 and 14.

**2. Why must the query be tokenised and stemmed in the same way as the documents?**
Lookups are by exact term. If documents were indexed under `curry` and the query searched for `curries`, nothing would match.

## 2
### It does not fit on one machine

The index for a hundred million recipes fits on a good server. Now the company does well, and we have **20 billion documents.** The index is **40 terabytes** and wants to be mostly in memory. We need a few hundred machines, and a decision about how to divide the index among them.

There are two natural ways to cut it, and the choice is a classic interview fork.

### Option A: split by word

Give each machine some of the words.

```
machine 1   a – f   coconut → [all 4 billion docs with coconut]
machine 2   g – m   kokum   → [all 30 million docs with kokum]
machine 3   n – z   turmeric → [...]
```

It sounds efficient: a query for one word goes to one machine. Walk through `kokum coconut`, though.

- `kokum` is on machine 2 and `coconut` is on machine 1
- To intersect them, **one machine must send its posting list to the other, over the network, during the query**
- The list for `coconut` has 4 billion entries. **That is gigabytes, for one search**

And there is a second problem: **words are wildly unequal.** Whichever machine owns `recipe` has an enormous list and receives a large share of all queries, while the owner of `zedoary` sleeps.

### Option B: split by document

Give each machine **some of the documents, and a complete little index of just those.**

```
shard 1    docs 1 … 100M          kokum → [...]   coconut → [...]
shard 2    docs 100M … 200M       kokum → [...]   coconut → [...]
   ...
shard 200  docs 19.9B … 20B       kokum → [...]   coconut → [...]
```

Every shard knows about `kokum`, **for its own documents.** Now walk through the same query:

- Send `kokum coconut` to all 200 shards
- **Each intersects its own two lists, locally.** A document is entirely on one shard, so no list ever needs to leave
- Each returns **its best 10 results**: a few hundred bytes
- Combine the 2,000 candidates and keep the best 10

### Side by side

| | By word | **By document** |
|---|---|---|
| Machines touched by a query | Few | **All of them** |
| Data moved per query | **Posting lists. Gigabytes** | **Top 10 from each. Kilobytes** |
| Balance | Terrible: common words | **Good**, if documents are spread by hash |
| Adding a document | Touches many machines, one per word in it | **Touches one** |
| One machine down | **Some words are unsearchable** | **1/200 of documents are missing.** Search still works |

**Document partitioning wins**, and it is what web search engines and Elasticsearch do. The price is in the first row: **every query goes to every shard.** Remember that. It will cause the problem in steps 6 to 8.

### How documents are assigned

By a hash of the document id, so that each shard gets a random, representative slice.

```python
def shard_for(doc_id: str, n: int) -> int:
    return stable_hash(doc_id) % n
```

"Representative" matters. If we sharded by date, one shard would hold all of this week's documents, which are what people search for, and it would do most of the useful work. Random placement means that **each shard is a miniature of the whole collection**, and, conveniently, that word statistics measured within a shard approximate the global ones.

(Where there is a natural tenant, such as searching within one company's documents in a workplace product, sharding by tenant is better: a query then touches one shard. That is worth offering when the product allows it.)

### How many shards?

Enough that one shard's index fits comfortably on a machine **and can be searched within the latency budget.** If a shard of 100 million documents answers in 30 ms, 200 shards cover 20 billion. More shards make each one faster and make the fan-out wider.

### Replicate each shard

Sharding divides the data. **Replication is a separate decision, for two different reasons**:

- **Failures.** With 200 machines, one is broken fairly often. Three replicas of each shard, and nothing is missing from results
- **Throughput.** At 10,000 searches a second, and every search visiting every shard, **each shard receives all 10,000.** If a machine can do 2,000, that shard needs five replicas. The broker picks one per query

So the fleet is a grid: **shards across, for data size. Replicas down, for traffic and safety.**

```
              shard 1   shard 2   ...   shard 200
replica a       ■         ■               ■
replica b       ■         ■               ■
replica c       ■         ■               ■
```

One query uses **one machine from each column.** 600 machines here.

### Reading the diagram

New boxes after the indexer: **shard 1, replicated**, **shard 2** and **shard 3 … 200.** Picture the grid behind them. Then index one new recipe and count how many columns are touched, and search for it and count again. The answers are one and two hundred.

### What an interviewer will push on

*"Would you shard the index by term or by document?"* By document. Each shard can evaluate a whole query locally and return only its top results, load is even and a failure loses a small share of documents. By term, multi-word queries need huge posting lists moved between machines and common terms create hot spots.

> **New words**
> - **Document partitioning:** splitting a search index so that each shard holds a complete index of a subset of documents.
> - **Term partitioning:** splitting a search index so that each shard holds the full posting lists for a subset of terms.

### Check yourself

**1. An index has 50 shards with 3 replicas each. How many machines serve a single query?**
50: one replica of each shard.

**2. Traffic doubles and the number of documents stays the same. Do you add shards or replicas?**
Replicas. Every query visits every shard regardless, so more shards would not reduce the number of queries each shard receives.

## 3
### Two hundred answers into one

A person in Margao types **kokum curry** and presses Enter. The index is in 200 pieces. Somebody has to ask all of them and produce one page of results. That somebody is the **broker.**

### Scatter

The broker takes the query, processes the text the same way the indexer did and **sends it to one replica of every shard, all at once.**

```
                         ┌──▶ shard 1     top 10
                         ├──▶ shard 2     top 10
"kokum curry" ──▶ broker ┼──▶ shard 3     top 10
                         ├──▶   ...
                         └──▶ shard 200   top 10
```

"All at once" matters. Asking them one after another would take 200 × 30 ms, six seconds. **In parallel, the wait is that of the slowest one**, ideally about 30 ms.

### Each shard does a whole search

In parallel, every shard does the same small job over its own hundred million documents:

1. Look up `kokum` and `curry` in its index
2. Find the documents that match
3. **Give each a score** for how well it matches
4. **Return the best 10**, as `(doc_id, score)`

It returns ten pairs, even if it found 80,000 matches. That is what keeps the network traffic tiny.

### Gather

The broker now has 200 short lists, each sorted. It merges them and keeps the best ten overall.

```python
import asyncio, heapq

async def search(query, k=10):
    terms = analyse(query)
    partials = await asyncio.gather(*[
        shard.pick_replica().search(terms, k)
        for shard in shards
    ])
    best = heapq.nlargest(
        k,
        (hit for hits in partials for hit in hits),
        key=lambda hit: hit.score,
    )
    return await fetch_snippets(best)
```

That is essentially the whole broker. This pattern, **send to all, combine the replies**, is called **scatter-gather.**

### Is it correct?

A good question to ask yourself before the interviewer does. **If each shard only returns its top 10, could we miss one of the true top 10?**

No. Suppose a document is among the best 10 of all 20 billion. It lives on exactly one shard. **On that shard, there cannot be 10 documents better than it**, or it would not be in the global top 10. So it is in that shard's top 10, and it reaches the broker. **Top k from each shard is always enough to compute the top k overall.**

One condition is hiding in that argument: **the scores from different shards must be comparable.** Scoring uses statistics such as how rare a word is, and if each shard computes rarity from its own documents, the numbers differ slightly. With random sharding and large shards they are close. Systems that need exactness share global statistics with the shards.

### Where pagination bites

Now the person clicks to **page 500.** Results 4,991 to 5,000.

By the argument above, to know the global top 5,000, **we need the top 5,000 from every shard**: 200 × 5,000 = **a million hits shipped to the broker and sorted, to display ten.** Deep pages get linearly more expensive for every shard.

That is why search products cap how far you can page, and why APIs offer a **cursor**, *give me results after this score and id*, in place of an offset. It is a nice piece of reasoning to volunteer.

### Only then, fetch the text

Notice the last line of the code. Throughout the search, only ids and scores moved around. **Titles and snippets are fetched at the end, for the ten winners**, from a document store. There is no point in generating a highlighted snippet for 2,000 candidates when 1,990 will be discarded.

This ordering, **decide with small data, hydrate the few survivors**, is the same as in the news feed lesson.

### A budget

It is useful to be able to lay the 200 ms out:

| Stage | Time |
|---|---:|
| Parse the query, spell check | 10 ms |
| **Scatter to shards and wait** | **60 ms** |
| Merge | 5 ms |
| Re-rank the best few hundred, step 4 | 50 ms |
| Fetch snippets for 10 | 25 ms |
| Network and margin | 50 ms |
| **Total** | **200 ms** |

The largest and least predictable line is the second, because it is a wait for the slowest of 200 machines. Hold that thought for step 6.

### Reading the diagram

New boxes: a **query** and a **broker** marked *scatter · gather*, with an arrow from the broker to each shard. Trace the search from Margao outwards and back, and say what is on the arrows in each direction: a few words going out, ten pairs of numbers coming back.

### What an interviewer will push on

*"Walk me through what happens when a user searches."* A broker sends the query to one replica of each shard in parallel, each returns its local top k with scores, the broker merges them into the global top k and fetches snippets only for those. Mention that deep pagination is expensive in this model.

> **New words**
> - **Broker (query coordinator):** the service that distributes a query to shards and combines their results.
> - **Scatter-gather:** sending a request to many nodes in parallel and merging their responses.

### Check yourself

**1. Why is it enough for each shard to return only its own top 10 when we want the global top 10?**
Any document in the global top 10 can have at most nine better documents anywhere, so it must be in the top 10 of its own shard.

**2. Why is page 1,000 of the results much more expensive than page 1?**
To know which results are globally at that position, every shard must return all its results up to that depth, and the broker must merge them.

## 4
### Eighty thousand matches. Which ten?

`kokum curry` matches 80,000 documents. **A search engine that returned them in the order they were indexed would be useless.** Finding matches was the easy half. This step is deciding what goes at the top.

### Build the scoring from common sense

You can derive the classic formula by asking three questions about three documents.

**1. How often does the word appear?**

> Page A is a kokum curry recipe and says *kokum* nine times. Page B is a travel diary that mentions kokum once, in passing.

A is more likely to be about kokum. **More occurrences, higher score.** This is **term frequency.** With diminishing returns: ninety occurrences is not ten times better than nine, and is probably spam.

**2. How rare is the word?**

> The query is `kokum with`. Page C contains *with* 40 times. Page D contains *kokum* twice.

D is obviously the better result. *With* appears in almost every document and tells you nothing. *Kokum* appears in very few. **A rare word is worth much more than a common one.** This is **inverse document frequency.**

**3. How long is the document?**

> Page E is a 150-word recipe that says *kokum* three times. Page F is a 40,000-word cookbook that says it three times.

Three mentions in a short page is a strong signal and in a huge one is noise. **Normalise by length.**

Put those three together, with sensible curves, and you have **BM25**, the standard scoring function for decades and the default in Lucene and Elasticsearch:

```python
def bm25(term, doc, k1=1.2, b=0.75):
    tf = doc.count(term)
    idf = math.log(1 + (N - df[term] + 0.5) / (df[term] + 0.5))
    length = 1 - b + b * doc.length / avg_length
    return idf * tf * (k1 + 1) / (tf + k1 * length)

def score(query_terms, doc):
    return sum(bm25(t, doc) for t in query_terms)
```

Nobody expects the formula from memory. **Being able to say what its three ingredients are and why each is there is what counts.**

### What text matching cannot know

Now two pages both score very well for `kokum curry`. One is a food writer's recipe that thousands of sites link to and people cook from. The other was generated this morning by a spam farm, **and says "kokum curry" in every second sentence, because its author has read the paragraph above.**

The words cannot separate them. Other signals can:

- How many other pages link to it
- How old it is, and when it was updated
- **Whether people who click it come straight back to the results**
- The searcher's language and location
- Whether the query's meaning matches even where its words do not: *sour coconut drink* → sol kadhi

A machine-learned model can combine hundreds of these, and do it very well. **It is also expensive: perhaps a millisecond per document.**

### So rank twice

Count what that cost means. 80,000 matches × 1 ms = **80 seconds** for one search. Impossible. And the alternative of ranking everything with BM25 alone gives mediocre results.

The resolution is a **two-stage funnel**:

```
20 billion documents
        │   inverted index
        ▼
    80,000 matches
        │   stage 1: BM25, inside each shard.  microseconds each
        ▼
       500 candidates
        │   stage 2: learned model.            ~0.1–1 ms each,
        ▼                                       batched
        10 results
```

- **Stage 1 is cheap and runs on everything.** Its job is recall: *do not lose the good ones*
- **Stage 2 is expensive and runs on a few hundred.** Its job is precision: *put the best one first*

The important property of stage 1 is modest. **It does not have to get the order right.** It only has to get the right document into the top 500.

This shape, a cheap broad pass followed by an expensive narrow one, appears in recommendations, ads, ride dispatch by ETA and retrieval for language models. It is one of the most reusable patterns in system design.

### Where each stage runs

- **Stage 1 runs in the shards**, next to the posting lists, in parallel
- **Stage 2 runs after the gather**, on the merged candidates, in a separate **re-ranker** service, since it needs models, features and often GPUs

### How do you know it is better?

A short answer to have ready, since "improve the ranking" invites it. **Offline**, against a set of queries for which people have judged the results, with a metric such as NDCG, which rewards putting good results high. **Online**, with an A/B test on real traffic, watching whether people find what they came for. And keep a set of queries that must never regress.

### Reading the diagram

A new box hanging off the broker: **re-ranker.** Note that it comes **after** the shards have answered, and receives hundreds of candidates and not millions. Trace `kokum curry` from 20 billion to 10, naming the box that performs each reduction.

### What an interviewer will push on

*"How do you rank the results?"* Two stages. BM25 inside each shard, which weighs term frequency, term rarity and document length, selects a few hundred candidates cheaply. A learned model with richer features re-ranks those. Explain that the split exists because the good model is too expensive to run on every match.

> **New words**
> - **TF / IDF:** term frequency, how often a word occurs in a document / inverse document frequency, how rare the word is across documents.
> - **BM25:** a standard relevance scoring function combining term frequency, term rarity and document length.
> - **Re-ranking:** reordering a small set of candidates with a more expensive model.

### Check yourself

**1. In the query "the zedoary", which word should contribute more to a document's score, and why?**
`zedoary`. It is rare, so its presence says much more about the document. `the` is in nearly all documents.

**2. Why not run the machine-learned ranking model on every matching document?**
A query can match tens of thousands or millions of documents, and the model costs too much per document to finish within the latency budget.

## 5
### Everyone searches for the same things

Look at an hour of real search logs for a recipe site:

```
  1.  chicken biryani          48,211 searches
  2.  paneer butter masala     31,904
  3.  dosa batter              22,580
  ...
  1,000.  kokum curry             412
  ...
  900,000.  aunty leelas prawn balchao no vinegar   1
```

The shape is always like this. **A few thousand queries make up a large share of all traffic, and then there is an immensely long tail of queries asked once.**

And right now, every one of those 48,211 searches for `chicken biryani` goes to 200 shards, intersects the same posting lists, computes the same scores, runs the same model on the same 500 candidates **and arrives at the same ten results.**

### A result cache

So remember the answer. In front of the broker, a cache keyed by the query:

```python
async def search(raw_query, page=1):
    key = f"{normalise(raw_query)}|{locale}|{page}"

    hit = cache.get(key)
    if hit is not None:
        return hit                      # ~1 ms

    results = await full_search(raw_query, page)  # ~150 ms
    cache.set(key, results, ttl=300)
    return results
```

For a popular query, **150 ms and 200 machines become 1 ms and one lookup.**

### What it buys

Suppose a third of all queries hit the cache, which is a conservative figure for many products:

| | Without | With |
|---|---:|---:|
| Searches a second | 10,000 | 10,000 |
| Reach the shards | 10,000 | **6,700** |
| Sub-queries to shards, × 200 | 2,000,000 | **1,340,000** |

Every hit removes **two hundred** sub-queries, which is why caching is unusually valuable in front of a fan-out.

### The key is where hit rates are won or lost

These should all be one cache entry:

```
"Chicken Biryani"   "chicken biryani "   "chicken  biryani"
```

So normalise before building the key. And include **everything that changes the answer**, and nothing that does not: the language or locale, the page number and any filters, **but not the user's id or a tracking parameter**, or every user gets a private cache that never hits.

That is also the tension with personalisation. **If results are different for every person, they cannot be shared.** The usual compromise: cache the expensive, common part, the candidate set, and apply a light personal re-ordering afterwards.

### Staleness

A cached answer is an old answer. How old may it be?

- For `chicken biryani`, **an hour is fine**
- For `election results` on counting day, **a minute is too long**

So the TTL can depend on the query: short for queries that are trending or that the engine classifies as news-like, long for evergreen ones. And results must be **filtered on the way out for deletions**: if a page has been taken down for legal reasons, it cannot keep appearing for five more minutes from a cache. A small blocklist checked on every response handles that, as in the typeahead lesson.

### When a popular entry expires

The usual hazard. `chicken biryani` expires at 8:30 pm, when it is being searched **40 times a second.** In the 150 ms that it takes to recompute, six requests arrive, all miss and all fan out to 200 shards. For the very hottest queries at peak it is much worse.

The same two fixes as in earlier lessons: **single-flight**, where the first miss computes and the others wait for its answer, and **refreshing popular keys shortly before they expire.**

### A second cache, lower down

The long tail will never hit a result cache: nobody else is looking for Aunty Leela's balchao. **But the words in it are common.** `prawn`, `vinegar` and `no` appear in millions of queries.

So each shard also caches **posting lists for frequently used terms** in memory, decompressed and ready. A query that has never been asked before still finds most of its ingredients warm.

| Cache | Keyed by | Lives | Helps |
|---|---|---|---|
| **Result cache** | The whole query | In front of the broker | **Popular queries.** Skips everything |
| **Posting list cache** | One term | In each shard | **All queries**, including ones never seen before |

### Reading the diagram

A new box: **result cache**, with an arrow straight from the query. There are now two paths from the person to an answer, a very short one and a very long one. Send `chicken biryani` and the balchao query through, and say which path each takes and how many machines it wakes up.

### What an interviewer will push on

*"How would you reduce the cost of serving search?"* A result cache for popular queries, keyed on the normalised query and locale, which saves a full fan-out per hit, plus a per-shard cache of hot posting lists for the long tail. Then cover freshness, takedowns and stampedes on expiry.

> **New words**
> - **Long tail:** the large number of distinct queries that are each asked very rarely.
> - **Single-flight:** ensuring only one computation runs for a given key while other requesters wait for its result.

### Check yourself

**1. Why is a cache hit particularly valuable in a system with 200 shards?**
It avoids the entire fan-out, so one hit removes 200 sub-queries as well as the ranking work.

**2. A query has never been searched before. Can caching still make it faster?**
Yes, through the posting list cache. Its individual terms have probably appeared in many earlier queries.

## 6
### Fast on average, slow in practice

The search engine is running. Each shard is fast: **99 times out of 100, it answers in 30 ms.** One time in a hundred it takes **1 second**, because of a garbage collection pause, a segment merge, a noisy neighbour on the machine or a disk hiccup.

One in a hundred sounds excellent. Now look at what users experience. **Search is slow for more than 80% of them.**

### Why

A query is not finished when a shard answers. **It is finished when all 200 have answered.** It is as slow as the slowest.

So ask: for a query to be fast, what must be true? **All 200 shards must have a good moment at the same time.**

- One shard is fast with probability 0.99
- Two shards are both fast with probability 0.99 × 0.99
- All 200 are fast with probability **0.99²⁰⁰ ≈ 0.13**

**Only 13% of searches avoid a slow shard. The other 87% take a second.**

It is like leaving for a trip with friends. If each friend is on time 99% of the time, a trip with one friend leaves on time. **A trip with two hundred friends essentially never does.**

This is **tail latency amplification**, and it is the central performance fact of any system that fans out. A rare event per machine becomes a common event per request.

### What it implies

The usual instinct, make the average shard faster, **does nothing.** Cut the normal case from 30 ms to 15 and the query still takes a second whenever any shard hiccups. **The thing to attack is the tail**, and there are two tools.

### Tool 1: a deadline

The broker decides in advance how long it is prepared to wait, say **150 ms**, and **answers with whatever has arrived by then.**

```python
async def scatter(terms, deadline=0.15):
    tasks = [asyncio.create_task(s.search(terms)) for s in shards]
    done, late = await asyncio.wait(tasks, timeout=deadline)

    for t in late:
        t.cancel()                      # stop waiting for them

    if len(late) > 0:
        metrics.incr("search.partial", missing=len(late))
    return merge(t.result() for t in done if not t.exception())
```

Think about what is lost when two shards of 200 are left out. **One percent of the documents were not considered for this query.** The odds that the best result was among them are small, and for `kokum curry` there are a thousand good answers anyway.

So the trade is: **a result set that is very slightly incomplete, in 150 ms, against a perfect one in a second.** For web or product search, the first is obviously better. That is what the step means by *a partial answer beats a late one.*

It is a product judgement, and it has limits. For a search over legal evidence, or a user's search of their own email for a specific message, **a silently missing result may be unacceptable.** Say which kind of search you are designing.

### Tool 2: hedging

The second tool keeps completeness. **If a shard has not answered quickly, ask another replica of it the same question.** It is developed in step 8.

### How new documents become searchable

The callout asks for one more thing to be mentioned, and it fits here because it is also a source of those slow moments.

A recipe is published at 10:00:00. **When can it be found?** Recall from step 1 that the index is made of immutable segments:

1. **10:00:00** The document is added to an in-memory buffer on its shard
2. **10:00:01** The buffer is **refreshed**: written out as a new small segment and opened for searching. **It is now findable.** Elasticsearch does this every second by default, and calls the result *near real-time*
3. Over the following hours, **background merges** combine small segments into large ones

```
10:00:01   [ big ] [ big ] [ medium ] [ tiny ← new recipe ]
14:00:00   [ big ] [ big ] [ medium + tiny, merged ]
```

And an **edit or delete** does not modify a segment. The old version is marked deleted in a bitmap, the new version goes into a new segment and **the merge later drops the old one.**

The connection to this step: **a large merge competes with queries for disk and CPU**, and is one of the classic causes of a shard having a bad second. So merges are throttled, and scheduled with an eye on query latency.

### Reading the diagram

No new boxes. Look at the fan of arrows from the broker to the shards and **make one of them red**, slow by a second. What is the user's latency? Now add a 150 ms deadline and answer again. Then make a *different* arrow red on every query, which is what really happens.

### What an interviewer will push on

*"Each shard's p99 is 1 second. What is the latency of a query across 200 shards?"* Most queries hit at least one slow shard, since 0.99^200 is about 0.13. So bound the wait with a deadline and return partial results, and hedge slow shards with a request to another replica.

> **New words**
> - **Tail latency amplification:** the effect by which a request that fans out to many servers is slow whenever any one of them is slow.
> - **Deadline:** the maximum time a request will wait before proceeding with what it has.
> - **Near real-time search:** new data becoming searchable within about a second, through frequent segment refreshes.

### Check yourself

**1. A query fans out to 10 shards, each slow 1% of the time, independently. Roughly what share of queries is slow?**
About 10%, since 0.99¹⁰ ≈ 0.90.

**2. A document is deleted. How can it stop appearing in results if segments are immutable?**
It is marked as deleted and filtered out at query time. It is physically removed when its segment is merged.

## 7
### Do the probability yourself

The previous step stated that a one-in-a-hundred delay affects most queries. This step slows down on that claim, because **being able to derive it on a whiteboard, live, is worth a great deal in an interview**, and because the derivation tells you which fixes can work.

### The setup

Two numbers:

- **n**, the number of shards a query must wait for
- **p**, the probability that any one shard is slow at a given moment

Assume for now that shards are slow independently of each other.

### The derivation, in three lines

The direct question, "what is the chance that at least one is slow?", is awkward. **Ask the opposite question, which is easy.**

```
1.  P(one shard is fast)         =  1 − p

2.  P(all n shards are fast)     =  (1 − p)^n

3.  P(the query is slow)         =  1 − (1 − p)^n
```

That is the whole thing. The query is slow unless **every** shard is fast.

### Put numbers in

With p = 1%:

| Shards, n | All fast, 0.99ⁿ | **Query is slow** |
|---:|---:|---:|
| 1 | 99% | **1%** |
| 10 | 90% | **10%** |
| 50 | 61% | **39%** |
| **100** | 37% | **63%** |
| 200 | 13% | **87%** |
| 1,000 | 0.004% | **99.996%** |

Read down the right-hand column. **The machines did not get any worse.** Only the number of them that we wait for changed. At a thousand shards, a "rare" hiccup is in essentially every single query.

For mental arithmetic in the room: **when p is small and n × p is well below 1, the answer is about n × p.** Ten shards at 1% is about 10%. And **when n × p = 1, the answer is about 63%.**

If you prefer to convince yourself by experiment, it is five lines:

```python
import random

def slow_share(n, p=0.01, trials=100_000):
    slow = sum(
        any(random.random() < p for _ in range(n))
        for _ in range(trials)
    )
    return slow / trials

slow_share(100)     # ≈ 0.634
```

### Turn it around

The more useful direction, for design, is backwards. **Suppose the product requires that 99% of searches are fast. How good must each shard be?**

```
(1 − p)^200  ≥  0.99

p  ≤  1 − 0.99^(1/200)  ≈  0.00005
```

**Each shard may be slow at most one time in 20,000.** In other words, to get a p99 for the query, **you need roughly a p99.995 from every shard.**

That is a startling requirement, and no amount of tuning garbage collectors will deliver it on shared hardware. **So the conclusion of the arithmetic is architectural: you cannot make each machine good enough. You must design so that one slow machine does not matter.**

### What the formula suggests

Look at the expression again. There are only two variables, so there are only two places to intervene.

**Reduce n**: wait for fewer things.

- Fewer, larger shards
- **Deadlines**: do not wait for all n. Return when 198 of 200 have answered
- **Caching**: for a cache hit, n is zero
- Route queries only to shards that can contain answers, where the data allows it, such as by tenant

**Reduce p**: make "this shard is slow" less likely.

- Keep merges and backups away from peak hours
- Detect and eject machines that are persistently slow
- **Hedging**: ask two replicas, so that the shard is only slow if **both** are. If they are independent, p goes from 1% to 1% × 1% = **0.01%**

Run the last one through the formula with 200 shards: 1 − 0.9999²⁰⁰ ≈ **2%.** **From 87% of queries slow to 2%, with one technique.** That is why the next step is about hedging.

### The assumption to flag

One sentence that shows care. The derivation assumed **independence**. If slowness is correlated, for example every replica runs its merge at midnight, or a bad query makes all shards slow at once, **hedging helps far less**, because the second replica is slow for the same reason as the first. Staggering background work across replicas is partly a way of *creating* the independence that the fix relies on.

### Reading the diagram

The same boxes. Count the arrows out of the broker: that count is **n**, and it is in the exponent. Then look at the label *replicated* on shard 1: those replicas, which we added for failures and throughput, **are about to become the fix for latency too.**

### What an interviewer will push on

*"If each of 100 backends has a 1% chance of being slow, what fraction of requests are slow?"* About 63%: one minus 0.99 to the hundredth. Derive it through the complement, then draw the conclusion that at high fan-out you need deadlines or hedged requests, since per-server tuning cannot reach the required tail.

> **New words**
> - **Complement rule:** the probability that at least one event happens equals one minus the probability that none happen.
> - **Correlated failure:** problems that affect several machines at the same time for a shared reason.

### Check yourself

**1. A request waits for 20 services, each slow 0.5% of the time, independently. Roughly what share of requests is slow?**
About 10%: 1 − 0.995²⁰ ≈ 0.095.

**2. Each shard is slow 2% of the time. Each sub-query is sent to two independent replicas and uses the first answer. How often is a given shard slow now?**
0.04%: both must be slow, 0.02 × 0.02.

## 8
### Ask again, somewhere else

You ring a restaurant to book a table and it rings and rings. After half a minute, **you do not keep listening. You call their other number.** If somebody picks up there, you have your table, and why the first phone was unanswered never matters.

That is the last technique in the lesson, and it is called a **hedged request.** Google described it in a well-known paper, *The Tail at Scale*, by Jeffrey Dean and Luiz André Barroso.

### How it works

We already have three replicas of every shard. So:

1. Send the sub-query to **replica a**
2. **Wait a short while**, about the time by which a healthy replica would normally have answered
3. If there is no answer, **send the same sub-query to replica b**
4. **Use whichever answers first**, and cancel the other

Watch one shard on a bad day:

```
  0 ms   ──▶ shard 7, replica a          (a is in a GC pause)
 40 ms       no answer yet
 40 ms   ──▶ shard 7, replica b
 72 ms   ◀── replica b answers            ✓ use it
 72 ms       cancel the request to a
```

**Without hedging, this query takes 1,000 ms. With it, 72.** And nothing is missing from the results, which is what distinguishes it from the deadline in step 6.

### In code

```python
async def search_shard(shard, terms, hedge_after=0.04):
    a, b = shard.pick_two()
    first = asyncio.create_task(a.search(terms))

    done, _ = await asyncio.wait({first}, timeout=hedge_after)
    if done:
        return first.result()                # the usual case

    second = asyncio.create_task(b.search(terms))
    done, pending = await asyncio.wait(
        {first, second},
        return_when=asyncio.FIRST_COMPLETED,
    )
    for t in pending:
        t.cancel()
    return done.pop().result()
```

(A production version also handles the first answer being an error. The shape is the same.)

### "Doesn't that double the load?"

It is the natural objection, and the answer is the clever part. **It would, if we sent both at once. We only send the second one if the first is late.**

Set the delay at about the shard's **95th percentile**, here 40 ms:

- **95% of sub-queries answer before the delay.** No second request is ever sent
- **5% trigger a hedge**

So the extra load is **about 5%**, and in exchange the worst part of the latency distribution largely disappears. In the Google paper's example, hedging after a short delay cut the 99.9th percentile of a fan-out read from 1,800 ms to 74 ms, **with 2% more requests.**

| Hedge after | Extra requests | Effect |
|---|---:|---|
| 0 ms, always send two | **+100%** | Best latency. **Double the fleet** |
| p50 | +50% | Wasteful |
| **p95** | **+5%** | **Most of the benefit. The usual choice** |
| p99.9 | +0.1% | Too late to help much |

### The safeguard that matters

Now think about the day when **every** replica is slow, because the whole cluster is overloaded. Every sub-query exceeds 40 ms. **So every sub-query is hedged, load doubles on a system that is already drowning and it goes down.**

So hedging needs a **budget**: hedged requests may be at most, say, 5% of traffic. When the budget is used up, stop hedging.

```python
if not hedge_budget.try_take():
    return await first            # overloaded: don't pile on
```

It is a token bucket again, and the same reasoning as a retry budget. **Mentioning the budget unprompted is what makes this answer sound like experience.**

### Only for requests that are safe to repeat

One condition to state. A search is a **read**, so running it twice is harmless. **You would never hedge "charge this card".** For writes, hedging requires idempotency, and usually it is better avoided.

### And if both are slow

The two tools compose. **Hedge first, and keep the deadline as the backstop**: if neither replica of shard 7 has answered by 150 ms, give up on shard 7 and return results from the other 199, marked as partial in our metrics. So the order of defence is:

1. Ask one replica
2. After p95, **ask another**, within the hedge budget
3. At the deadline, **answer with what we have**

### Work it on the board

The callout says to work out the probability for n shards, so here is the full version, which takes a minute:

> "Say each replica is slow 1% of the time and I fan out to 200 shards. Without hedging, the query is slow with probability 1 − 0.99²⁰⁰, about 87%. If I hedge to a second, independent replica, a shard is only slow when both are, so p becomes 0.0001, and 1 − 0.9999²⁰⁰ is about 2%. The cost is a second request on the few percent of sub-queries that are late, and I'd cap that with a budget so it can't amplify an overload."

### The whole answer, in one minute

> "Documents are analysed into an inverted index, built as immutable segments that are refreshed every second and merged in the background. The index is sharded by document and each shard is replicated. A broker scatters the query, each shard returns its top candidates by BM25 and a learned model re-ranks the best few hundred. Popular queries are served from a result cache. Because a query waits for every shard, the tail dominates, so I'd hedge slow sub-queries to another replica and put a deadline on the whole thing."

### Reading the diagram

The complete system. Trace one search on a good day: cache miss, broker, shards, re-ranker. Then trace it again with one replica of shard 2 frozen, and **draw the one extra arrow** that appears at 40 ms.

### What an interviewer will push on

*"How do you reduce tail latency in a fan-out without doubling your fleet?"* Hedged requests: send to a second replica only if the first hasn't answered by about the p95, take the first response and cancel the other. That costs around 5% more requests. Cap hedging with a budget so it switches off under overload, and keep a deadline as the backstop.

> **New words**
> - **Hedged request:** a duplicate request sent to another replica when the first has not responded within a short delay.
> - **Hedge budget:** a cap on the share of traffic that may consist of hedged requests.

### Check yourself

**1. A service hedges any request that has not completed by its p90 latency. Roughly how much extra load does that add in normal operation?**
About 10%.

**2. The whole cluster becomes slow because of a traffic spike. What could unbudgeted hedging do?**
Nearly every request would be duplicated, sharply increasing load on an already overloaded system and deepening the outage.

**3. Why is it safe to hedge a search query and unsafe to hedge a payment?**
A search only reads, so executing it twice changes nothing. A payment has an effect, and executing it twice can charge the customer twice unless it is idempotent.
