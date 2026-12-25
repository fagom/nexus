## Decisions and trade-offs

- **How many candidates to rerank:** recall against latency and cost.
- **Cross-encoder or model prompt** as reranker.
- **Score cut-off** to return fewer, better passages.

## How it fails

The right passage was never among the candidates, which no reranker can fix. Latency doubles for little gain. Long passages truncated before the relevant part. Near-duplicates fill the top places.

## In production

Measure whether it improves answers on your data before keeping it. Set a timeout with fallback to the first-stage order. Deduplicate and diversify, and cache scores for repeated queries.
