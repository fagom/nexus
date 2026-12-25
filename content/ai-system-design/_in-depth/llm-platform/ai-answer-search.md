## Questions to ask first

Which queries should be answered, how fresh must answers be, what is the cost budget per query and which topics should be declined?

## Requirements

"Design an AI answer engine over the web": type a question, get a cited, up-to-date answer within a couple of seconds.

**Functional:** understand the query; retrieve from the web; write an answer with citations; follow-up questions.

**Non-functional:** first words in about a second; fresh for news; accurate with verifiable citations; cost per query low enough for free use.

## Numbers

10k queries/s. Each with 8k tokens of retrieved context and 500 of answer: 80M input and 5M output tokens a second. That is an enormous fleet, so **cost per query** shapes everything: caching, small models where possible, tight context.

## Architecture

1. **Query understanding:** rewrite with conversation context, split into sub-queries, decide whether an answer is even wanted (navigational queries are not).
2. **Retrieval:** the web index (lexical plus vector) and fresh sources.
3. **Ranking:** cascade of cheap then expensive rankers over passages.
4. **Context assembly:** dedupe, diversify sources, keep passages with their URLs.
5. **Generation:** streamed, citing passage ids.
6. **Verification and safety:** check claims and policy.

## Latency budget

Rewrite 100 ms, retrieval 200 ms in parallel, ranking 150 ms, prefill 300 ms, then stream. Show sources as soon as retrieval finishes; it improves perceived speed. Speculatively start retrieval while the rewrite runs.

## Deep dive 1: retrieval quality

The answer cannot be better than the passages. Use hybrid retrieval, then a cross-encoder rerank, source authority signals, and freshness boosting for time-sensitive queries. Deduplicate syndicated copies, or five citations are one source. For multi-part questions, retrieve per sub-query and allow a second round if something is missing.

## Deep dive 2: grounding and citations

Give each passage an id; instruct the model to cite ids and to say when the sources do not answer. Then verify: does the cited passage support the sentence? A small entailment model can check after generation and remove or flag unsupported claims. Never render a URL the retrieval did not return, which stops invented links.

## Deep dive 3: cost

- **Cache** answers for popular queries with a lifetime tied to how fast the topic changes; cache retrieval results separately.
- **Route:** small model for simple factual queries, larger for synthesis.
- **Skip generation** where a result list is better.
- Trim passages to the relevant sentences.

Semantic caching (reuse for similar queries) saves more and risks wrong answers; use it only with a strict threshold.

## Deep dive 4: adversarial web

Pages try to manipulate answers, including hidden instructions. Treat page text as data: the generator has no tools with side effects, rendered links and images are restricted so nothing leaks through them, spam and injection classifiers run at indexing, and authority weighting limits a single page's influence.

## Data model

```
document(url, content, fetched_at, authority)   passage(doc, span, embedding)
query_log(query, sources, answer, feedback)     cache(key, answer, sources, expires)
```

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Stale index | wrong current facts | fresh pipeline, show dates |
| Unsupported claim | loss of trust | verification, abstain |
| Model overload | slow | shorter answers, links only |
| Retrieval slow | late first token | deadlines, partial results |
| Manipulated source | bad answer | authority, diversity |

The graceful fallback is obvious and cheap: **show the search results without an answer**.

## Rollout, evaluation and cost

Evaluate factuality, citation support and coverage on fresh question sets; online, watch follow-ups, clicks on sources and complaints. Roll out by query class, excluding sensitive topics until proven. Track cost per query as a launch metric.

## Interview pacing

Clarify freshness and latency, draw the pipeline, budget the latency, then grounding and cost. Publisher attribution and traffic are fair product points to raise.

## Going deeper: deciding what to retrieve

A second retrieval round is where quality and cost meet. After the first draft of sources, a small model can judge whether each sub-question is covered; if not, it issues a targeted follow-up search. Cap the rounds, since each adds latency.

For follow-up questions, rewrite into a standalone query using conversation history, and drop sources that are no longer relevant instead of accumulating them.

## Freshness pipeline

News and prices need minutes, most pages do not. Run a fast lane: feeds and high-change sites are crawled and indexed continuously into a small fresh index searched alongside the main one. Cache entries for topics in the fresh lane expire quickly, and answers show the date of their sources.

## Measuring citation quality

Sample answers weekly; for each sentence, check whether its cited passage supports it. Track the unsupported rate as a launch blocker, separately from whether the answer is correct.

## Debugging a wrong answer

Locate the failing stage before changing anything. Did query rewriting change the meaning? Did retrieval return a page containing the right fact? Was it in the portion of the page passed to the model, or lost in chunking? Did the model read it and state something else, or cite a source that does not say what the sentence claims? Each has a different remedy, and prompt changes fix only the last two. Keep a trace per answer with the queries issued, the documents and passages selected with their scores, the final prompt and the output, retained long enough to investigate a complaint.

## Conflicting and stale sources

The web disagrees with itself. Prefer primary and authoritative sources for factual claims, weight recency where the question is time sensitive, and when credible sources conflict, say so in the answer instead of averaging them. Show the date of a source when freshness matters. A confident single answer built from one outdated page is the failure that damages trust most.

## When not to answer

Define the cases where the system should decline or only list links: medical, legal and financial questions where a summary may mislead, breaking news with thin sources, queries about private individuals, and questions where retrieval found nothing relevant. Detecting weak evidence is a feature. A simple check on retrieval scores plus a model judgement of whether the passages answer the question catches many cases before generation, which also saves money.

## Publisher and product concerns

An answer engine takes value from the pages it summarises. Attribution, links that are actually clickable and useful, respect for crawl rules and licence terms, and limits on how much text is reproduced are design requirements with legal weight. Raise them briefly; it shows awareness beyond the pipeline.

## Speed against quality

The user watches the screen. Stream the answer, show sources as soon as retrieval finishes, and start generation when enough good passages have arrived rather than waiting for the slowest fetch. Cache at several levels: popular query results, fetched and parsed pages, embeddings of passages. Set expiry by how fast the topic changes. For difficult questions offer a slower mode that searches iteratively, reads more and checks its claims, and make the cost difference visible so it is not the default for everything.

## Arguing the alternative

Classic ranked links are cheaper, faster and leave judgement with the reader. Generated answers help when the information is spread across pages or needs combining. A good design classifies the query and uses each where it fits, so navigational queries such as a site's name never pay for a model call. Name the classifier's failure cost in both directions when you propose it.

## Harder follow-ups, answered

**Cost per query must fall by two thirds. What changes?** Skip generation for navigational and simple lookups, cache answers to frequent queries with topic-based expiry, send fewer and tighter passages, use a small model for most queries with escalation for hard ones, and cache fetched pages. Measure quality on the judged set after each step and stop where it falls.

**A spam site starts appearing as a citation. Response?** Remove it at serving time immediately, then find why it ranked: keyword stuffing, injected instructions or link manipulation. Add it to evaluation, strengthen source quality signals, and treat page text as data so that embedded instructions have no effect.

## The two-minute answer

"The path is: understand the query, decide whether it needs generation at all, retrieve from a search index and sometimes the live web, fetch and extract passages, rerank them, assemble a prompt with numbered sources, stream an answer with citations, and verify that claims are supported. Latency comes from running retrieval and fetches in parallel with deadlines and showing sources early. Cost comes down through caching, routing easy queries to a small model and sending fewer, better passages. Trust is the product: prefer authoritative and fresh sources, show dates, say when sources disagree and decline when evidence is weak. Pages are untrusted input, so instructions inside them must have no effect. I evaluate retrieval recall, citation accuracy and answer usefulness separately, on a judged set and then online. The failure I would design against first is a confident answer built on one poor page."

## Follow-up questions

**How do you handle breaking news?** A separate fast-ingest index and short cache lifetimes.

**Two sources disagree.** Present both with citations.

**Why not let the model answer from memory?** It cannot cite, goes stale and invents.
