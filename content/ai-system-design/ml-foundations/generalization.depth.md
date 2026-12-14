## Decisions and trade-offs

- **More data, simpler model or regularisation:** all reduce overfitting; more representative data is usually best.
- **Split strategy** must imitate use: by time, by user or by site.
- **How often to look at the test set:** rarely, or it stops being a test.

## How it fails

Leakage between splits, duplicates on both sides, preprocessing fitted on everything. A model excellent in the lab fails on a new region or device. Many experiments against one validation set overfit it by selection.

## In production

The live distribution moves away from training. Keep a fresh, recent evaluation set, report results by segment and compare against the current model before release. Define what drop triggers retraining or rollback.
