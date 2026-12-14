## Decisions and trade-offs

- **Code checks, judge or human** by what can be verified.
- **Offline gates and online monitoring.**
- **Few hard cases against many easy ones.**

## How it fails

Testing only happy paths, overfitting prompts to the set, ignoring variance between runs, and benchmarks already seen in training.

## In production

Version the dataset and run it on every change. Report pass rates with several samples, list regressions by case, block on safety cases and feed production failures back.
