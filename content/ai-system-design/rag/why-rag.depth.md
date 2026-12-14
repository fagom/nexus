## Decisions and trade-offs

- **Retrieval, fine-tuning or long context:** retrieval for changing facts and citations; fine-tuning for behaviour; long context for small, stable sets.
- **Freshness** against indexing cost.
- **Refuse or answer** when nothing relevant is found.

## How it fails

Retrieval returns nothing useful and the model answers from memory. Source documents are wrong or contradictory, and the answer is faithfully wrong. Users see content they should not. Injected instructions arrive inside documents.

## In production

Enforce permissions at retrieval, cite sources, and measure retrieval and answer quality separately. Own the content: most failures are missing or stale documents, so give users a way to report them.
