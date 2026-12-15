## 1
If the data query and parameters live in one person's head, a bug cannot be traced and retraining is a project. A pipeline makes it routine. Staleness shows up slowly, as a metric drifting down with no single moment anyone notices.

## 2
Stop if row counts drop by half or a column is suddenly empty. A bad batch trained on silently produces a bad model that looks normal. Alert and keep serving the old model, which is almost always better than shipping one trained on broken data.

## 3
The new model must beat the current one on the same held-out data, overall and for groups such as new users or each country. Fix the test set across comparisons, or you cannot tell whether the model or the data changed.

## 4
Record the three together with the metrics. When a problem appears next month you can reproduce the model or return to the previous one. Also record library versions and random seeds, which can change results enough to confuse a comparison.

## 5
Shadow mode scores live requests without acting; a canary serves 1%. Each catches what offline tests cannot, such as missing features or slow responses. Define in advance which metric movement stops the rollout.

## 6
A schedule is simple; drift triggers react faster. Either way an automatic retrain must pass the checks before it replaces anything. Watch the retrain itself too: a job that fails quietly leaves an ageing model in production.
