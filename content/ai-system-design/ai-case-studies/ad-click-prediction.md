## Questions to ask first

Is the price per click or per impression, where are ads shown, how soon do clicks and conversions arrive, and what consent limits the features we may use?

## 1. Requirements

**Functional**

- For each ad opportunity, predict the probability of a click for each candidate ad.
- Feed an auction that picks which ads to show and what to charge.

**Non-functional**

- ~100k ad requests/s; total budget for ad selection ~100 ms, prediction ~20 ms.
- Predictions must be **calibrated**: they are multiplied by money.
- Adapt quickly to new ads and campaigns.

## 2. Estimates

- 100k requests/s × 200 candidates after filtering = **20M predictions/s**.
- ~10B impressions/day of training events; click rate ~1%, so heavily imbalanced.
- Sparse ID features with billions of values → embedding tables of hundreds of GB, sharded.

## 3. Why calibration matters

Ads are commonly ranked by **expected value** = bid × P(click). If the model says 2% when the truth is 1%, that ad wins auctions it shouldn't and advertisers are mispriced. So optimise **log loss** and monitor calibration (predicted vs observed rate by segment), not only AUC.

## 4. Data and labels

- Join impression events with clicks within an attribution window (e.g. 30 minutes) in a stream join.
- No click after the window = negative; late clicks must be corrected.
- **Down-sample negatives** to train cheaply, then **re-calibrate**: p = q / (q + (1 − q) / w), where w is the negative sampling rate.
- Invalid traffic and click fraud must be filtered out of labels.

## 5. Features

User history and interests, ad and advertiser attributes, context (page, query, device, time), and crosses such as user × advertiser category. Real-time counters (impressions of this ad to this user in the last hour) matter a lot. Serve and train from the same feature definitions, and **log features at serving time**.

## 6. Model

- Baseline: logistic regression with crosses.
- Production: deep models with embeddings and explicit interaction layers (DeepFM, DCN, DLRM-style).
- A separate calibration layer (isotonic or Platt) on recent data.

## 7. Serving

1. Targeting filters millions of ads to thousands.
2. A light model narrows to a few hundred.
3. The full model scores them in one batched call.
4. The auction combines bid, P(click), quality and **budget pacing**.

Embedding tables are sharded across parameter servers or held in memory with caching; model updates are pushed without restarts.

## 8. Freshness and online learning

New ads appear constantly and click behaviour drifts during the day. Retrain or incrementally update every few minutes to hours from the event stream, with automatic checks on calibration and log loss before publishing, and rollback.

## 9. Exploration

New ads have no history. Reserve some traffic or add an uncertainty bonus, otherwise they never gather data.

## 10. Staff-level concerns

Revenue impact of model changes (measure revenue, advertiser return and user experience together), privacy limits on signals and consent, fairness in ad delivery for sensitive categories, budget pacing interactions, and A/B test interference through shared budgets.

## In production

Meta's [DLRM](https://arxiv.org/abs/1906.00091) describes the shape of these models: huge embedding tables for categorical ids, sharded across machines, with data-parallel dense layers. [Monolith](https://arxiv.org/abs/2209.07663) describes training them continuously from live feedback.

## Worked capacity

1M ad requests a second × 200 eligible ads scored = 200M predictions a second, so a cheap filter narrows candidates first and the user side is computed once per request. 100B impressions a day at 1 KB of logged features is 100 TB of training data daily.

## API and data model

```
score(user_ctx, ad_ids[]) → {ad_id: p_click}
impression(id, ad, user, position, features_served, ts)     click(impression_id, ts)
training_example = impression LEFT JOIN click within window
```

## Deep dive: delayed labels

A click or conversion can arrive long after the impression. Waiting makes the model stale; not waiting labels late positives as negatives. Options: a fixed window, or train immediately and emit a correction when the positive arrives.

## Deep dive: down-sampling and calibration

Keeping all negatives is wasteful, so sample them at rate r and then correct probabilities with `p / (p + (1 − p)/r)`. The auction multiplies this probability by the bid, so a 10% calibration error is a 10% pricing error. Monitor predicted over observed clicks by advertiser, placement and country.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Click stream delayed | looks like low CTR, bad training | pause training on anomalies |
| Feature missing online | skew | log served features |
| Bad model push | revenue drop | automatic calibration checks and rollback |
| Click fraud | polluted labels | filtering before training |

## Rollout and cost

Gate each new model on offline log loss **and** calibration, then ramp on a small traffic share while watching revenue, click rate and advertiser spend pacing. Cost is embedding memory and inference.

## Debugging a revenue drop

Revenue fell overnight and no code was deployed. Work down from the money. Did traffic change, or the number of eligible ads, or advertiser budgets? If auctions look normal, check the model's calibration by segment: predicted click rate against observed. A sharp miscalibration points at inputs (a feature arriving empty or in a new unit), at labels (click events delayed or lost, so the model trained on false negatives), or at the freshly trained model itself. Keep the last known good model ready and make switching back one action.

Guard automatically. Before a new model serves, compare its calibration and log loss on recent held-out traffic with the current one, and block promotion if it is worse. During ramp, watch observed over predicted ratio and stop when it leaves a narrow band. A model that is wrong in the optimistic direction overcharges advertisers, which is harder to repair than lost revenue.

## Why the auction makes errors expensive

The ranking score is roughly bid times predicted click probability, and the price paid depends on the next competitor's score. An overestimate for one group of ads wins them auctions they should lose; the model then sees more data about them, so the error can persist or correct itself depending on the features. This is also why ranking metrics alone are insufficient: a model can order ads well and still be badly calibrated, and the auction consumes the number itself.

## Privacy and fairness

Ad models use behavioural data under consent and regulatory limits. Design for a user who opts out: fall back to contextual features such as the query or page, and make sure the model was trained to cope with their absence, for instance by randomly dropping those features in training. Sensitive categories must be excluded from targeting, and delivery should be audited, since optimisation can skew who sees housing or job ads even when no one asked for it.

## Arguing the alternatives

A logistic regression with hand-crafted crosses is fast, stable, cheap to update online and a strong baseline. Deep models with embeddings generally improve accuracy and cost more in serving memory, latency and debugging. Propose the baseline first, then the deep model with the measured lift that would justify it. On update frequency, continuous training captures trends and also amplifies a bad data stream within minutes; hourly updates with validation gates are often the better trade, and saying so shows operational judgment.

## What I would measure in the first month

Log loss and calibration by segment, revenue per thousand impressions, advertiser return on spend, user-side signals such as ad hides, serving latency at the tail, and feature freshness. Include a small share of randomised traffic so that future models have unbiased data to learn from, and account for what it costs.

## Harder follow-ups, answered

**A new advertiser has no history. How do you price their ad?** Use content and advertiser category features, borrow from similar ads through shared embeddings, give a bounded exploration budget, and widen uncertainty rather than assume the average. Update quickly once impressions arrive.

**Why not train on clicks as soon as they happen?** Missing clicks may simply not have arrived. Either wait a window before labelling a negative, or emit a negative immediately and a correcting positive later, with a loss that accounts for it.

**How do you test a model that changes the auction?** Treated and control ads compete for the same budgets, which biases a simple user split. Split budgets or use budget-separated experiments.

## The two-minute answer

"The system predicts click probability for each eligible ad so the auction can rank by expected value, which makes calibration as important as ordering. Features cover user, ad, context and their crosses, with sparse ids in embeddings. Training is continuous with delayed and down-sampled labels, corrected afterwards. Serving scores a few hundred candidates in milliseconds after cheap filtering. New ads get exploration. I gate every model on log loss and calibration by segment, ramp carefully, keep a fast rollback and respect consent and sensitive categories."

## What interviewers look for

- **Mid level:** CTR as binary classification, basic features, serving.
- **Senior:** imbalance and negative sampling, calibration, label joins, embeddings, latency.
- **Staff:** auction interaction, pacing, online learning safety, privacy, experiment interference.
