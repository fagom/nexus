## Decisions and trade-offs

- **Is ML needed?** State the non-ML baseline.
- **Online or batch prediction** by freshness and cost.
- **Scope** of the first version: the simplest pipeline that can be measured.

## How it fails

Starting at the model and discovering there are no labels. An offline metric unrelated to the goal. No plan for serving features. Ignoring how predictions change future data.

## In production

A design is not finished without monitoring, retraining, rollback, ownership and cost per prediction. Ask what happens when the model is down and who is harmed by its mistakes.
