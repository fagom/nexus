## Questions to ask first

What is the latency budget inside the payment flow, what does a false decline cost compared with a loss, and how late do labels arrive?

## 1. Requirements

**Functional**

- Score each payment in real time and decide: approve, challenge (step-up), block or send to review.
- Analysts review cases and label them.

**Non-functional**

- A few thousand transactions/s; decision within **~100 ms** inside the payment flow.
- Very imbalanced: perhaps 0.1–0.3% fraud.
- Explainable decisions, for disputes and regulators.
- Adversaries adapt constantly.

## 2. Costs drive everything

Missing fraud costs the amount plus fees. Blocking a good customer costs the sale and their trust. Review costs analyst time. Choose thresholds by **expected cost**, varying with transaction amount, not by accuracy — "never fraud" is 99.8% accurate and useless.

## 3. Labels

- **Chargebacks** arrive weeks later, so recent data looks cleaner than it is. Train only on matured periods, and use fast proxies (customer reports, review outcomes) for recency.
- Blocked transactions have no outcome: you never learn whether they were fraud. Keep a tiny, risk-bounded holdout or use review sampling to measure this.

## 4. Features

- Transaction: amount, merchant, country, channel.
- **Velocity**: count and sum per card, device, IP and account over 1 min, 1 h, 24 h — computed by a stream processor.
- History: typical amount and location for this customer.
- **Graph**: cards, devices and accounts that share links; fraud comes in rings.

Point-in-time correctness is essential, or the model learns from the future.

## 5. High-level design

1. The payment service calls the **scoring service**.
2. It reads features from the online store (batched, ~10 ms).
3. **Rules** run first for known patterns and legal blocks.
4. A **model** (gradient-boosted trees is a strong default) returns a probability.
5. A **decision engine** combines both with cost-based thresholds.
6. Events go to a stream that updates velocity features.
7. Uncertain cases go to a **review queue**; outcomes become labels.

## 6. Rules and models together

Rules react in minutes to a new attack and are easy to explain; models generalise to patterns nobody wrote down. Manage rules as versioned configuration with shadow testing, and retire stale ones.

## 7. Failure behaviour

If scoring times out, fall back to rules with conservative limits: allow low amounts, challenge high ones. Decide this with the business beforehand.

## 8. Monitoring

Approval and block rates by segment, score distribution, feature freshness, precision and recall on matured labels, review queue depth, customer complaints. A sudden shift means an attack or a data bug — tell them apart before reacting.

## 9. Adversaries

Fraudsters probe your limits. Don't reveal why something was blocked, add randomness or step-up instead of hard thresholds, retrain often, and watch for small test transactions.

## 10. Staff-level concerns

Cost model ownership with the business, fairness across customer groups, model governance and audit, privacy, feedback-loop bias, and a shared risk platform for payments, sign-up and account takeover.

## Worked capacity and latency

1,000 transactions a second with a 100 ms budget inside the payment flow: feature reads in 10 ms, rules in a few, model in 10–20 ms, leaving margin. Fraud is perhaps 0.1% of transactions, so accuracy is meaningless: a model that approves everything is 99.9% accurate.

## API and data model

```
decide(txn) → {approve | challenge | decline, score, reasons[]}
txn(id, card, merchant, amount, device, ip, ts)    label(txn_id, type, source, ts)
```

## Deep dive: choosing the threshold

Put money on both errors. A missed fraud costs the amount plus fees; a false decline costs the margin and maybe the customer. Decline when expected fraud loss exceeds expected cost of friction, which gives a different threshold for a small purchase than a large one. A **challenge** (extra verification) sits between.

## Deep dive: imbalance and delay

Down-sample legitimate transactions and correct calibration. Chargebacks arrive weeks later, so recent data looks cleaner than it is: exclude or weight immature data, and use faster signals such as analyst verdicts in the meantime.

## Deep dive: velocity and graph

Counts over sliding windows (cards per device, attempts per minute) catch card testing. Linking accounts, devices and addresses exposes rings that look normal one transaction at a time.

## Rollout and cost

Run a new model in **shadow**, compare the decisions that differ and have analysts review them, then ramp by value band. Approve a tiny random sample that would have been declined, within a loss budget, or you never learn your false-positive rate.

## Debugging a surge of declines

Support reports that good customers are being blocked. Find which rule or model caused the declines and when it began. Likely causes are a new rule with too broad a condition, a feature that broke (a device fingerprint returning the same value for everyone looks like massive sharing), a shift in legitimate behaviour such as a holiday sale, or a model deployed with a threshold calibrated on different data. Every decision must record the score, rules fired, feature values and versions, both for this and for the customer's right to an explanation.

Have a fast way to disable a single rule or return to the previous model, and alert on approval rate by segment, since fraud labels arrive weeks later but a drop in approvals is visible within minutes.

## Testing changes without losing money

Run new models in shadow, scoring real traffic without acting, and compare which transactions would change outcome. Review samples of the changes. Then ramp by a small share. Because declined transactions never produce a fraud label, keep a tiny randomised approval sample among low-to-medium risk declines, within a loss budget agreed with the business, so the model keeps learning about the region it blocks. Without it, the training data slowly stops describing the world.

## Friction as a third outcome

Approve and decline are not the only choices. Asking for extra authentication, delaying settlement, limiting the amount or queueing for review costs a legitimate user a little and stops much fraud. Map score bands to actions using expected loss: probability of fraud times amount against the cost of friction times the chance the customer gives up. This makes the threshold a business calculation you can show.

## Arguing rules against models

Rules react to a new attack in minutes and are explainable, and they multiply until nobody understands their interactions. Models generalise and adapt more slowly and need labels. Use rules for hard constraints and emergencies, the model for the bulk, review rule hit rates and precision regularly, and retire rules the model now covers. Saying who owns the rules and how they expire is the operational detail that separates answers.

## Organisation

Fraud teams, support and product pull in different directions. Agree the metrics together: fraud losses, false decline rate, review workload and customer friction, on one dashboard.

## Harder follow-ups, answered

**The fraud rate doubles overnight. What is your first hour?** Confirm it is real and not a labelling or reporting change. Find the concentration: merchant, country, card range, device cluster or new account cohort. Apply a narrow rule or added authentication to that segment, with an expiry, and watch approval rates for collateral damage. Then collect the cases for retraining and ask what the model was missing. Communicate with the business early, since tightening costs revenue and that decision is partly theirs.

**How do you train when labels arrive 60 days late?** Use older, mature data for the main model and account for the delay explicitly: exclude recent transactions whose outcome is unknown, instead of treating them as legitimate. Supplement with faster signals such as analyst decisions and early customer reports, and consider a second model on recent data for new patterns, combined with the stable one.

**How would you explain a decline to a customer?** Keep reason codes derived from the rules and the largest feature contributions, translated into plain categories: unusual location, new device, amount out of pattern. Do not expose thresholds that help an attacker. Offer a path to complete the purchase with extra verification.

**Where does latency come from?** Feature lookups, especially graph and aggregate features. Precompute aggregates in a stream, keep them in memory close to the scorer, give each lookup a timeout with a default, and make sure the model was trained to handle missing values.

## The two-minute answer

"Each transaction is scored within tens of milliseconds using rules for hard limits and emergencies and a model over user, device, merchant, velocity and graph features from an online store. The score maps to approve, challenge, review or decline by expected loss against friction. Labels arrive late and only for what we approved, so I mature the training data, keep a small randomised sample and use analyst decisions as faster signal. I monitor approval rate, losses and false declines by segment, shadow new models, and can switch off a rule in seconds. When the system fails, the default per segment is chosen in advance."

## What interviewers look for

- **Mid level:** a classifier with rules, basic features.
- **Senior:** imbalance, delayed labels, streaming velocity features, thresholds by cost, latency.
- **Staff:** selection bias from blocking, adversarial adaptation, fallbacks, explainability and governance.
