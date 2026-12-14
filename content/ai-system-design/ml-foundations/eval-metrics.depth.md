## Decisions and trade-offs

- **Precision or recall:** choose from the cost of a false alarm against a miss.
- **Threshold** is a product decision that can be changed without retraining.
- **Ranking or calibrated probability:** AUC measures order; if the number itself is used, calibration matters.

## How it fails

Accuracy on imbalanced data flatters a useless model. Offline metrics rise while the business metric falls. An average hides a segment that is much worse. A metric is gamed, by people or by the optimiser.

## In production

Track one primary metric and a few guardrails, with the slice breakdown. Labels often arrive late or only for items the model let through, which biases what you measure; keep a small random sample to see what you are blocking. Report uncertainty, so noise is not celebrated.
