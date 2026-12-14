## Decisions and trade-offs

- **Weighting** between keyword and vector scores, or rank fusion, which needs no score calibration.
- **Two indexes** cost storage and must stay in step.
- **Query rewriting** helps recall and adds latency.

## How it fails

Exact codes and names lost by vectors alone; paraphrases lost by keywords alone. Scores from the two on different scales added naively. One index updated and the other not, so deleted content reappears.

## In production

Build a test set containing identifiers, rare terms, paraphrases and non-English queries. Write and delete through one pipeline and reconcile. Log which method found each result used in an answer to tune the mix from evidence.
