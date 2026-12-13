## Two stages: recall, then precision

First-stage retrievers (vector search, BM25) are built for speed over millions of chunks. A vector retriever is a **bi-encoder**: query and document are embedded **separately**, and relevance is a single dot product. That's fast — document vectors are precomputed — but crude: the model never sees the query and document together, so it can't notice that a document mentions the right words but answers a different question.

A **reranker** takes the top 50–200 candidates and scores each one **jointly with the query**, producing a much more precise ordering. Keep the top 5–10 for the LLM. In many RAG systems, adding a reranker is the largest single quality improvement — and it also lets you send **fewer** chunks to the LLM, reducing cost and distraction.

## Cross-encoders

A **cross-encoder** feeds `[query] [SEP] [document]` into a transformer together; attention flows between every query token and every document token, and the model outputs a relevance score. It's trained on pairs labelled relevant or not (e.g. from search logs or MS MARCO-style data).

- Much more accurate than bi-encoders on fine distinctions (negation, specificity, which entity is meant).
- Cost scales with the number of candidates: you can't precompute anything, so scoring 100 candidates means 100 forward passes (batched on a GPU, typically 20–100 ms for a small model).

Options: open-source rerankers (various sizes, multilingual variants), hosted rerank APIs, or fine-tuning your own on domain data.

## LLM rerankers

A general LLM can rerank too:

- **Pointwise**: "Rate how well this passage answers the question, 0–10."
- **Listwise**: give the LLM the query and 20 candidates, ask it to output the ranked ids. Strong, but costlier and limited by context length; sliding windows handle longer lists.

LLM rerankers can follow nuanced instructions ("prefer official policy documents over forum posts; prefer the most recent version"), at higher cost and latency than a dedicated cross-encoder. A common pattern is a cross-encoder for most traffic and an LLM reranker for high-value queries.

## Late-interaction models

**ColBERT-style** models are a middle ground: store a vector **per token** of each document; at query time, match each query token with its most similar document token (MaxSim) and sum. More precise than single-vector retrieval, cheaper than cross-encoders, but needs much more index storage. Useful as a strong first stage or as a reranker.

## Designing the pipeline

```
hybrid retrieval (top 100)  →  cross-encoder rerank  →  top 8  →  LLM
        ~20 ms                       ~60 ms
```

Decisions:

- **How many candidates?** More improves recall the reranker can work with, but costs linearly. Measure recall@100 of the first stage — the reranker can't recover documents that never reach it — and pick N where the curve flattens.
- **How many to keep?** Enough to answer multi-part questions, few enough to keep the prompt focused. Score thresholds can drop clearly irrelevant chunks, enabling "I don't know" answers.
- **Truncation**: rerankers have input limits (e.g. 512 tokens); score chunk text, not whole documents.
- **Latency budget**: batch candidates in one GPU call; cache reranker results for popular queries.
- **Diversity**: avoid filling all slots with near-duplicates from one document (maximal marginal relevance or per-document caps).

## Worked example: customer-support RAG

- 2M help-centre and ticket chunks; hybrid retrieval returns top 100.
- Without reranking, the LLM received the top 15 chunks; answer accuracy (graded on 500 questions) 74%, average prompt 9k tokens.
- With a cross-encoder reranking 100 → 6: accuracy **85%**, prompt **3.6k tokens** (60% cheaper per answer), +70 ms latency on a small GPU.
- Adding an LLM listwise reranker for enterprise-tier customers only raised their accuracy to 88% at +600 ms.

## What interviewers probe

- **Mid/senior:** bi-encoder vs cross-encoder, why two stages, and the latency cost.
- **Staff:** choosing candidate counts from recall curves, LLM vs cross-encoder rerankers by traffic tier, late interaction, diversity, thresholds for abstention, and measuring end-to-end impact on answer quality and cost.
