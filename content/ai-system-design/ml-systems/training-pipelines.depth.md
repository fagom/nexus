## Decisions and trade-offs

- **Schedule or trigger** retraining.
- **Full retrain or incremental.**
- **Automatic promotion** or human approval.

## How it fails

Bad input data trains a bad model that ships automatically. A run cannot be reproduced. Silent upstream schema changes. A pipeline step fails and the old model is reported as new.

## In production

Validate data before training and the model before release, against the current one and by slice. Make steps idempotent, record lineage, release gradually and keep one-step rollback.
