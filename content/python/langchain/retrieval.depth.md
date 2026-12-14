## Indexing

Documents are loaded, split into chunks, embedded and stored with metadata. Chunk size is a balance: small chunks match precisely and lose context, large ones keep context and dilute the match. Splitting on headings and paragraphs works better than fixed character counts.

## Querying

The question is embedded, the nearest chunks are found and placed in the prompt. Similarity is not relevance: the closest chunk may still not answer. Keyword search finds exact names and codes that embeddings blur, so hybrid search is common, often followed by a reranker.

## Permissions

A retriever must filter by what the current user may read, inside the search itself. Filtering the answer afterwards is too late, because the model has already seen the text.

## Worked example: answer only from sources

```python
def answer(model, store, question, user_groups, k=4, floor=0.3):
    hits = store.similarity_search_with_score(
        question, k=k, filter=lambda d: d.metadata["group"] in user_groups)
    hits = [(d, s) for d, s in hits if s >= floor]
    if not hits:
        return "I could not find this in the documents you can access.", []
    context = "\n\n".join(f"[{i}] {d.page_content}" for i, (d, _) in enumerate(hits, 1))
    reply = model.invoke(
        "Answer from the sources only and cite them as [n]. Say if they do not answer.\n"
        f"{context}\n\nQuestion: {question}")
    return reply.text, [d.metadata["source"] for d, _ in hits]
```

This uses the in-memory store, where a filter is a function; other stores have their own filter syntax, and their scores may be distances where lower is better. The score floor and the empty case stop the model answering from nothing. The threshold must be tuned on real questions.

## Decisions and trade-offs

- **How many chunks?** More raises recall, cost and distraction.
- **Re-index on change or on schedule?** Freshness against cost.
- **Retrieval or a long context?** For a small, stable corpus, sending everything may be simpler.

## How it fails

- The right document not retrieved, and a confident answer anyway.
- Stale or deleted documents still in the index.
- Changing the embedding model without re-indexing everything.
- Citations that do not support the sentence.

## In production

Evaluate retrieval separately from generation: for a set of questions, was the needed chunk returned? Version the index with the embedding model. Propagate deletions, including for privacy requests. Log which chunks each answer used, so a wrong answer can be traced.

## Debugging it

Split the problem in two before changing anything. First ask whether the passage that holds the answer was retrieved at all. If it was not, look at ingestion and search: was the document loaded, was the text extracted properly, was the answer cut across two chunks, does a filter exclude it, do the query's words differ from the document's? If it was retrieved and the answer is still wrong, look at the prompt: too many passages, contradictory ones, or an instruction that allows the model to answer from memory.

Reading twenty retrieved results by hand usually teaches more than tuning a parameter. Garbled tables, repeated page headers and near-identical chunks are obvious to the eye and invisible in a score.

## Testing it

Build a set of questions with the documents that should answer them, and include questions nothing should answer. Measure how often the right passage appears in the top results, then measure answers separately. Add a permission test that asks as a user who must not see a document and asserts that it is absent from the results, not merely from the final reply.

## Keeping the index honest

An index is a copy, and copies drift. Decide how updates and deletions reach it, store the source version with each chunk, and be able to say how old the oldest entry is. A deleted document that still answers questions is a privacy incident. Changing the embedding model means re-embedding everything into a new index, checking it on the question set, then switching, with the old one kept until you are sure.

## Interview follow-ups

**Why not put every document in the prompt?** Cost, latency, the window limit, and worse attention to the relevant part. For a small, stable set it can still be the simplest correct choice.

**When is keyword search better?** Exact identifiers, error codes and names. Combining both is common for that reason.

## Under load

Search latency is added to every answer, so measure it on its own. Cache embeddings of repeated queries, index in batches away from the serving path, and set a limit on how much text reaches the prompt. Approximate indexes trade a little recall for much faster search; measure that recall against exact search on a sample before accepting it. Filtering by tenant or permission changes how an index behaves, so test with realistic filters, not only on the whole collection. Have a defined answer for when search is unavailable, and do not let the model answer from memory without saying so.

## Check yourself

A user says the assistant quoted last year's policy. List what you would inspect, in order: the retrieved passages, their source versions, how updates reach the index and whether the prompt asked for the newest.
