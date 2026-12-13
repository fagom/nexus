## Questions to ask first

What is searched, what does success look like for a query, what behaviour data exists, and what latency remains after retrieval?

## Requirements

"Design ranking for product (or app, or document) search." Unlike a feed, there is an explicit **query**, so relevance comes first and personalisation second.

**Functional:** understand the query; retrieve; rank by relevance and value; filters and facets.

**Non-functional:** p99 around 200 ms; handle head and tail queries; explainable enough to debug.

## The funnel

1. **Query understanding:** spelling, segmentation, synonyms, intent and entities.
2. **Retrieval:** inverted index plus vector search.
3. **First-stage ranking:** cheap score on thousands.
4. **Second-stage ranking:** a learned model on hundreds.
5. **Re-ranking:** diversity, business rules, ads.

## Learning to rank

| Approach | Learns |
|---|---|
| Pointwise | each document's relevance on its own |
| Pairwise | which of two should be higher |
| Listwise | the quality of the whole order |

**LambdaMART**, gradient-boosted trees trained with gradients weighted by how much swapping two results would change the ranking metric, remains a strong baseline. Neural rankers and cross-encoders add semantic matching at higher cost.

## Labels

- **Human judgements** on a graded scale: clean, slow, expensive.
- **Clicks and purchases:** plentiful and biased. Position bias dominates: model the probability a result was examined, or interleave and randomise a little to estimate it.
- **LLM judgements:** a scalable addition; calibrate against humans.

## Metrics

**NDCG@k** rewards relevant items near the top with graded relevance. MRR suits "find one thing". Online: success rate, reformulations, time to success, purchases, and abandonment. Zero-result rate is its own alarm.

## Features

Text match (BM25 per field), embedding similarity, item quality and popularity, freshness, price and availability, user affinity, query–item historical engagement. Historical engagement is powerful and self-reinforcing: new items never accumulate it without exploration.

## Numbers

10k queries/s. A cross-encoder over 200 candidates is 2M pair scores a second: hundreds of GPUs unless you apply it only to the top 50, or distil it.

## API and data model

```
search(q, filters, user, page) → results + facets
judgement(query, doc, grade)   impression(query, doc, position, clicked, purchased)
```

## Deep dive: head and tail

A small number of queries make most traffic: cache their results and tune them directly. The long tail has no click history, so it relies on text and semantic matching; this is where embeddings earn their cost.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Bad synonym rule | irrelevant results | test sets per rule |
| Index lag | sold-out items shown | filter availability at serve |
| Click feedback loop | rich get richer | debiasing, exploration |
| Model timeout | no ranking | first-stage order |
| Spam listings | gamed results | quality and integrity signals |

## Rollout, operations and cost

Keep a golden set of queries with expected results and run it on every change. Use **interleaving** to compare two rankers with far less traffic than an A/B test, then confirm with A/B. Cost is rerank inference; cache head queries.

## Going deeper: query understanding pays

Much perceived "bad ranking" is bad understanding: "apple charger" matching fruit, or a misspelled brand. Classify intent and category first and restrict retrieval. It is cheap, debuggable and often a bigger win than a better model.

## Interview pacing

Clarify what is being searched and what success is, then funnel, labels and bias, metrics, then deep-dive where asked.

## Worked design: app store search

Query "photo editor". Understanding marks a category intent. Lexical retrieval over name, subtitle and description returns 800 apps; vector retrieval adds 200 that never use the words. A cheap score using text match and popularity keeps 200. The ranker adds ratings, crash rate, retention after install, freshness and the user's platform and language. Re-ranking limits near-duplicates from one publisher and inserts labelled ads.

## Debiasing clicks concretely

Model P(click) = P(examined at this position) × P(relevant). Estimate the examination probability by occasionally swapping adjacent results for a small share of traffic, then weight training examples by its inverse. Clip large weights, which otherwise make training unstable.

## Freshness of the index

Price and stock change by the minute; descriptions rarely do. Update volatile fields in a side store read at ranking time instead of reindexing documents.

## Debugging a bad result

Interviewers like to ask what you do when a specific query returns nonsense. Work through the stages for that query. Was the query understood: spelling, segmentation, language, entities? Was the right document retrieved at all, and if not, is it missing from the index, filtered out, or ranked below the cut by lexical scoring? If it was retrieved, what did each ranker score it, and which features drove the difference from the winner? A debugging tool that shows all of this for one query and one document is among the most valuable things a search team builds.

Fix at the right level. A synonym or spelling rule repairs one class of query quickly; a training data change repairs the underlying pattern. A growing pile of hand rules eventually fights the model, so give rules an owner and an expiry and measure whether each still helps.

## Offline evaluation you can trust

Click-based labels reflect what the old system showed. A new ranker that surfaces good documents never shown before will look worse offline, because they have no clicks. Keep a set of human-judged query–document pairs, sampled across head, torso and tail and refreshed regularly, and judge the unlabelled results that a candidate model brings to the top. Report NDCG by query segment, since a global average hides a model that improved popular queries and broke rare ones. For online comparison, interleaving two rankers' results in one list detects preference with far less traffic than a split test, though it cannot measure session-level effects.

## Latency and degradation

Retrieval fans out to every index shard, so the slowest shard sets the latency. Use hedged requests to a replica after a delay, set a deadline and return partial results with the shards that answered, and keep shards balanced. When overloaded, degrade in order of cost: skip the neural re-ranker, rank fewer candidates, serve cached results for head queries. A slightly worse ranking served on time beats a perfect one that times out.

## Abuse

Anything that ranks by behaviour or content will be gamed: keyword stuffing, fake clicks, networks of pages linking to each other, listings copying a popular title. Discount behaviour from suspicious traffic, use quality signals that are expensive to fake, and watch for sudden unexplained climbs. Treat this as a permanent part of the system, with its own metrics.

## Arguing lexical against semantic

Lexical retrieval is precise on names, codes and rare words, is cheap, and can explain itself. Embedding retrieval handles paraphrase and vocabulary mismatch and can return confidently unrelated items. Running both and merging is the usual answer. Say what you would measure to justify the second index, which is recall on queries where lexical retrieval fails, and what it costs in memory and index freshness.

## Harder follow-ups, answered

**Your new ranker wins offline and loses online. Why?** Several candidates. Offline labels come from the old system's clicks, so they reward agreeing with it. Offline metrics ignore latency, and a slower model loses sessions. Features computed offline may differ from those served. The offline set may over-represent head queries while users feel the tail. Check in that order: compare served and training feature values, look at latency, then slice the online result by query frequency and type.

**How would you handle a query never seen before?** Behavioural features are empty, so the model must rely on text match, semantic similarity, document quality and freshness. Make sure training includes such examples, for instance by randomly masking behavioural features, or the model will treat their absence as a bad sign. Query rewriting can also map a rare query onto a known one, with the risk of changing its meaning; keep the original results blended in.

**How do you add personalisation without breaking relevance?** Treat it as a small set of features with bounded influence, applied mostly to ambiguous queries. A precise query for a named document should return the same first result for everyone. Measure with a relevance guardrail on judged queries, and offer the user a way to switch it off.

**What would you build first for a new product?** Lexical retrieval with good text analysis, a hand-tuned scoring function, logging of impressions and clicks, and a judged query set. A learned ranker comes after there is data to learn from.

## The two-minute answer

"Ranking is a funnel. Understand the query, retrieve candidates from a lexical index and often an embedding index, rank thousands cheaply, rank hundreds with a learned model using text, document quality, behaviour and context features, then apply diversity and business rules. Labels come from clicks corrected for position, plus human judgements, which I trust for what the old system never showed. I report NDCG by query segment offline and confirm online, with latency as a guardrail. Head queries have behaviour data; tail queries depend on text and semantics. Shards answer in parallel under a deadline, and the system degrades by skipping the expensive stages. A debugging view that explains one document's score for one query is essential. Spam resistance and judged-set freshness are ongoing work, not launch tasks."

## Follow-up questions

**Personalise or not?** Lightly, after relevance; surprising reordering of exact matches frustrates.

**Multilingual?** Multilingual embeddings plus per-language lexical analysis.

**How do you debug one bad result?** Log each stage's candidates and scores so you can see where it was lost or boosted.
