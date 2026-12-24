## 1
### "pressure cooker 3 litre induction"

Sunita's pressure cooker gave up this morning, halfway through the dal. On the bus to work they open a shopping app and type:

> pressure cooker 3 litre induction

The catalogue has 40 million products. **In about 200 milliseconds, the app must put ten of them on a phone screen, in an order.** If the first three are right, Sunita buys one before their stop. If the first three are a 10-litre cooker, a cooker gasket and a rice cooker, they close the app and buy one from the shop near their office.

This lesson designs what happens in those 200 milliseconds.

### What makes search different

If you have studied feed recommendation, most of the machinery here will look familiar: retrieval, a ranker, click logs. **One difference changes how you think about all of it: Sunita told us what they want.**

| | **A feed** | **Search** |
|---|---|---|
| The input | A person, and nothing else | **A person and a sentence** |
| The question | What might they enjoy? | **What satisfies this request?** |
| A surprising result | Often delightful | **Usually a failure** |
| Variety | Very valuable | Secondary to being right |
| Personalisation | Most of the signal | A tie-breaker |
| They know when it's wrong | Not really | **Instantly** |

That is the summary of the step: relevance to an explicit ask. **A beautiful, popular, highly rated 5-litre cooker is a wrong answer to this query.** In a feed there would be no such thing as wrong.

### Look closely at the query

Four words, and each is a different kind of thing:

```
pressure cooker    3 litre      induction
──────────────     ───────      ─────────
WHAT it is         a SIZE       a COMPATIBILITY requirement
product type       numeric      works on an induction hob
must match         must match   must match. a cooker that doesn't
                   closely      is useless to Sunita
```

A system that treats this as a bag of four words will happily return *induction cooktop, 3 burner, with free pressure cooker.* **It contains every word.** It is not remotely what was asked for.

### So the first stage is understanding

Before anything is retrieved, the query is turned from text into a structured request. That is the second box in the diagram, **query understanding**, and for Sunita it produces:

```json
{
  "raw": "pressure cooker 3 litre induction",
  "category": "kitchen/cookware/pressure-cookers",
  "attributes": {
    "capacity_l": 3,
    "induction_compatible": true
  },
  "language": "en"
}
```

Once you have that, a lot becomes easy. The category removes cooktops. The capacity can be matched against a numeric field. **Induction compatible is a yes or no on the product record.**

What goes into this stage, roughly in order of value:

- **Spelling.** *presure coker* is a very common query
- **Normalisation.** *3 litre, 3L, 3 ltr, 3 liter* are one thing
- **Classification.** Which category is this person shopping in?
- **Attribute extraction.** Sizes, brands, colours, prices: *under 2000*
- **Synonyms and language.** *kadhai* and *wok.* *cooker 3 litre ka*, which is Hindi grammar in Latin letters

```python
def understand(raw: str) -> Query:
    text = normalise(spell.correct(raw.lower()))     # "3 ltr" → "3 litre"
    attrs = extractors.run(text)                     # capacity, brand, price
    category, conf = classifier.predict(text)
    return Query(raw=raw, text=text, attributes=attrs,
                 category=category if conf > 0.8 else None)
```

Note the last line. **The category is applied only when the classifier is confident.** A wrong category filter removes every correct result, so when in doubt, don't filter.

### The whole path

Here is where the query goes after that, with the step that covers each stage:

```
"pressure cooker 3 litre induction"
          │
     query understanding              this step     10 ms
          │
     retrieve from two indexes        step 2        30 ms
          │   ~2,000 candidates
     first-stage rank                 step 3        15 ms
          │   ~200
     learned ranker                   step 3        70 ms
          │   ordered
     top 10 on Sunita's phone
          │
     what they click feeds training   step 4
     rare queries                     step 5
     is it any good?                  step 6
     why was it bad?                  step 7
```

### Clarify

In an interview, a minute here pays for itself:

```
"What are we searching?"     40M products, 2M changes a day
"Queries?"                   8,000 a second at peak
"Latency?"                   p95 under 300 ms end to end
"Languages?"                 English, Hindi, lots of mixing
"What counts as success?"    a purchase, or an add to cart
"What must never happen?"    out-of-stock first. banned items
"Personalised?"              lightly. relevance comes first
```

The fifth line matters most. **If success is clicks, you will build something that is good at getting clicked.** If it is *they found it and bought it*, you will build a search engine.

### Start with something that works

Before any machine learning, there is a version of this that a small team should ship in a week: **Elasticsearch or OpenSearch over the product titles and attributes, with the structured filters from above, sorted by text score and popularity.**

```json
{
  "query": {
    "bool": {
      "must":   [{"match": {"title": "pressure cooker"}}],
      "filter": [
        {"term": {"capacity_l": 3}},
        {"term": {"induction": true}},
        {"term": {"in_stock": true}}
      ]
    }
  }
}
```

For Sunita's query, this is already good. **Saying that you would start here, and then naming the queries on which it fails, is a strong opening**, and the failures are the rest of the lesson. The first one: Sunita's colleague searches *"thing to make idli"* and gets nothing at all.

### Reading the diagram

Two boxes: a **query** and **query understanding.** **Take Sunita's four words through the second box and write what comes out.** Then do it for `redmi charger under 500` and for `gift for dad`. One of those three produces almost no structure, which tells you something about what the rest of the system will need.

### What an interviewer will push on

*"Design search ranking for an e-commerce app."* Query understanding first: spelling, normalisation, category and attributes. Then hybrid retrieval from an inverted index and a vector index, a cheap first-stage score to cut thousands to hundreds and a learned ranker for the final order. Labels come from debiased clicks, purchases and human judgements, and changes are evaluated with NDCG on a golden set, interleaving and A/B tests.

> **New words**
> - **Query understanding:** turning a raw search string into a structured representation of what is being asked for.
> - **Relevance:** the degree to which a result satisfies the query.
> - **Attribute extraction:** pulling structured fields, such as size or brand, out of free text.

### Check yourself

**1. Why should a predicted category filter be applied only when the classifier is confident?**
A filter removes everything outside it. If the category is wrong, all the correct results disappear, which is far worse than searching more broadly.

**2. What structure would you extract from "boat earbuds black under 1500"?**
Brand boAt, category earbuds, colour black and a maximum price of ₹1,500.

## 2
### "thing to make idli"

Sunita's colleague Rafiq has just moved to Bengaluru, has fallen in love with idlis and wants to make them. They don't know what the object is called. They type:

> thing to make idli

The catalogue has 900 **idli steamers.** The search from step 1 returns **zero results**, or worse, a packet of idli rava. No product title contains the word *thing*, and the steamers don't contain the word *make.*

A moment later, someone else types:

> Prestige PRWC 1.0

That is a model number. **Exactly one product in forty million is the right answer, and its title contains that exact string.**

These two queries need opposite things, and they are the reason for the two boxes this step adds.

### The index of words

The first is the classic structure of search, and it works like **the index at the back of a book.** For every word, keep the list of products whose text contains it:

```
"idli"      → [8812, 40511, 99120, 301884, ...]
"steamer"   → [8812, 40511, 77003, ...]
"prwc"      → [551209]
"cooker"    → [1102, 4417, 8812, ...]
```

A query is answered by looking up each word and combining the lists. **This is an inverted index**, and results are scored with a formula called BM25, which rests on two intuitions:

- **A rare word says more than a common one.** `prwc` appears in one product and nearly settles the answer. `cooker` appears in 200,000
- **A word in a short title says more than the same word in a long description**

It is fast, precise, explainable and **completely literal.** `PRWC 1.0`: perfect. `thing to make idli`: hopeless.

### The index of meanings

The second structure has no idea what the words are. **A model turns each product into a vector, a list of a few hundred numbers, such that things which mean similar things get similar vectors.** The query is turned into a vector by the same model, and search becomes *find the nearest points.*

```
              "thing to make idli"  ★
                                     
                    • idli steamer, 4 plate
                  • stainless steel idli stand
                      • multi-purpose steamer
              
              
              
                                        • idli rava, 1 kg
                                        
     • phone charger
```

The model has seen enough text to know that *a thing to make idli with* and *idli steamer* are close. **Rafiq gets their steamer, without sharing a single useful word with its title.**

And its weakness is the mirror image. **Give it `Prestige PRWC 1.0` and it returns other Prestige appliances**, because to an embedding, `PRWC 1.0` and `PRWO 1.5` are nearly the same. It is fuzzy by nature, and a model number is not a fuzzy thing.

### So run both

Neither is better. **They fail on different queries**, which is the best possible reason to have two, and the summary of the step: words and meaning, both supplying candidates.

| Query | Inverted index | Vector index |
|---|---|---|
| `Prestige PRWC 1.0` | **Perfect** | Wrong model numbers |
| `pressure cooker 3 litre` | **Very good** | Good |
| `thing to make idli` | Nothing | **Very good** |
| `dabba for office lunch` | Partial | **Very good: tiffin boxes** |
| `ISI mark helmet` | **Very good** | Any helmet |
| `something for back pain while driving` | Nothing | **Lumbar cushions** |

### In code

They are queried in parallel, so the cost is the slower of the two:

```python
async def retrieve(q: Query, k: int = 1000) -> list[int]:
    lexical, semantic = await asyncio.gather(
        inverted.search(q.text, filters=q.filters, k=k),
        vectors.search(embed(q.text), filters=q.filters, k=k),
    )
    return fuse(lexical, semantic, keep=2000)
```

Note `filters=q.filters` on **both.** Out of stock, not deliverable to Sunita's pincode and banned items are excluded inside each search. If they were filtered afterwards, a query could use up its 1,000 slots on unavailable products.

### Merging the two lists

Now there are two ranked lists, with scores that can't be compared: a BM25 score of 17.3 and a cosine similarity of 0.82. **The simple, robust answer is to ignore the scores and use the positions.** Each product gets `1 / (60 + its rank)` from each list, added up:

```python
def fuse(*lists: list[int], keep: int, c: int = 60) -> list[int]:
    score = defaultdict(float)
    for results in lists:
        for rank, pid in enumerate(results, start=1):
            score[pid] += 1 / (c + rank)
    return sorted(score, key=score.get, reverse=True)[:keep]
```

By hand, for three products:

```
                      lexical   vector   fused
idli steamer A        rank 40   rank 1   1/100 + 1/61  = 0.0264  ◀── first
idli rava             rank 1    rank 90  1/61  + 1/150 = 0.0231
idli stand B            —       rank 2           1/62  = 0.0161
```

This is **reciprocal rank fusion.** A product found by both lists rises. No tuning, no training, and it works well. Later, the learned ranker will take both original scores as features and do better.

### Keeping the indexes current

A practical note. **Two million products change every day**: prices, stock, new listings. Both indexes consume the same stream of catalogue changes.

```
catalogue DB ──▶ change stream ──┬──▶ inverted index      seconds
                                 └──▶ embed ──▶ vector index   ~a minute
```

And one trap: **the query and the products must be embedded by the same model version.** Upgrading the embedding model means building a new vector index alongside and switching both at once.

### Sizing

```
inverted index   40M products × ~1 KB of postings     ≈  40 GB
vector index     40M × 256 dims × 1 byte, plus graph  ≈  25 GB
8,000 queries/s                                       → sharded, ×3 replicas
```

Neither is exotic. A vector index at this size fits comfortably on a few machines.

### Reading the diagram

Two boxes have appeared, **inverted index** and **vector index**, both fed by query understanding. **Send Rafiq's query and the model number through them, and for each query say which box does the work.** Then switch off each box in turn and write down one query that goes from working to broken.

### What an interviewer will push on

*"Lexical or vector search?"* Both. An inverted index with BM25 is strong on exact terms, rare words and identifiers, and weak on paraphrase. Vector search is the reverse. I'd query them in parallel with the same hard filters applied inside each, merge with reciprocal rank fusion and let the learned ranker use both scores as features.

> **New words**
> - **Inverted index:** a mapping from each term to the documents that contain it.
> - **BM25:** a standard formula for scoring how well a document's words match a query, weighting rare terms more.
> - **Reciprocal rank fusion:** combining ranked lists by summing a score based on each item's rank in each list.

### Check yourself

**1. A user searches "SM-G991B back cover" and gets covers for other phone models. Which retriever is likely responsible?**
Vector search, which treats similar model codes as similar. Exact matching from the inverted index, and the ranker using that signal, should dominate here.

**2. Product A is rank 5 lexically and rank 5 in vectors. Product B is rank 1 lexically and absent from vectors. With c = 60, which is higher after fusion?**
A: 2/65 ≈ 0.031, against 1/61 ≈ 0.016 for B.

## 3
### Two thousand products

Retrieval has returned 2,000 products that might be what Sunita wants. **Sunita will look at about six.** So everything now depends on the order.

The team has a very good ranking model. It looks at about 300 signals for each product: text match on title and brand, semantic similarity, price against the category, rating, number of reviews, return rate, delivery time to this pincode, how often this product is bought for this query. **It takes 0.35 milliseconds per product.**

```
2,000 × 0.35 ms  =  700 ms     for one query
total budget     =  300 ms     for everything
```

It doesn't fit. And the waste is obvious: **product number 1,800 is a cooker lid**, and we would spend the same care on it as on the winner.

### Two passes

The answer is the standard shape, and the summary of the step: **cheap on thousands, smart on hundreds.**

Think of how you would pick a mango from a cart of two hundred. **You don't smell all two hundred.** Your eyes rule out the green and the bruised in three seconds, and then you pick up eight and smell those.

```
2,000 candidates
      │
┌─────▼──────────┐   12 features, a linear model or small trees
│ FIRST-STAGE    │   0.005 ms each                          ≈ 10 ms
│ RANK           │   "is this plausibly relevant at all?"
└─────┬──────────┘
      │  best 200
┌─────▼──────────┐   300 features, gradient-boosted trees
│ LEARNED RANKER │   0.35 ms each                           ≈ 70 ms
└─────┬──────────┘   "in what order should Sunita see these?"
      │
   top 10
```

From 700 ms to 80.

### The first stage

It uses only what is already at hand, and it can be almost embarrassingly simple:

```python
def first_stage(q: Query, ids: list[int], keep=200) -> list[int]:
    f = fast_features(q, ids)                 # one batched lookup
    score = (2.0 * f.bm25_title
             + 1.5 * f.vector_sim
             + 1.2 * f.category_match
             + 0.8 * f.attribute_match
             + 0.4 * f.log_sales_30d)
    top = np.argpartition(-score, keep)[:keep]
    return [ids[i] for i in top]
```

Its job is narrow: **don't lose any product that belongs in the final ten.** It is allowed to be wrong about the order. And that gives the right way to evaluate it: run the big ranker over all 2,000 offline, and measure how much of its top ten survives the cut.

### The learned ranker

The second stage is where **learning to rank** comes in, and the idea deserves a slow explanation.

The naive framing would be: predict, for each product, the probability that it is relevant, and sort. That works, and it spends effort on the wrong thing. **We don't care whether product 140 scores 0.11 or 0.19. We care whether the best cooker is above the second best.** So there are three ways to frame the problem:

| | Learns from | Question asked in training |
|---|---|---|
| **Pointwise** | One product at a time | How relevant is this? |
| **Pairwise** | Two products for the same query | **Which of these two should be higher?** |
| **Listwise** | The whole result list | **How good is this ordering**, counting the top more? |

A pairwise example makes it concrete. For Sunita's query:

```
A  Hawkins 3 L induction base     bought
B  Hawkins 5 L induction base     shown, not bought

training signal: score(A) should exceed score(B)

what the model learns from thousands of these:
   "when the query states a capacity, a capacity match
    matters more than rating or price"
```

Nobody wrote that rule. It fell out of comparisons.

The workhorse for this is **LambdaMART**: gradient-boosted trees trained with a listwise-flavoured objective, which gives bigger pushes to mistakes near the top. It is a few lines to train:

```python
import lightgbm as lgb

ranker = lgb.LGBMRanker(
    objective="lambdarank",
    n_estimators=600,
    learning_rate=0.05,
)
ranker.fit(
    X, y,                 # y: 0 ignored, 1 clicked, 2 carted, 3 bought
    group=rows_per_query, # ◀── which rows belong to the same query
)
```

`group` is the argument that makes it ranking. **Products are only compared with other products returned for the same query.** And note `y`: graded, so a purchase counts for more than a click.

### What it looks at

The features fall into four families, and naming the families is more useful in an interview than listing forty of them:

```
QUERY × PRODUCT   does this match what was asked?
                  bm25 on title, vector similarity,
                  capacity matches, brand matches

PRODUCT           is it any good?
                  rating, review count, return rate, price

HISTORY           do people who search this want this?
                  purchases for this query, click rate

CONTEXT           does it work for Sunita, now?
                  deliverable tomorrow to 560038, their price band
```

The first family should dominate. **A ranker that leans too hard on the second will show a wonderful, bestselling rice cooker to someone who asked for a pressure cooker.**

### Why trees, and why not a language model?

A fair question in 2026. **A transformer that reads the query and the product text together, a cross-encoder, is better at pure text relevance.** It is also much more expensive per product. A common arrangement uses both: the cross-encoder scores the top 50 offline for popular queries, or online on a GPU, **and its score becomes one more feature for the trees.** The trees remain good at mixing text with price, stock and delivery time, and they are fast on a CPU.

### The serving path

```python
async def search(raw: str, user: User) -> list[Product]:
    q = understand(raw)
    candidates = await retrieve(q)                  # ~2,000   30 ms
    short = first_stage(q, candidates, keep=200)    #   200    10 ms
    X = await features.batch(q, user, short)        #          25 ms
    scores = ranker.predict(X)                      #          45 ms
    ordered = [short[i] for i in np.argsort(-scores)]
    return apply_rules(ordered)[:10]                # stock, policy
```

And the fallback, if the ranker times out: **return the first-stage order.** Sunita gets slightly worse results instead of a spinner.

### Reading the diagram

The change line says **two-stage ranking**, and two boxes have appeared: **first-stage rank** and **learned ranker.** **Write the number of products on each arrow from left to right.** Then ask what the last box would cost if the one before it were deleted, and you have the justification for the one before it.

### What an interviewer will push on

*"How do you rank 2,000 retrieved results within 300 ms?"* In stages. A cheap score on a dozen features cuts to about 200, then a learning-to-rank model such as LambdaMART, with query-product match, quality, historical and context features, orders those. I'd train it with graded labels grouped by query, measure how much of the full ranker's top ten survives the first stage and fall back to the first-stage order on timeout.

> **New words**
> - **Learning to rank:** training a model to order results for a query, using comparisons within that query's results.
> - **LambdaMART:** a learning-to-rank method based on gradient-boosted trees that weights errors by their effect on ranking quality.
> - **First-stage ranker:** a cheap model that shortlists candidates for the main ranker.

### Check yourself

**1. A ranking model takes 0.5 ms per item and has 60 ms. How many items can it score?**
120, so the previous stage should deliver roughly that many.

**2. Why are training rows grouped by query for a ranking model?**
Relevance is relative to a query. The model should learn to order products that competed for the same search, and comparing a cooker for one query with a phone case for another is meaningless.

## 4
### The product that was good because it was first

The ranker needs labels: for millions of queries, which products were the right answers? **The obvious source is free and enormous. The app logs what people clicked.**

So the team trains on clicks. Six months later, an analyst notices something about the query *mixer grinder.* **The top result has been the same product for five months. It has a 3.1-star rating and reviews that mention smoke.**

Follow how it got there:

```
July      a sale puts it at position 1 for a week
          position 1 gets 34% of all clicks for any query
August    the ranker retrains: "lots of clicks for this query.
          excellent result." keeps it at 1
September it is at 1, so it gets 34% of clicks
October   the ranker retrains: "lots of clicks. excellent." 
...
```

The sale ended in July. **Everything since has been the system citing itself.** That is the first half of the summary: clicks lie about relevance, because position drives clicks.

### How much position matters

The size of the effect surprises people. Take one result, change nothing about it and move it:

```
same product, same query, shown at

position 1    ████████████████████  34%  click rate
position 2    ██████████            17%
position 3    ██████                10%
position 5    ███                    5%
position 10   █                      2%
```

**Seventeen times more clicks for being first.** A label that varies this much for reasons unrelated to the product is not a measurement of the product.

And there are other distortions riding along. **A misleading photo gets clicks. A suspiciously low price gets clicks.** A product nobody was ever shown gets none, and is recorded, in effect, as irrelevant.

### Three sources of truth

No single source of labels is good enough. The second half of the summary names the usual mix: **judged pairs, debiased clicks and a little randomisation.** Each covers a weakness of the others.

### Source 1: people who look

Pay trained raters to read a query and a product and grade the match, against written guidelines:

```
query: "pressure cooker 3 litre induction"

Hawkins 3 L, induction base          3  perfect
Prestige 3 L, gas only               1  wrong: not induction
Hawkins 5 L, induction base          1  wrong size
Gasket for 3 L cooker                0  irrelevant
```

**No position bias, no clickbait, and they understand that "gas only" is disqualifying.** The limits are cost, at perhaps ₹8 a judgement, and scale: you might afford half a million, against billions of clicks. **So judgements anchor the model on what relevance means, and serve as the test set.**

### Source 2: clicks, corrected

Keep the clicks, and remove the part that position explains. **If a click at position 10 is seventeen times harder to get than a click at position 1, then it is seventeen times more impressive, so weight it accordingly:**

```python
# probability a user examines each position, estimated from experiments
EXAMINED = {1: 1.00, 2: 0.55, 3: 0.38, 5: 0.21, 10: 0.06}

def weight(click) -> float:
    w = 1.0 / EXAMINED[click.position]
    return min(w, 10.0)          # cap: one stray deep click
                                 # shouldn't dominate training
```

This is **inverse propensity weighting.** On the two products:

```
                    position   raw clicks   weighted
smoky mixer            1         3,400       3,400 × 1.0  =  3,400
a better mixer         5           900         900 × 4.8  =  4,320  ◀──
```

**The better mixer comes out ahead**, where the raw counts had it losing four to one.

Better still, use the stronger signals. **A purchase that wasn't returned says far more than a click.** A click followed by a return to the results in four seconds says the opposite of a click.

```python
def label(e) -> int:
    if e.bought and not e.returned:  return 3
    if e.added_to_cart:              return 2
    if e.clicked and e.dwell_s > 15: return 1
    return 0
```

### Source 3: a little chaos

The weights above used `EXAMINED`, the probability that each position is looked at. **Where do those numbers come from?** You can't read them off the logs, since good products and high positions are tangled together.

You measure them, by untangling them on purpose. **For a tiny share of searches, swap two results at random:**

```python
def maybe_randomise(results: list[int]) -> tuple[list[int], bool]:
    if random.random() > 0.005:             # 99.5% of searches: untouched
        return results, False
    out = results.copy()
    i, j = random.sample(range(min(10, len(out))), 2)
    out[i], out[j] = out[j], out[i]
    return out, True                        # flag it in the log
```

Now the same product has been seen at position 2 and at position 7 for reasons that have nothing to do with its quality, **and the difference in its click rate is pure position effect.** It costs a slightly worse page for one search in two hundred, and it is the foundation under source 2.

### Put together

| Source | Volume | Bias | Cost | Role |
|---|---|---|---|---|
| **Human judgements** | Thousands to lakhs | Low | High | Define relevance. **Test set** |
| **Debiased clicks and purchases** | Billions | Moderate, after correction | Free | **Bulk of training** |
| **Randomised traffic** | Small | **Very low** | A little conversion | Estimate propensities. Honest evaluation |

### Position must be logged

A practical consequence, and easy to miss until it is too late. **None of this is possible unless every impression was logged with the position it was shown at**, whether it was actually scrolled into view and whether that search was randomised. It can't be reconstructed afterwards.

```json
{"q": "mixer grinder", "pid": 77120, "position": 5, "visible": true,
 "clicked": true, "dwell_s": 41, "bought": true, "randomised": false}
```

`visible` matters. **A product at position 30 that was never on screen wasn't rejected by anyone**, and must not become a negative example.

### Reading the diagram

Two boxes have appeared, **clicks + positions** and **judgements**, both with arrows into the learned ranker, plus an arrow from the ranker into the clicks box. **That last pair of arrows forms a loop. Trace the smoky mixer around it twice.** Then point at the box that can break the loop, because nothing the ranker does can influence what is in it.

### What an interviewer will push on

*"Can you train a search ranker on click logs?"* Yes, with corrections. Clicks are heavily driven by position, so I'd weight them by inverse examination propensity, estimated from a small amount of randomised traffic, and use purchases and dwell as graded labels. Human relevance judgements anchor the definition of relevance and form the evaluation set. Without this, the ranker learns to reproduce its own past ordering.

> **New words**
> - **Position bias:** the tendency of results to be clicked because of where they appear.
> - **Inverse propensity weighting:** weighting each observation by the inverse of the probability that it could have been observed.
> - **Relevance judgement:** a human-assigned grade for how well a result answers a query.

### Check yourself

**1. Result A got 500 clicks at position 1 (examined 100% of the time) and result B got 150 clicks at position 6 (examined 15% of the time), with equal impressions. Which looks better after correction?**
B. Its corrected count is 150 / 0.15 = 1,000, against 500 for A.

**2. Why cap inverse propensity weights?**
Deep positions have very small propensities, so a single accidental click there would get an enormous weight and add a lot of noise to training. Capping trades a little bias for much lower variance.

## 5
### Head and tail

Pull one day of queries from the logs and sort them by how often each was typed. **The shape is the most important fact about search traffic:**

```
query                                  times today
─────────────────────────────────────  ───────────
iphone 17                                  412,000  ┐
earbuds                                    288,000  │  HEAD
power bank                                 201,000  │  10,000 queries
...                                                 ┘  = 45% of traffic

3 litre pressure cooker induction            2,400  ┐
steel tiffin 3 tier                          1,100  │  TORSO
...                                                 ┘  = 25% of traffic

thing to make idli                               4  ┐
left handed scissors for tailoring               2  │  TAIL
amma's bp machine cuff big size                  1  │  millions of queries
rainproof cover for activa seat maroon           1  ┘  = 30% of traffic
```

A few queries are typed hundreds of thousands of times. **Millions of queries are typed once, ever.** Every day, something like one query in seven has never been seen by the system before.

These two ends need completely different treatment, and a design that only thinks about the average will be mediocre at both.

### The head is easy

For `earbuds`, we know almost everything. **288,000 people searched it today and told us, with their purchases, what the right answers are.** The historical features from step 3, *how often is this product bought for this query*, are superb here.

It is also wastefully repetitive. **We are running retrieval and a 300-feature ranker 288,000 times a day to produce nearly the same ten products.** So cache it, the second half of the summary:

```python
async def search(q: Query, user: User) -> list[int]:
    key = f"{q.text}|{q.filters_key()}|{user.region}"

    ids = await cache.get(key)
    if ids is None:
        ids = await full_pipeline(q, user, top=200)
        await cache.set(key, ids, ttl=300)

    return personalise(filter_in_stock(ids), user)[:10]
```

Three details in those few lines:

- **The key includes region**, since what can be delivered in Guwahati differs from Mumbai
- **A top 200 is cached, and not the final ten**, so a light per-user re-order can still happen
- **Stock is checked after the cache.** A five-minute-old ranking is fine. A five-minute-old claim that something is available is not

The top 10,000 queries are 45% of traffic. **Caching them removes about 40% of the ranking load**, and makes the most common searches the fastest.

### The tail is where search is won

Now take `rainproof cover for activa seat maroon`, typed once. **What do the historical features say?**

```
purchases for this query:     0
click rate for this query:    —
times this query was seen:    0
```

Nothing. The features the ranker likes best are empty. **For the tail, it has to work from the text of the query and the text of the products**, which is the first half of the summary: semantic matching carries the tail.

So the things that matter here are different:

**Vector retrieval**, from step 2. It doesn't care whether the query has been seen before. It will find *waterproof scooter seat cover.*

**Query understanding.** Recognising `activa` as a scooter model and `maroon` as a colour turns a strange sentence into a category, a compatibility and an attribute.

**Text-match features that generalise.** *Share of query terms present in the title* and *semantic similarity* mean the same thing for a query seen once as for one seen a million times.

### Borrow history from a neighbour

One technique is worth naming, because it gives the tail some of the head's advantage. **A rare query is often a rare way of saying a common thing.** Embed it, find the nearest popular queries and use their history:

```python
def borrowed_signal(q: Query, pid: int) -> float:
    neighbours = query_index.search(embed(q.text), k=5, min_sim=0.85)
    if not neighbours:
        return 0.0
    num = sum(sim * stats.purchase_rate(nq, pid) for nq, sim in neighbours)
    return num / sum(sim for _, sim in neighbours)
```

```
"presure cooker 3ltr for induction stove"   seen once
      ≈  "3 litre pressure cooker induction"   seen 2,400 times  (sim 0.95)
      → inherits its purchase data
```

### When there is nothing

Some tail queries retrieve nothing good, and the design needs an answer for that too. **An empty page is the worst outcome in search**, and there is a sequence of things to try first:

```python
async def with_fallbacks(q: Query) -> Result:
    hits = await retrieve(q)
    if len(hits) >= 10:
        return Result(hits)

    if q.filters:                                   # 1. relax the filters
        hits = await retrieve(q.without_weakest_filter())
        if hits:
            return Result(hits, note="Showing results without the colour filter")

    similar = await vectors.search(embed(q.text), min_sim=0.6)
    if similar:                                     # 2. closest things
        return Result(similar, note="No exact matches. These are close")

    return Result([], suggest=related_searches(q))  # 3. help them rephrase
```

Note the `note`. **When the system has changed the question, it says so.** Silently showing blue seat covers to someone who asked for maroon feels broken. *No maroon ones, here are others* feels helpful.

### Evaluate them separately

One methodological point follows from the shape of the traffic. **An average over all searches is dominated by the head.** You can make the tail much worse and see the overall metric rise.

```
purchase rate after search      before   after change
all traffic                     11.2%    11.6%   ▲  "ship it"
  head                          16.4%    17.5%   ▲
  torso                         10.1%    10.2%   
  tail                           5.8%     4.1%   ▼▼  ◀── 30% of searches
```

So every dashboard and every experiment in search is **sliced by head, torso and tail.**

### Reading the diagram

No new boxes, which is a point in itself: **the same pipeline serves both ends, and different boxes do the work.** Send `earbuds` through and say which boxes are barely touched on a cache hit. Then send the maroon seat cover through and say which box is doing nearly all the useful work, and which training signal is empty.

### What an interviewer will push on

*"How do you handle queries you've never seen?"* They have no behavioural features, so they rely on semantic retrieval, query understanding and text-match features, plus borrowing statistics from similar popular queries. If results are thin, relax filters or show close matches and say so. Separately, head queries are cached. And I'd always evaluate head and tail separately, since averages hide tail regressions.

> **New words**
> - **Head / torso / tail:** the most frequent queries, the moderately frequent ones and the very large number of rare ones.
> - **Query relaxation:** broadening a query, for example by dropping a filter, when it returns too few results.

### Check yourself

**1. A new ranker relies heavily on historical click rate for the query–product pair. Which traffic is most at risk?**
The tail. For rare or new queries that feature is empty, so a model that leans on it has little to rank with.

**2. Search results for popular queries are cached for five minutes. What should be checked after reading from the cache?**
Things that must be current and can change within minutes, chiefly availability, and price if it is shown.

## 6
### "I tried it and it feels better"

A data scientist has a new ranker. They show it to the team by typing six searches into a demo, and on all six it looks better. **Should it replace the thing that handles 60 million searches a day?**

Six searches chosen by the person who built it is not evidence. This step is about what is, and it comes as three gates of increasing cost and increasing honesty: **a golden set, then interleaving, then an A/B test.**

### Gate 1: a golden set and a number

Build a fixed set of, say, 5,000 real queries, drawn from head, torso and tail, **each with human relevance grades on its candidate products.** Now any ranker can be run over it in ten minutes. You need one number that says how good an ordering is.

The standard number is **NDCG**, and it is much less scary than its name. Build it in three moves, using Sunita's query and the first five results from a ranker:

**Move 1. Add up the relevance of what was shown.** Grades from 0 to 3:

```
position   product                     grade
    1      Hawkins 5 L induction         1
    2      Hawkins 3 L induction         3
    3      Prestige 3 L induction        3
    4      Gasket                        0
    5      Prestige 3 L, gas only        1
```

**Move 2. Discount by position**, because a perfect result at 5 is worth less than at 1. Divide each grade by `log₂(position + 1)`:

```
1/1.00 + 3/1.58 + 3/2.00 + 0/2.32 + 1/2.58
= 1.00 + 1.90   + 1.50   + 0      + 0.39     =  4.79   DCG
```

That is the discounted cumulative gain.

**Move 3. Divide by the best possible.** 4.79 means nothing alone. Sort the same five products perfectly, 3, 3, 1, 1, 0, and compute it again:

```
3/1.00 + 3/1.58 + 1/2.00 + 1/2.32 + 0
= 3.00 + 1.90   + 0.50   + 0.43          =  5.83   ideal DCG

NDCG = 4.79 / 5.83 = 0.82
```

**1.0 is a perfect ordering.** This ranker scored 0.82, and the main thing it got wrong, the 5-litre cooker at number 1, cost it most. In code:

```python
import math

def dcg(grades: list[int]) -> float:
    return sum(g / math.log2(i + 2) for i, g in enumerate(grades))

def ndcg(grades: list[int], k: int = 10) -> float:
    ideal = dcg(sorted(grades, reverse=True)[:k])
    return dcg(grades[:k]) / ideal if ideal else 0.0
```

(Many implementations use `2^grade − 1` as the gain, to reward perfect results more. The idea is the same.)

This gate is fast and free, so **it runs on every change, in CI.** What it can't tell you is whether people will buy more.

### Gate 2: interleaving

The next question is *do real users prefer it?* The obvious test is an A/B, which needs weeks. **There is a much faster one, specific to ranking, and it is rather elegant.**

It is a blind taste test. **Take the old ranker's results and the new ranker's results for the same search, and shuffle them into one list**, taking turns like two captains picking a team. Show that list. Then see whose picks get clicked.

```
old ranker: A B C D        new ranker: C E A F

interleaved page          contributed by
  1.  C                       new
  2.  A                       old
  3.  E                       new       ◀── Sunita buys this
  4.  B                       old
  
one point to the new ranker
```

```python
import random

def interleave(a: list, b: list, k: int = 10):
    out, team = [], {}
    while len(out) < k:
        order = [(a, "old"), (b, "new")]
        random.shuffle(order)               # fair about who goes first
        added = False
        for ranked, name in order:
            pick = next((x for x in ranked if x not in team), None)
            if pick is not None and len(out) < k:
                out.append(pick)
                team[pick] = name
                added = True
        if not added:
            break
    return out, team
```

Why this is so efficient: **the same person, in the same moment, with the same intent and the same amount of money, is choosing between the two rankers.** In an A/B test, most of the noise is the difference between people. Here there isn't any. Interleaving typically needs **one or two orders of magnitude less traffic** to tell which ranker is preferred. A day or two.

### Gate 3: an A/B test

Interleaving says which is preferred. **It can't say what happens to the business**, because nobody experienced the new ranker's whole page. So the survivor gets a proper experiment, with success metrics agreed in advance:

```
new ranker, 5% of users, 3 weeks

                              control   treatment
PRIMARY
  searches ending in purchase  11.2%     11.7%    +4.5%  ✓ 
GUARDRAILS
  returns                       6.1%      6.0%           ✓
  p95 latency                  248 ms    261 ms   < 300  ✓
  zero-result rate              2.4%      2.3%           ✓
  tail purchase rate            5.8%      5.9%           ✓

decision: ship
```

### The three together

| | **Golden set + NDCG** | **Interleaving** | **A/B test** |
|---|---|---|---|
| Answers | Is the ordering better by our definition? | Do users prefer it? | **Do outcomes improve?** |
| Takes | 10 minutes | 1–2 days | 2–4 weeks |
| Users exposed | None | Few | Many |
| Kills | Broken and obviously worse ideas | Ideas that look good on paper only | Ideas that don't help the business |
| Run it | **On every change** | On candidates | On finalists |

Cheap and fast first. **Of twenty ideas, perhaps six pass the first gate, three pass the second and one or two ship.** That ratio is normal.

### Early warnings

The callout on this step names two numbers that deserve a permanent place on the wall: **zero-result rate and reformulations.**

**Zero-result rate** is the share of searches that return nothing. **Reformulation rate** is the share where the person immediately searches again with different words:

```
09:14:02  "idli maker"           no click
09:14:11  "idli steamer"         no click
09:14:25  "idli stand steel"     click, bought

two reformulations. the third search succeeded,
and the first two were failures nobody reported
```

Both move **within hours** of something breaking, long before purchase numbers do, and they need no labels at all. A deploy that quietly broke spelling correction shows up as a jump in both by lunchtime.

### Reading the diagram

The boxes are unchanged, so use them to place the three gates. **Which box's output does NDCG grade? Which box do you need two copies of to interleave?** Then imagine somebody deploys a bug in query understanding that drops the last word of every query, and say which of the measurements in this step would be first to notice.

### What an interviewer will push on

*"How do you know a new ranking model is better?"* Three stages. Offline, NDCG on a golden set with human judgements, sliced by head and tail. Then interleaving on live traffic, which detects preference with far less traffic than an A/B because each user compares both. Then an A/B test on purchase or success rate with guardrails on latency and returns. Zero-result and reformulation rates are monitored continuously.

> **New words**
> - **NDCG:** normalised discounted cumulative gain, a score from 0 to 1 for how close a ranking is to the ideal ordering, weighting top positions more.
> - **Interleaving:** an online test that mixes results from two rankers into one list and attributes clicks to whichever ranker contributed them.
> - **Reformulation:** a user rewording a query shortly after searching, often a sign the first results failed.

### Check yourself

**1. A ranker returns three results with grades [0, 3, 2]. Is its DCG higher or lower than for the order [3, 2, 0]?**
Lower. The same grades appear, but the best results are at more heavily discounted positions.

**2. Why does interleaving need so much less traffic than an A/B test?**
Each search compares both rankers for the same user with the same intent, which removes the large variation between users that an A/B test has to average out.

## 7
### "Why isn't my product showing?"

A message lands in the search team's channel from the head of kitchen appliances, with a screenshot and some capital letters:

> We have 40,000 units of the new Hawkins 3L induction cooker in the warehouse. Someone searched **"3 ltr cooker induction"** and it is NOWHERE. Why?

Without the right tooling, this is two days of an engineer's life. **It could be any of nine things.** Perhaps it was never indexed. Perhaps it was indexed and not retrieved. Perhaps retrieved and cut, or ranked 40th, or removed by a stock rule. **"Search is bad" is not a diagnosis, because search is six systems in a row.**

That is the summary of this last step: log every stage, because you need to see where a result was lost.

### Follow one product through

With stage logging, the engineer types one command and reads the answer:

```
$ search-explain "3 ltr cooker induction" --product 551209

product 551209  Hawkins Contura 3L Induction

1  query understanding    text:       "3 ltr cooker induction"
                          category:   electronics/cooktops      ◀── !!
                          attributes: induction=true
2  filter                 product category is cookware/pressure-cookers
                          EXCLUDED by category filter           ✗
3  lexical retrieval      not reached
4  vector retrieval       not reached
5  first-stage rank       not reached
6  learned ranker         not reached
7  rules                  not reached

lost at: stage 2
```

**Twenty seconds.** The query classifier saw *cooker* and *induction* and decided this person wanted an induction cooktop. It then filtered to cooktops, and every pressure cooker in the catalogue was excluded before retrieval began.

Notice where the problem was **not.** It was not the ranker. An engineer without this trace might have spent a month improving the ranking model, **which never saw the product.**

### What to log

The trace is possible because each stage records what it received, what it passed on and why:

```python
@dataclass
class StageTrace:
    name: str
    took_ms: float
    in_count: int
    out_count: int
    detail: dict              # stage-specific: parsed query, scores, ...

async def search(raw: str, trace: Trace) -> list[int]:
    with trace.stage("understand") as s:
        q = understand(raw)
        s.detail = q.as_dict()

    with trace.stage("retrieve") as s:
        ids = await retrieve(q)
        s.out_count, s.detail = len(ids), {"ids": ids}

    with trace.stage("first_stage") as s:
        short = first_stage(q, ids)
        s.in_count, s.out_count, s.detail = len(ids), len(short), {"ids": short}

    with trace.stage("rank") as s:
        ordered, scores = rank(q, short)
        s.detail = {"ids": ordered, "scores": scores}

    with trace.stage("rules") as s:
        final, removed = apply_rules(ordered)
        s.detail = {"removed": removed}    # {pid: "out_of_stock"}

    return final[:10]
```

The last one is worth copying. **Every rule that removes a product records its reason.** A great many "why isn't it showing?" tickets are answered by the word `out_of_stock`.

### Where products get lost

With traces on a sample of traffic, you can ask the question in bulk. Take searches where the person eventually bought something after rephrasing, **and ask where that product was lost on their first try:**

```
4,000 failed first searches, last week: where was the right product lost?

query understanding     ███████████████  37%   wrong category, bad spelling fix
not retrieved           ████████         21%   missing synonyms, thin titles
filtered by rules       █████            12%   stale stock data
cut in first stage      ██                6%
ranked below 10th       ██████           17%   
not in the index yet    ███               7%   indexing lag
```

Read the top bar and the second callout on this step makes itself: **fixing query understanding often beats a better ranker.** The ranking model, the glamorous part, is responsible for 17%. A classifier confusing cookers with cooktops, a synonym list without *kadhai* and a spell-checker that "corrects" *Milton* to *million* are responsible for far more, **and each takes days to fix.**

This chart is also how you decide what the team does next quarter.

### Fixing the cooker

The fix for the ticket has three parts, and the third is the one that is usually skipped:

```
1. NOW        add an override: "cooker induction" → no category filter
2. THIS WEEK  retrain the classifier with these queries, and apply a
              category filter only above 0.9 confidence
3. FOREVER    add "3 ltr cooker induction" to the golden set, with
              551209 graded 3
```

The third turns an incident into a test:

```python
@pytest.mark.parametrize("query, must_appear", [
    ("3 ltr cooker induction", 551209),
    ("thing to make idli", 40511),
    ("milton bottle 1 litre", 88014),
])
def test_known_regressions(query, must_appear):
    assert must_appear in search(query)[:10]
```

Next year, when someone retrains the classifier, **this stops the same ticket from being filed twice.**

### What it costs

Full traces with every candidate id for 60 million searches a day would be expensive. So:

- **Counts and timings for every search.** Cheap, and enough for dashboards
- **Full traces for a 1% sample**, kept for two weeks
- **Full traces on demand**, for any query, via a debug flag. That is what answers the capital letters
- Queries are personal data, so traces have access control and a retention limit

### When a stage fails

The same stage boundaries give you the degradation plan. **Each stage has a deadline and something sensible to do without it:**

| If this is slow or down | Do this |
|---|---|
| Query understanding | Search with the raw text, no filters |
| Vector index | Lexical results only |
| Learned ranker | First-stage order |
| Feature store | Rank on text features only |
| Everything but the inverted index | **Keyword search sorted by sales. Still a search engine** |

Sunita never sees an error page. On the worst day, they see the search of ten years ago.

### The whole answer, in one minute

> "I'd parse the query into category and attributes, retrieve from an inverted index and a vector index in parallel, cut to 200 with a cheap score and order those with a learning-to-rank model. Labels are purchases and position-debiased clicks, anchored by human judgements. Head queries are cached and the tail leans on semantic matching. Changes pass NDCG, interleaving and an A/B test. Every stage is traced, so when a result is missing I can see where it was lost, which is very often query understanding."

### Reading the diagram

The finished system. **Take the Hawkins cooker and lose it five different ways, once in each of five different boxes. For each, write the one line of a trace that would tell you so.** If you can do that, you can debug this system, and in an interview that is more convincing than any choice of model.

### What an interviewer will push on

*"A product that should obviously rank first for a query doesn't appear. Walk me through debugging it."* I'd follow it through the stages using a trace: is it indexed, what did query understanding produce, did either retriever return it, did it survive the first stage, what score did the ranker give it and did a rule remove it. Then fix the stage that lost it and add the case to the golden set. In aggregate, I'd chart losses by stage to prioritise work.

> **New words**
> - **Stage trace:** a record of what each stage of a pipeline received, produced and decided for a request.
> - **Regression test set:** known cases that once failed, kept so that the failure is caught if it returns.

### Check yourself

**1. A product appears in retrieval results and not in the top 200 after the first stage. Would retraining the learned ranker help?**
No. The learned ranker never sees it. The first-stage score or its cut-off is what needs attention.

**2. After a deploy, the zero-result rate doubles and ranking metrics on the golden set are unchanged. Where would you look first?**
Query understanding, filters or indexing, the stages that decide whether anything is retrieved. The golden-set ranking evaluation may bypass them.

**3. A team proposes spending two quarters on a transformer ranker. What would you want to see first?**
A breakdown of where failed searches lose the right result. If most losses are in query understanding or retrieval, the ranker is the wrong investment.
