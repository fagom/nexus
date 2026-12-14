## Decisions and trade-offs

- **Parameters against data** for a fixed compute budget: a balance, not one maximum.
- **Train larger or serve cheaper:** a model served billions of times may justify extra training to make it smaller.
- **Extrapolate cautiously:** laws fitted on loss may not predict a particular ability.

## How it fails

Projections made far outside measured sizes. Running out of good data. A benchmark that saturates and appears to stop improving. Ignoring that serving cost grows with size even when training is affordable.

## In production

Use small runs to predict a larger one before spending. For applications, the practical version is to measure quality against model size on your own task and pick the knee of the curve.
