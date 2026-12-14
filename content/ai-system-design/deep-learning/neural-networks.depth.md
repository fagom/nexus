## Decisions and trade-offs

- **Depth and width** raise capacity, cost and data needs.
- **Pretrained or from scratch:** start from pretrained weights unless the domain is truly unusual.
- **Network or gradient boosting:** on tabular data, trees are a strong and cheaper baseline.

## How it fails

Confident wrong answers on inputs unlike the training data. Small, deliberate input changes flipping a prediction. Shortcut learning, such as recognising the hospital rather than the disease.

## In production

Budget inference latency and memory from the start. Export to an optimised runtime and check outputs still match. Validate input ranges, since a unit change upstream silently ruins predictions. Keep the model, its preprocessing and its version together as one artefact.
