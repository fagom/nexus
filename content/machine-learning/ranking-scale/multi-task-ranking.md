## Questions to ask first

Which actions can we observe, which of them does the business actually value, and what harm must never increase? How many candidates reach the ranker, what is its latency budget, and how often can the model retrain?

## Requirements

"Rank these 500 candidates to maximise long-term user value." Clicks alone produce clickbait, so real rankers predict several things and combine them.

**Functional:** predict like, share, comment, watch time, hide, report; combine into one score.

**Non-functional:** score hundreds of items in tens of milliseconds; calibrated probabilities where they are multiplied by money or weights.

## Architecture of the model

Inputs: user features, item features, **cross features** (this user with this creator) and context. Sparse ids go through embedding tables; dense values are normalised; an interaction layer and a shared network feed **one head per task**.

## Why sharing needs care

One shared bottom saves compute and lets rare tasks borrow signal, but tasks that disagree pull the shared layers in different directions (negative transfer). **MMoE** (multi-gate mixture of experts) gives several shared expert sub-networks and a separate gate per task that chooses how much of each to use; its paper shows the benefit grows as tasks become less related. Later designs add task-specific experts as well.

## From predictions to a score

```
value = w1·P(like) + w2·P(share) + w3·E[watch] − w4·P(hide) − w5·P(report)
```

Weights encode product judgement. Tune them by online experiment against **long-term** metrics such as return visits, not by intuition. Keeping predictions separate means the policy can change without retraining.

## Calibration

If predicted P(click) is 0.10, 10% of such cases should click. It matters when probabilities are summed with weights, multiplied by bids, or compared across models. Down-sampling negatives to save training cost inflates probabilities; correct with `p / (p + (1 − p)/r)` where r is the sampling rate for negatives. Monitor predicted against observed by segment.

## Biases

- **Position bias:** top items get clicks for being top. Feed position to a small side tower in training and drop it at serving.
- **Selection bias:** you learn only from what the old model showed. Keep some exploration.
- **Delayed labels:** wait a window, or correct for late positives.

## Numbers

500 candidates × 100k requests/s = 50M scores/s. At 100 µs of compute each, that is 5,000 cores, or a few hundred accelerators with batching. So a **light pre-ranker**, often distilled from the heavy model, trims candidates first.

## API and data model

```
rank(user_id, context, candidate_ids) → [(id, value, {p_like, p_share, …})]
training row: impression_id, features_as_served, position, labels, ts
```

## Re-ranking

The sorted list still needs diversity (not five from one creator), freshness, integrity demotions, business rules and ads blending. Keep these as explicit, testable rules after the model.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Feature pipeline stale | silent quality drop | freshness alerts, defaults |
| Miscalibration | wrong trade-offs | recalibrate, monitor by slice |
| One task dominates | gamed feed | caps, guardrail metrics |
| Model server slow | timeouts | fewer candidates, lighter model |
| Feedback loop | narrowing interests | exploration, diversity |

## Rollout, operations and cost

Shadow the new model, compare score distributions and calibration, then A/B test with guardrails (reports, hides, session length, creator fairness). Keep a holdout. Cost is inference; levers are pre-ranking, smaller embeddings, quantisation and caching user-side computation across candidates.

## Going deeper: computing efficiently

The user side of the network is the same for all candidates in a request: compute it once and reuse it, then run only the item and cross parts per candidate. This alone can cut ranking cost substantially, and it constrains model design: interactions that mix user and item early cannot be reused.

## Interview pacing

Objective first (what is value?), then labels, features, model, combination, calibration, evaluation. Interviewers push on label bias and how weights are chosen.

## Worked example of the value score

Suppose a video has P(like)=0.08, P(share)=0.01, expected watch 20 s, P(hide)=0.02. With weights like=1, share=5, watch=0.02 per second and hide=−10, value = 0.08 + 0.05 + 0.40 − 0.20 = 0.33. Raising the hide penalty to −20 drops it to 0.13. That sensitivity is why weights are changed by experiment and reviewed, and why calibration matters: if P(hide) is really 0.01, the ranking of many items changes.

## Labels that arrive late

Watch time and follows can come minutes or hours later. Either wait for a fixed window before training (slower model updates) or train immediately on "no action yet" and add a correction when the positive arrives. Say which and why.

## Creator and ecosystem effects

Optimising viewer value alone can starve small creators, who then stop posting. Track creator-side metrics and reserve exposure; it is a long-term objective the per-impression score cannot see.

## How you would change the value formula safely

The weights that combine predicted actions into one score are product policy expressed as numbers, and changing them moves what millions of people see. Treat a weight change like a launch. Replay logged candidates through the new formula to see how the mix of content shifts: more long videos, fewer links, a few creators gaining most of the impressions. Then run an online experiment with guardrails for reports, hides, session length and the distribution of exposure across creators. Keep a small long-term holdback, because weights that favour easy clicks look excellent for two weeks and erode retention over months.

Avoid hand-tuning twenty weights by guesswork. Methods that search the weight space through a series of small online experiments (Bayesian optimisation is common) are more reliable, but they only optimise what you measure, so the objective and constraints still need human argument.

## Debugging ranking regressions

When quality drops, separate four layers. Candidates: did the sources return fewer or different items? Features: compare served values with training values for the same requests, since training–serving skew is the usual culprit. Predictions: plot calibration per task, the ratio of predicted to observed rate, sliced by surface, country and item age. Formula and re-ranking: did a rule or weight change? Logging the per-task predictions for each shown item makes this an hour of work instead of a week.

A characteristic multi-task failure is **negative transfer**: adding a new task degrades an old one because they compete for shared parameters. Symptoms appear as soon as the task is added. Remedies are more task-specific capacity, gating structures such as MMoE or PLE, adjusting loss weights, or simply training that task separately. Say that sharing is a choice with a cost, not a free improvement.

## Position, presentation and fairness

Whatever the model predicts is confounded by where and how the item was shown. Besides position, the thumbnail size, autoplay and surrounding items all change click probability. Include presentation features in a small side network during training and set them to a fixed value at serving, so the main model learns preference rather than layout. A small slice of randomised ordering gives unbiased data to check the correction.

Fairness to producers is a ranking concern too. A system that shows popular items more collects more data about them and becomes surer of them, while new items stay uncertain. Reserve a controlled amount of exposure for exploration and measure what it costs and what it finds.

## Cost

The heavy model is usually the largest serving bill. Score fewer candidates by improving the light ranker, cache the user-side computation across the candidates of one request, batch candidates on accelerators, and distil the large model into a smaller one. Each saves money and changes quality slightly; present them as options with an experiment attached, and name the latency budget that decides which are needed.

## Harder follow-ups, answered

**Product wants more comments. Do you just raise the weight?** Try it and check what it buys. Comment bait and arguments earn comments, so watch reports, hides and the sentiment of replies. A better route may be a separate prediction of meaningful comments, defined by replies or length, and weight that.

**Two tasks have very different amounts of data. What happens?** The frequent one dominates the shared layers. Balance the losses, give the rare task its own capacity, or pre-train the shared part on the frequent signal and fine-tune towers. Check each task's metric separately, since the combined loss can improve while the rare one collapses.

**Why calibrate if only the order matters?** Because the predictions are added with weights. If one head is inflated by a factor of two, its action silently counts double. Calibration keeps the weights meaning what people think they mean.

**Where would you start on a small team?** One model predicting the main action, then add a negative signal such as hides, then more tasks only when each changes a decision.

## The two-minute answer

"One network predicts several actions with shared lower layers and per-task heads or expert gating, to limit interference. A weighted value formula turns predictions into a score, weights set with product and tested online. I calibrate each head, correct position bias, handle late labels, and re-rank for diversity. I debug by layer: candidates, features, predictions, formula. Guardrails cover reports, creator distribution and latency, with a long holdback for slow harms."

## Follow-up questions

**Why not a single label "engaged"?** You cannot trade off actions afterwards, and it hides harm.

**Offline AUC rose but online fell.** Calibration, feature skew, or the metric optimised is not the one that matters.

**How do you handle a new task with few labels?** Share experts, or start it as a low-weight signal.
