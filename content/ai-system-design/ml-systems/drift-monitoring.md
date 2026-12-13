## Models decay

A model is trained on a snapshot of the past and deployed into a future that keeps changing. User behaviour shifts with seasons and trends, new products launch, fraudsters adapt, competitors change prices, a pandemic rewrites travel patterns. Even with no code change, model quality erodes — sometimes slowly, sometimes overnight. And unlike a crashed service, a degraded model fails **silently**: it keeps returning confident predictions.

Monitoring ML systems means watching the data going in, the predictions coming out, and — when labels arrive — the actual accuracy.

## Kinds of drift

- **Data (covariate) drift**: the distribution of inputs P(X) changes. More mobile users, a new country, a marketing campaign attracting a different audience.
- **Concept drift**: the relationship between inputs and outcome P(y|X) changes. The same transaction pattern that was safe last year is now a common fraud technique; a product feature that used to predict churn no longer does.
- **Label/prior drift**: the base rate P(y) changes — fraud rate doubles during holidays.
- **Upstream data bugs** (the most common "drift" in practice): a logging change makes a feature null, units change from seconds to milliseconds, a pipeline silently drops a category. These look like drift and are often caught by the same monitors.

## What to monitor

**Data quality** (cheap, immediate): schema, null rates, value ranges, category cardinality, feature freshness (when was the online feature last updated?).

**Input distributions**: compare recent feature distributions with a reference window (training data or a stable recent period):

- **Population Stability Index (PSI)** on binned features: rule of thumb — <0.1 stable, 0.1–0.25 moderate shift, >0.25 significant.
- **KL / Jensen–Shannon divergence**, **Kolmogorov–Smirnov** tests for continuous features (beware: with huge samples, tiny irrelevant shifts become "statistically significant" — use effect-size thresholds).
- For embeddings and text: distance between mean embeddings, or a classifier trained to distinguish old from new data (if it succeeds easily, the data has shifted).

**Prediction distributions**: mean score, share above decision thresholds, class mix. A sudden change in the share of "high risk" predictions is a strong early warning.

**Performance with labels**: accuracy, precision/recall, calibration, business metrics — computed when ground truth arrives. Labels are often **delayed** (chargebacks after 60 days, churn after 30, loan defaults after months), so you rely on proxies and input/prediction monitoring in the meantime.

**Slices**: monitor by segment (country, device, new vs returning users) — aggregate metrics can hide a collapse in one segment.

## Responding to drift

1. **Triage**: is it a data bug (fix the pipeline, backfill, maybe roll back features) or real-world change?
2. **Assess impact**: does it affect predictions and outcomes, or just a feature the model barely uses? Weight alerts by feature importance.
3. **Retrain** on recent data (possibly with higher weight on recent examples); evaluate on the most recent period before deploying.
4. **Adapt the model**: new features, different architecture, more frequent retraining or online learning for fast-changing domains.
5. **Fallbacks**: for critical systems, keep rules or a simpler robust model ready if the main model becomes unreliable.

Avoid alert fatigue: dozens of features × several tests × many segments produce constant noise. Alert on high-importance features, prediction distributions and business metrics; send lower-severity drift to dashboards and weekly reviews.

## Worked example: credit-card fraud model

- Labels arrive with a ~45-day median delay (chargebacks).
- Monitors:
  - daily PSI on the top 30 features vs the training window — alert if PSI > 0.25 on any of the top 10;
  - hourly share of transactions scored above the block threshold (normally 0.4–0.6%) — alert outside 0.25–1.0%;
  - weekly precision/recall on labels matured so far, and on fast proxies (customer-reported fraud within 7 days, review outcomes);
  - feature freshness for streaming velocity features (alert if older than 5 minutes).
- Incident: block-rate rose to 1.4% within two hours. Prediction drift alert → PSI showed `merchant_category` shifted massively. Root cause: an upstream change mapped a large merchant group to "unknown". Data bug, not fraud: rolled back the mapping, model behaviour recovered.
- A month later: recall on matured labels dropped 8 points while inputs looked stable → concept drift (a new account-takeover pattern). Added device-change features and retrained on the latest 3 months with recency weighting; recall recovered.

## What interviewers probe

- **Senior:** data vs concept drift, monitoring inputs, predictions and delayed labels, and retraining.
- **Staff:** a monitoring strategy that balances sensitivity and alert fatigue, distinguishing data bugs from real drift, proxy metrics for delayed labels, slice monitoring, response playbooks and fallbacks, and how monitoring feeds automated retraining with safety gates.
