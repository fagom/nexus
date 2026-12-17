## 1
### Two tickets on a Monday morning

A cloud hosting company in Hyderabad has a search box over its support documentation. Two customers use it within a minute of each other.

**Imran** pastes in what their terminal just printed:

> ERR_QUOTA_429

**Lakshmi** types what has happened to them:

> my app suddenly stopped accepting new users

As it happens, **the same article answers both of them.** It is called *Raising your API request quota.* The interesting part is that the two of them need completely different search engines to find it.

This lesson is about those two engines, why neither is enough and how to combine them.

### Engine 1: match the words

The first is the search you have always used. It is built on an **inverted index**: a mapping from each word to the documents that contain it, like the index at the back of a textbook.

```
ERR_QUOTA_429   →  [doc 812]
quota           →  [doc 812, doc 340, doc 1190]
raising         →  [doc 812]
billing         →  [doc 77, doc 340]
region          →  [doc 45, doc 1190, doc 2201]
```

Imran's query is one lookup: **`ERR_QUOTA_429` appears in document 812 and nowhere else.** Done, in about a millisecond, with total confidence.

### How it scores

When several documents match, they have to be ordered. The standard formula is **BM25**, and you don't need the formula. You need its three intuitions:

1. **More occurrences of the query word is better**, with diminishing returns. Ten mentions of *quota* isn't ten times as good as one
2. **Rare words count for much more than common ones.** A match on `ERR_QUOTA_429` means a great deal. A match on *the* means nothing
3. **A match in a short document counts for more** than the same match in a very long one

```
query: "quota error region"

word      appears in      weight
quota       3 docs         high
error   4,100 docs         low
region    180 docs         medium
```

That is BM25. It is decades old, it runs inside Elasticsearch, OpenSearch and Lucene and **it remains very hard to beat on queries containing distinctive terms.** Postgres has serviceable full-text search built in too:

```sql
SELECT id, title
FROM   docs
WHERE  tsv @@ websearch_to_tsquery('english', $1)
ORDER  BY ts_rank_cd(tsv, websearch_to_tsquery('english', $1)) DESC
LIMIT  20;
```

### Engine 2: match the meaning

The second is from the previous lesson. **Embed every document into a vector, embed the query with the same model and return the nearest.**

Lakshmi's query, *my app suddenly stopped accepting new users*, shares no useful word with the article. But the article says:

> When your project exceeds its request limit, additional sign-ups and API calls are rejected...

**Those two passages mean nearly the same thing, so their vectors are close.** The article comes back first.

### Now swap them

This is the step that makes the case. Give each query to the other engine.

```
                                BM25            vector search
                                ────            ─────────────
Imran    "ERR_QUOTA_429"        ✓ doc 812       ✗ articles about
                                  rank 1          error handling
                                                  in general

Lakshmi  "my app suddenly       ✗ articles      ✓ doc 812
          stopped accepting       containing      rank 1
          new users"              "app", "new",
                                  "users"
```

**Each engine is perfect on one query and useless on the other.** And your search box doesn't get to choose its users. Imran and Lakshmi both arrive, all day.

### Two ways of knowing

It maps onto two colleagues you have probably worked with.

One has **a perfect memory for identifiers.** Say *INC-4471* and they'll tell you it was the certificate expiry in March. Describe the same incident vaguely and they look blank.

The other **understands problems.** Say *"that thing where logins were failing overnight"* and they know at once. Ask them for INC-4471 and they have no idea.

**You would like both on the team.** Running both engines and combining their results is called **hybrid search.**

### They index the same documents

One practical note for the architecture. These aren't two corpora. **Every chunk goes into both indexes at ingestion time**, and a query goes to both at once:

```python
import asyncio

async def candidates(query):
    keyword, semantic = await asyncio.gather(
        bm25_search(query, k=50),
        vector_search(query, k=50),
    )
    return keyword, semantic
```

Because they run in parallel, **the latency is that of the slower one and not the sum**, typically a few tens of milliseconds.

### Reading the diagram

A **query, "ERR_QUOTA_429 meaning"**, with two arrows out of it: to a **BM25 index, exact tokens**, and to a **vector index, meaning.** This query is a nice one because it has both kinds of content in it. Say which word each index will care about most.

### What an interviewer will push on

*"Why combine keyword and vector search?"* They have complementary failure modes. BM25 is precise on rare exact terms such as error codes, product names and identifiers and misses paraphrases. Embeddings match paraphrased intent and are unreliable on exact tokens. Real traffic has both kinds of query, so I'd run both in parallel and fuse the rankings.

> **New words**
> - **Inverted index:** a mapping from terms to the documents containing them.
> - **BM25:** the standard relevance score for keyword search, based on term frequency, term rarity and document length.
> - **Hybrid search:** retrieval that combines keyword and vector search.

### Check yourself

**1. Which engine would you expect to do better on the query "invoice INV-2026-00981", and why?**
BM25. The invoice number is a rare exact token, which keyword search matches precisely and embeddings barely distinguish from other invoice numbers.

**2. Why does BM25 give a match on a rare word more weight than one on a common word?**
A rare word narrows down which documents are relevant far more. A common word appears almost everywhere and says little.

## 2
### The failures, in detail

*"Each fails where the other works"* is easy to say. **To design a search system you need a feel for which queries fail how**, and it is worth twenty minutes of looking at them, because afterwards you can predict it.

### How an embedding fails

An embedding compresses a passage into a fixed-length summary of **what it is about.** Anything that doesn't change what a text is about gets squeezed out.

Think about what `ERR_QUOTA_429` and `ERR_QUOTA_403` are *about.* **Both are about a quota error.** To a person debugging at 2 am, the difference between them is everything. To the embedding, they are nearly the same point.

Run it, and you see it:

```
query: ERR_QUOTA_429

similarity   document
   0.83      Handling ERR_QUOTA_403: project suspended     ✗
   0.82      Common API error codes                        ✗
   0.81      Raising your API request quota  (has 429)     ✓
   0.79      Retrying failed requests                      ✗
```

**The right answer is third, behind an article about a different error**, and the four scores are almost indistinguishable. A customer who follows the first result will go looking for a suspension that hasn't happened.

### A catalogue of embedding failures

Once you know the principle, the list writes itself:

| Query | What goes wrong |
|---|---|
| `ERR_QUOTA_429` | **Codes** that differ by a digit look alike |
| `node-pg-migrate 7.2.1` | **Version numbers** carry almost no meaning |
| `ap-south-2` | **Region names** blur into `ap-south-1` |
| `Sreenivasan` | **Names** have little semantic content |
| `CORS` | **Short acronyms**, especially internal ones, may mean nothing to the model |
| `backups without downtime` | **Negation** is weak. *Backups with downtime* is very close |
| `fortio` | **A new or internal product name** the model has never seen |

The last row is the sleeper. **An embedding model knows the words that existed in its training data.** The feature your company launched in October is noise to it, and a perfectly good token to BM25.

### How BM25 fails

Keyword search has no idea what anything means. **It compares strings, after some light processing** such as lowercasing and reducing *accepting* to *accept*.

So Lakshmi's query is reduced to the terms *app, sudden, stop, accept, new, user*, and the engine goes looking for documents containing those:

```
query: my app suddenly stopped accepting new users

score   document
 11.2   Inviting new users to your app                   ✗
  9.7   Why did my app stop after deploying?             ✗
  8.9   User roles and accepting invitations             ✗
  ...
  0.0   Raising your API request quota                   ✓ not found
```

**Confident, well-matched and completely wrong.** The first result is about inviting teammates. The right article scores zero, because it says *sign-ups are rejected* and Lakshmi said *stopped accepting new users.*

### A catalogue of keyword failures

| Query | What goes wrong |
|---|---|
| `my app stopped accepting users` | **A symptom**, described in the user's words. The doc describes the cause |
| `how do I make it cheaper` | **No shared vocabulary** with *Cost optimisation* |
| `pwd reset not wrking` | **Abbreviations and typos** |
| `database is slow` | The doc says **query latency** |
| `server nahi chal raha` | **Another language**, or a mix of two |

### The pattern

Put the two tables side by side and a simple predictor appears:

> **The more a query looks like something copied, the more it needs keywords. The more it looks like something said, the more it needs embeddings.**

```
copied                                              said
  │                                                   │
  ERR_QUOTA_429    nginx timeout    app is slow    why does everything
  │                     │                │         break on mondays
  │                     │                │            │
  keyword            both help        both help      vector
  wins                                               wins
```

And the middle of that line is where most queries live. **`nginx timeout when uploading large files` has an exact term that matters and an intent that matters.** That is the strongest argument for running both on every query.

### Why not classify the query and pick one?

A reasonable idea: detect codes with a regular expression and send those to BM25, and send everything else to vector search. **It works for the ends of the line and fails in the middle**, where one query needs both, and you now own a classifier that can be wrong.

Running both costs a few milliseconds of an extra, parallel query. **It is usually simpler and better to run both and let the merge sort it out.**

### Find this in your own logs

If you are building search, don't take the tables on faith. **Pull 100 real queries, run both engines on them and label which found the right document**:

```python
from collections import Counter

tally = Counter()
for case in labelled:
    k = case.doc in top10(bm25_search, case.query)
    v = case.doc in top10(vector_search, case.query)
    tally[(k, v)] += 1

# {(True, True):   52,   both found it
#  (True, False):  17,   ONLY keyword
#  (False, True):  24,   ONLY vector
#  (False, False):  7}   neither
```

Read the middle two lines. **On this sample, going vector-only would have lost 17% of queries and keyword-only would have lost 24%.** That one printout settles most debates about whether hybrid is worth it. And the last line is your backlog.

### Reading the diagram

The picture is the same as step 1, and now you should be able to annotate it. For the query **ERR_QUOTA_429 meaning**, write under each index **what it is likely to return at rank 1 and why.** Then do the same for Lakshmi's query.

### What an interviewer will push on

*"We replaced Elasticsearch with a vector database and support agents say search got worse. Why?"* They probably search for exact things: ticket numbers, error codes, customer names, version strings. Embeddings are weak on those. I'd confirm with a sample of their queries and add BM25 back alongside vector search with rank fusion.

> **New words**
> - **Stemming:** reducing words to a common root form so that variants match in keyword search.
> - **Out-of-vocabulary term:** a word, such as a new product name, that a model or analyser has no useful knowledge of.

### Check yourself

**1. Predict which engine struggles with "how to stop getting charged when I'm not using it".**
Keyword search. It is a description in the user's own words, while the article is probably called something like "Pausing idle instances".

**2. A new feature called "Lattice" launched last month. Searches for it return articles about matrices. Which engine is responsible?**
Vector search. The model doesn't know the product name and matches its ordinary meaning. Keyword search would find it exactly.

## 3
### Two lists, one answer

We run both engines on every query. So for every query we now have **two ranked lists**, and we need one. It sounds trivial. **It has a trap in it, and a solution of pleasing simplicity.**

### The two lists

For the query *quota exceeded on signup*:

```
BM25                              vector search
────────────────────────          ────────────────────────
1.  doc 340   score 14.7          1.  doc 812   score 0.84
2.  doc 812   score 11.2          2.  doc 1190  score 0.81
3.  doc 77    score  6.9          3.  doc 340   score 0.79
4.  doc 2201  score  5.1          4.  doc 45    score 0.77
```

### The trap

The obvious move is to add the scores, or average them. **Look at the numbers.** BM25 gave 14.7. Vector search gave 0.84.

They are in completely different units. **BM25 scores have no upper limit and change with the query**: a rare term can produce 30. Cosine similarities live in a narrow band, often between 0.6 and 0.9. **Add them and BM25 decides everything, and the vector results might as well not exist.**

You can try to normalise them both to 0–1, and then tune a weight between them. It can be made to work, and it is fragile: the right scaling shifts with the query, the corpus and the embedding model.

### The solution: ignore the scores

In 2009, Cormack, Clarke and Büttcher proposed something almost cheeky. **Throw the scores away and use only the positions.**

Think of judging a cooking competition with two judges, where one marks out of 100 and the other out of 5. You can't average their marks. **You can ask each of them for their ranking, and reward dishes that both put near the top.**

That is **reciprocal rank fusion**, RRF, and the rule is one line:

> **A document gets `1 / (60 + rank)` points from each list it appears in. Add them up and sort.**

### Do it by hand

For our two lists:

```
doc 812    BM25 rank 2   1/62 = 0.01613
           vec  rank 1   1/61 = 0.01639    total  0.03252   ◀── 1st

doc 340    BM25 rank 1   1/61 = 0.01639
           vec  rank 3   1/63 = 0.01587    total  0.03226   ◀── 2nd

doc 1190   BM25  —       0
           vec  rank 2   1/62 = 0.01613    total  0.01613   ◀── 3rd

doc 77     BM25 rank 3   1/63 = 0.01587
           vec   —       0                 total  0.01587   ◀── 4th
```

Read the result. **Document 812, which both engines rated highly, is first.** It beats 340, which was BM25's favourite. And documents found by only one engine are still in the list, below the ones both agreed on.

### In code

```python
def rrf(*rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)

rrf([340, 812, 77, 2201], [812, 1190, 340, 45])
# [812, 340, 1190, 77, 2201, 45]
```

**Six lines. No training, no normalisation and it works with any number of lists.** If you add a third retriever next year, say over page titles, you pass in a third list.

### What is the 60 for?

A fair question, and a likely follow-up. **The constant stops the very top positions from dominating.** Compare:

| | rank 1 | rank 2 | rank 10 | Gap between 1 and 2 |
|---|---:|---:|---:|---:|
| `1/rank`, no constant | 1.000 | 0.500 | 0.100 | **2×** |
| `1/(60 + rank)` | 0.0164 | 0.0161 | 0.0143 | **1.6%** |

Without it, being first in one list would outweigh being second in both. **With it, agreement between the lists matters more than one engine's enthusiasm**, which is what we want. 60 is the value from the paper, results aren't very sensitive to it and most systems leave it alone.

### Weighting, if you need it

If your evaluation shows that one engine deserves more say, multiply its contribution:

```python
def weighted_rrf(rankings, weights, k=60):
    scores = {}
    for ranking, w in zip(rankings, weights):
        for rank, doc_id in enumerate(ranking, 1):
            scores[doc_id] = scores.get(doc_id, 0) + w / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)
```

**Start unweighted.** Add weights only when a labelled set of queries says they help.

### Practical details

- **Fetch deep enough before fusing.** Take the top 50 or so from each. A document at rank 30 in one list and rank 4 in the other deserves to be seen
- **Fuse on a stable id.** If BM25 indexes whole pages and vector search indexes chunks, decide which unit you are ranking and map both to it
- **Apply the same filters to both.** A permission filter on the vector query and not on the keyword query is a data leak
- **Handle one side failing.** If the embedding service times out, **return the BM25 results.** A hybrid system gets a fallback for free

### You may not have to write it

Elasticsearch, OpenSearch, Weaviate, Qdrant and others support hybrid queries with RRF built in. In Postgres it is one query with two CTEs:

```sql
WITH kw AS (
  SELECT id, row_number() OVER (ORDER BY ts_rank_cd(tsv, $1) DESC) AS r
  FROM docs WHERE tsv @@ $1 LIMIT 50),
vec AS (
  SELECT id, row_number() OVER (ORDER BY embedding <=> $2) AS r
  FROM docs ORDER BY embedding <=> $2 LIMIT 50)
SELECT id,
       coalesce(1.0/(60+kw.r), 0) + coalesce(1.0/(60+vec.r), 0) AS score
FROM kw FULL OUTER JOIN vec USING (id)
ORDER BY score DESC
LIMIT 10;
```

### Reading the diagram

The two lists now converge on a new box: **RRF fusion, Σ 1/(60 + rank).** You can read that formula aloud now. Check yourself on it: **a document at rank 5 in both lists against a document at rank 1 in one list and absent from the other. Which wins?**

### What an interviewer will push on

*"How do you combine BM25 and vector search results, given the scores aren't comparable?"* Reciprocal rank fusion: each document scores the sum of 1/(k + rank) over the lists it appears in, with k around 60. It uses only ranks, so no score calibration is needed, rewards documents both retrievers agree on and extends to more retrievers. I'd tune weights only against a labelled set.

> **New words**
> - **Reciprocal rank fusion (RRF):** merging ranked lists by summing 1/(k + rank) for each item across the lists.
> - **Score normalisation:** rescaling scores from different systems to a common range.

### Check yourself

**1. With k = 60, a document is rank 5 in both lists and another is rank 1 in one list only. Which ranks higher after fusion?**
The first: 2/65 ≈ 0.031 against 1/61 ≈ 0.016.

**2. The embedding API is down for ten minutes. What should hybrid search do?**
Return the keyword results alone, and raise an alert. Degraded search is much better than none.

## 4
### It's in the results. It's at number 9

Hybrid search has been live for a month and it is a clear improvement. Then someone on the support team reports a subtler problem:

> *"The right article is almost always in there. It's just often eighth or ninth. And the chatbot only reads the top five."*

The query was *can I raise my quota without upgrading my plan?* The fused list:

```
1.  Upgrading your plan
2.  Plan comparison and pricing
3.  Raising your quota on the Enterprise plan
4.  Downgrading without losing data
5.  Understanding your quota
...
9.  Requesting a temporary quota increase        ◀── the answer
```

**Every document above it shares words and topic with the question.** The one that answers it is ninth.

### Why both engines got the order wrong

Look at how each of them judged document 9.

**BM25 counted words.** *Upgrading your plan* contains *upgrade* and *plan* many times. It doesn't register that the question says **without.**

**Vector search compared two summaries.** The query was compressed into a vector, the document was compressed into a vector **separately, weeks earlier, by a process that had never seen this question**, and the two were compared.

That second point is the important one. **Neither engine ever read the question and the document together and asked: does this answer that?**

### A model that does

There is a kind of model that does exactly that. It is called a **cross-encoder**, or in this role a **reranker.** You give it the query and one passage **as a single input**, and it outputs a relevance score.

```
BI-ENCODER  (vector search)

  query    ──▶ [model] ──▶ vector ─┐
                                   ├──▶ compare two vectors
  document ──▶ [model] ──▶ vector ─┘
                 never see each other


CROSS-ENCODER  (reranker)

  query + document  ──▶ [  model  ] ──▶  0.94
                         attention runs
                         across both
```

Because both texts go in together, attention can connect *without upgrading* in the question to *no change to your plan is required* in the document. **It reads them the way you would.**

It is the difference between a recruiter matching a CV to a job by keywords and one who reads the CV with the job description open beside it.

### So why not use it for everything?

Because of what that architecture implies. **Nothing can be precomputed.** The score only exists for a specific pair, so for every query, the model must run once per candidate document.

```
score all 100,000 documents    100,000 model runs    ~ 2 minutes
score the top 50                    50 model runs    ~ 60 ms
```

**It is far too slow as a search engine and perfectly fast as a second opinion.** Which gives the standard architecture of nearly all serious search and recommendation systems, a funnel:

```
100,000 documents
       │   BM25 + vector + RRF      cheap, rough     20 ms
       ▼
     50 candidates
       │   cross-encoder            costly, precise  60 ms
       ▼
      8 results
```

**Retrieve for recall, then rerank for precision.** The first stage's job is to make sure the answer is *somewhere in the 50.* The second stage's job is to put it *first.*

### In code

An open reranker runs in a few lines:

```python
from sentence_transformers import CrossEncoder

reranker = CrossEncoder("BAAI/bge-reranker-v2-m3")

def rerank(query, candidates, keep=8):
    pairs = [(query, doc.text) for doc in candidates]
    scores = reranker.predict(pairs)        # one batch
    ranked = sorted(zip(candidates, scores),
                    key=lambda t: -t[1])
    return ranked[:keep]
```

Hosted rerank APIs from Cohere, Voyage, Jina and others do the same as a single HTTP call.

### The same query, after

```
                                               before   after
Requesting a temporary quota increase            9   →    1   ◀
Raising your quota on the Enterprise plan        3   →    2
Understanding your quota                         5   →    3
Upgrading your plan                              1   →    7
Plan comparison and pricing                      2   →   11
```

**The answer went from ninth to first**, and the two pages about upgrading, which were topically perfect and useless, dropped away.

### What it's worth, measured

On a labelled set of 300 real support queries, the whole lesson so far might look like this:

| Pipeline | Right doc in top 5 | Right doc at rank 1 | Added latency |
|---|---:|---:|---:|
| BM25 only | 64% | 41% | — |
| Vector only | 71% | 44% | — |
| Hybrid with RRF | 87% | 55% | +5 ms |
| **Hybrid + reranker** | **94%** | **78%** | +60 ms |

Read across the two columns. **Fusion mostly improved whether the answer is found. The reranker mostly improved whether it is first.** They do different jobs, and that is a good sentence to have ready.

### Choosing the numbers

Two settings:

- **How many to rerank.** 30 to 100 is typical. More candidates give the reranker more chances and cost proportionally more time
- **How much text per candidate.** Rerankers have an input limit, often 512 tokens or a few thousand. **If your chunks are longer, the end is silently cut off**, and an answer in the last paragraph scores badly

It is also worth knowing that **a small LLM can act as a reranker**, given the query and the candidates and asked to order them. More flexible, and usually slower and more expensive than a dedicated model. The next lesson goes further into all of this.

### Reading the diagram

A fifth box after the fusion: **reranker, top 50 → 8.** Narrate the funnel with numbers: how many documents enter, how many leave each stage and roughly how long each takes. Then answer: **if the right document were ranked 60th after fusion, what could the reranker do about it?**

### What an interviewer will push on

*"What's the difference between a bi-encoder and a cross-encoder, and where does each go?"* A bi-encoder embeds query and document separately, so document vectors are precomputed and it can search millions of items quickly. A cross-encoder processes the pair jointly, which is much more accurate and requires a model call per pair. So the bi-encoder, with BM25, retrieves candidates and the cross-encoder reranks the top few dozen.

> **New words**
> - **Cross-encoder:** a model that takes a query and a document together and outputs a relevance score.
> - **Bi-encoder:** a model that embeds queries and documents independently, for comparison by vector similarity.
> - **Reranker:** a second-stage model that reorders a shortlist of retrieved candidates.

### Check yourself

**1. After adding a reranker over the top 20, the hardest queries didn't improve at all. recall@20 for those queries is 40%. Why?**
For most of them the right document isn't among the 20 candidates, and a reranker can only reorder what it is given. Improve first-stage retrieval or fetch more.

**2. Why can't cross-encoder scores be precomputed for a corpus?**
The score depends on the query and the document together, and the query isn't known until a user sends it.

## 5
### How many do we give it?

The pipeline now produces a very good ordering. The last decision looks like a detail and affects cost, latency and quality all at once: **how many of those results go into the model's prompt?**

### The generous instinct

An engineer reasons it through. Retrieval isn't perfect, the model has a large context window and more context can only help. **Send the top 30 to be safe.**

Run the support bot that way and compare:

| Passages sent | Input tokens | Cost per answer | Time to first token | **Answers correct** |
|---:|---:|---:|---:|---:|
| 2 | 1,200 | $0.004 | 0.5 s | 79% |
| 5 | 3,000 | $0.009 | 0.7 s | 90% |
| **8** | **4,800** | **$0.014** | **0.9 s** | **92%** |
| 15 | 9,000 | $0.027 | 1.5 s | 89% |
| 30 | 18,000 | $0.054 | 2.6 s | **84%** |

(Illustrative, and the shape is typical.)

Read the last column from top to bottom. **It rises, peaks and then falls.** The safe choice cost six times as much as five passages and answered worse.

### Why more made it worse

Passage 1 says:

> Temporary quota increases of up to 2× are available on all plans, on request.

Passage 23, retrieved for completeness from a three-year-old article, says:

> Quota increases require an upgrade to the Business plan.

**Both are now in the prompt, and both look authoritative.** The model has to decide, and sometimes it decides wrong, or hedges, or blends them into *"increases are available on request after upgrading."*

At rank 1 to 5, passage 23 would never have been seen. **Every passage you add is another chance to include something related and misleading.** And there is the position effect from the context windows lesson too: material in the middle of a long prompt is used less reliably.

It is the difference between handing a colleague the two pages they need and dropping a binder on their desk.

### So: the best few

The default that works for most question-answering: **5 to 8 passages**, after reranking. And a few refinements that cost almost nothing:

**Cut on score as well as count.** If only three passages are relevant, send three. Don't pad to eight with things the reranker scored 0.05.

```python
def select(ranked, max_n=8, min_score=0.35):
    kept = [(doc, s) for doc, s in ranked[:max_n]
            if s >= min_score]
    return kept
```

**Allow zero.** If nothing clears the threshold, say that you couldn't find it. It is far better than answering from the least bad passage.

**Deduplicate.** Overlapping chunks and copied docs often appear two or three times. Three copies of one paragraph use three slots and add nothing.

**Put them in a sensible order, with labels.** Best first, each with its title and date, so the model can cite and can prefer the current one.

### The whole pipeline in code

The entire lesson fits on a screen:

```python
async def answer(query, user):
    kw, vec = await asyncio.gather(
        bm25_search(query, user, k=50),
        vector_search(query, user, k=50),
    )
    fused  = rrf(kw, vec)[:50]
    ranked = rerank(query, fetch(fused), keep=20)
    docs   = dedupe(select(ranked, max_n=8))

    if not docs:
        return NOT_FOUND
    return await llm(build_prompt(query, docs))
```

And where the time goes:

```
BM25 and vector, in parallel      25 ms   █
fusion                             1 ms
rerank 50 candidates              60 ms   ██
LLM, to first token              900 ms   ██████████████████████████
```

**Search of this quality is under a tenth of the time to first token.** That is worth knowing when somebody proposes cutting the reranker to make the chatbot faster.

### When you would skip the reranker

The callout asks you to be able to say this, and it is a good test of judgement. **The reranker costs 50 to 100 ms and a model to run.** There are places where that isn't worth it:

| Situation | Reranker? | Because |
|---|:---:|---|
| Support chatbot answering from docs | **Yes** | Quality matters and 60 ms is invisible next to generation |
| **Search-as-you-type** in a product | **No** | The whole budget is under 100 ms, per keystroke |
| Lookup by ticket number or SKU | **No** | Keyword search already puts it first |
| A small corpus of 200 FAQs | Probably not | Fusion alone is likely good enough. Measure |
| Legal or compliance research | **Yes, a strong one** | A miss is expensive and seconds are acceptable |
| 5,000 queries/s on a tight budget | Only for some | GPU cost per query adds up. Rerank when first-stage scores are ambiguous |

### Build it in order

If you are starting from nothing, you don't need all of this on day one, and saying so is part of a good design answer:

1. **Start with BM25 or vector search alone**, whichever fits your queries, and collect 100 real queries with their right answers
2. **Add the other engine and RRF** when the misses show both kinds of failure. An afternoon
3. **Add a reranker** when the right document is usually retrieved and often not at the top
4. **Tune how many passages you send** last, against answer quality

At each step, the labelled queries tell you whether it helped. **That ordering, each stage justified by a measured failure, is what an interviewer wants to hear.**

### The whole answer, in one minute

> "Keyword search is precise on exact terms like error codes and misses paraphrases. Vector search is the reverse. So I run both in parallel with the same filters and merge them with reciprocal rank fusion, which uses ranks and needs no score calibration. Then a cross-encoder reranks the top 50, because it reads query and passage together, and I send the best five to eight to the model with a score threshold so it can say it found nothing. I'd justify each stage against a labelled query set, and drop the reranker for search-as-you-type."

### Reading the diagram

The full funnel: **query**, **BM25** and **vector** in parallel, **RRF fusion**, **reranker, top 50 → 8** and **LLM.** Walk Imran's query and then Lakshmi's through every box. **For each of them, say which box was the one that saved the answer.**

### What an interviewer will push on

*"Design the retrieval for a docs assistant, and tell me what you'd cut if the latency budget were 100 ms."* Full version: parallel BM25 and vector search with ACL filters, RRF, cross-encoder rerank of 50 and the top 5 to 8 to the LLM. At 100 ms for search-as-you-type I'd drop the reranker and the LLM, keep hybrid retrieval with cached query embeddings and possibly serve keyword results first and merge vector results when they arrive.

> **New words**
> - **Score threshold:** a minimum relevance score below which a passage is not used.
> - **Deduplication:** removing retrieved passages that repeat the same content.

### Check yourself

**1. Increasing passages from 8 to 25 raised cost threefold and lowered answer accuracy by 6 points. Give the likely mechanism.**
The extra passages added related but stale or conflicting text, which distracted the model, and pushed useful material into the middle of a long prompt.

**2. Would you add a cross-encoder to the autocomplete box of a shopping app?**
No. It adds tens of milliseconds per keystroke to something that must feel instant.

**3. You have a day to improve a vector-only search whose users often paste error messages. What do you do first?**
Add BM25 and fuse the two with RRF, and measure on a sample of their real queries.
