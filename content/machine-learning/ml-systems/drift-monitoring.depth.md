## Decisions and trade-offs

- **Watch inputs, outputs or outcomes:** inputs move early and may not matter; outcomes matter and arrive late.
- **Thresholds** sensitive enough to act on, not so noisy they are ignored.
- **Retrain or fix:** a broken pipeline looks like drift.

## How it fails

No alert until revenue falls. Alerts on every seasonal change. A unit change upstream. Labels only for accepted cases, hiding what was wrongly rejected.

## In production

Monitor data quality first, then distributions by slice, then performance when labels arrive. Keep a holdout or random sample for unbiased labels, and write down the action each alert calls for.
