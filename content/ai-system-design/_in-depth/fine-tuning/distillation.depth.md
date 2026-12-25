## Decisions and trade-offs

- **Student size:** cost against the quality gap.
- **What to imitate:** final answers, probabilities or reasoning.
- **Coverage** of generated data.

## How it fails

The student copies the teacher's mistakes and confidence. It performs well on inputs like the training set and poorly outside it. The teacher's terms of use may forbid training a competing model.

## In production

Check the licence first. Filter generated data for errors, evaluate on real traffic, and route uncertain cases to the larger model. Refresh when the workload changes.
