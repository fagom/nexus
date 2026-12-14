## Decisions and trade-offs

- **Train, fine-tune or buy:** pretraining costs enormous compute and expertise; few organisations should.
- **Data quality against quantity:** filtering and deduplication often beat more raw text.
- **Data mixture** sets what the model is good at.

## How it fails

Evaluation questions present in the training data inflate scores. Low-quality or repetitive sources are memorised. Private or licensed material is included and can be reproduced. Runs stall on hardware failures, which are routine at this scale.

## In production

Track the origin and licence of data and be able to exclude a source next time. Checkpoint often and automate restarts. When consuming someone else's model, read what it was trained on where published, its licence and its knowledge cutoff, and supply newer facts through retrieval.
