## Decisions and trade-offs

- **Rank:** more capacity against size and overfitting.
- **Which layers** to adapt.
- **Separate adapters per use** or merged weights.

## How it fails

An adapter applied to a different base version than it was trained on. Many adapters served with constant swapping. Overfitting to a few hundred examples. A wrong chat template making results mysteriously poor.

## In production

Store the exact base model, template and adapter together. Evaluate against the base on unrelated tasks too. Check the serving stack supports batching across adapters before designing around many of them.
