## From notebook to pipeline

A first model is usually trained in a notebook: load data, engineer features, train, look at metrics. That works once. Production ML needs to retrain regularly, reproduce any past model exactly, catch bad data before it ruins a model, and deploy safely. **MLOps** is the set of practices and infrastructure that turns training into a reliable, automated pipeline — the ML equivalent of CI/CD.

## The pipeline stages

```
data extraction → validation → feature computation → training → evaluation → registry → deployment → monitoring
                                                                                    ↑                                 |
                                                                                    └──────── retraining triggers ────┘
```

**1. Data extraction.** Pull a training dataset for a defined time window from the warehouse or feature store, with point-in-time correct joins of labels and features. Record exactly which data snapshot was used.

**2. Data validation.** Check the data before training on it:

- schema: expected columns and types;
- volume: row counts within expected ranges (a sudden 40% drop usually means an upstream bug);
- distributions: feature means, null rates and category frequencies compared with previous runs;
- label sanity: positive rate within expected bounds; no leakage features (e.g. a field populated only after the outcome).

Failing validation **stops the pipeline** — training on corrupted data produces a model that looks fine in aggregate metrics and fails in production.

**3. Feature computation / transformation.** Use the same transformation code (or feature store definitions) as serving, to avoid training–serving skew.

**4. Training.** Containerised, parameterised jobs; distributed training for large models; hyperparameter search where it pays off. Record code version, data snapshot, hyperparameters, random seeds, environment and hardware in an **experiment tracker** (MLflow, Weights & Biases or similar).

**5. Evaluation.** Compare the candidate with the current production model on the same held-out, time-based test set:

- overall metrics and **slices** (new users, regions, device types, important customers);
- calibration;
- fairness checks where relevant;
- performance (latency, model size).

Promotion requires beating (or matching) production by agreed thresholds and not regressing important slices.

**6. Model registry.** A versioned store of models with metadata — training data, metrics, lineage, approval status (staging, production, archived). It's the single source of truth for "which model is serving, and how was it built?".

**7. Deployment.** Package the model with its preprocessing; deploy progressively:

- **shadow mode**: the new model scores live traffic without affecting decisions; compare outputs and latency;
- **canary / A/B**: a small share of traffic, watching online metrics;
- **full rollout**, with one-click **rollback** to the previous registry version.

**8. Monitoring** feeds back into retraining (see the drift lesson).

## Retraining triggers

- **Scheduled**: daily or weekly, simple and common.
- **Data-driven**: drift detected in features or predictions; enough new labelled data accumulated.
- **Performance-driven**: online metrics or delayed-label accuracy fall below a threshold.
- **Event-driven**: a product launch or a known shift (holiday season, new market).

Frequent automated retraining needs strong validation and evaluation gates — otherwise automation just ships bad models faster.

## Reproducibility and lineage

You should be able to answer, for any prediction: which model version produced it, trained on which data, with which code. That requires versioning data (snapshots or table versions), code (git commit), configuration and environment (container image), and linking them in the registry. It's essential for debugging, audits and regulated industries.

## Orchestration and tooling

Pipelines run on workflow orchestrators (Airflow, Kubeflow Pipelines, Dagster, Prefect, cloud ML platforms) that handle dependencies, retries, scheduling and caching of intermediate steps. Large organisations build internal ML platforms (Uber's Michelangelo is a well-known example) so product teams don't each rebuild this.

## Worked example: weekly retraining for a churn model

- Every Monday 02:00: extract 12 months of customer snapshots with point-in-time features; labels = churned within 30 days (so the most recent 30 days are excluded).
- Validation: row count 4.1M ± 10%; null rate of `days_since_last_login` < 1%; churn rate 2–4%. One week the null rate jumped to 35% due to an upstream logging change → pipeline halted, alert sent, data team fixed the source.
- Train gradient-boosted trees (30 minutes on CPU). Evaluate vs production on the latest holdout month: promote if AUC ≥ production − 0.002 and no slice drops more than 0.01.
- Register; deploy to shadow for 24 hours (prediction correlation with production > 0.95, latency OK); then replace the batch scoring job's model.
- Monthly: compare predicted vs actual churn (labels now available) per segment; investigate any calibration drift.

## What interviewers probe

- **Senior:** pipeline stages, data validation, experiment tracking, model registry, shadow and canary deployment.
- **Staff:** platform design across many teams, retraining policies and their risks, reproducibility and lineage for audits, evaluation gates by slice, cost of training at scale, and ownership boundaries between data, ML and platform teams.
