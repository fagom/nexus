## Decisions and trade-offs

- **Dimensions:** more can capture more and cost storage and search time.
- **General or domain model:** fine-tuning helps specialised vocabulary.
- **Similarity measure** must match how the model was trained.

## How it fails

Vectors from different models or versions mixed in one index give meaningless scores. Negation and exact identifiers are poorly distinguished. Long inputs are truncated silently. Biases in the training text appear as closeness.

## In production

Store the model version with every vector and plan the full re-embedding that an upgrade requires. Estimate storage as vectors × dimensions × bytes, plus the index. Evaluate retrieval on your own queries rather than public benchmarks. Embeddings of personal text are still personal data.
