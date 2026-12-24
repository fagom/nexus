## Questions to ask first

Which actions are abused, what does a false positive cost a real user, how fast must we act and what appeal route exists?

## Requirements

"Detect spam and fake accounts on a social platform." This is **adversarial**: the data changes because you acted on it.

**Functional:** score accounts and actions at signup, posting and messaging; act (block, challenge, limit, review); appeals.

**Non-functional:** decide in tens of milliseconds for actions; very low false positives; adapt within hours.

## Numbers

500M actions a day with 1% abusive is 5M bad actions. A false-positive rate of 0.1% on the other 495M still harms **half a million** legitimate actions daily. Precision requirements are brutal, which is why actions are graded rather than binary.

## Layers

1. **Cheap rules and reputation:** known bad addresses, domains, hashes, rate limits.
2. **Real-time model:** features of the account, action, device and velocity.
3. **Graph analysis:** coordinated groups sharing devices, links or behaviour.
4. **Heavier review:** large models on content, then people.

## Actions, not labels

Match response to confidence: allow, reduce reach, add friction (captcha, phone verification), rate limit, hold for review, suspend. Friction is cheap for people and expensive for bot farms. Delaying or hiding the signal that a bot was caught slows the attacker's learning.

## API and data model

```
evaluate(action{actor, type, target, device, ip, content}) → {decision, reasons}
entity(id, reputation, age, history)   edge(a, b, type)   decision(action_id, model, score, outcome)
```

## Architecture

Action → feature lookup (velocity counters from a stream) → rules and model → decision. Asynchronously: the event log feeds graph jobs, investigations and training; results update reputation that the online path reads.

## Deep dive 1: features that are hard to fake

Behavioural timing, account age relative to activity, ratio of replies to sends, how many recipients report or block, shared infrastructure across accounts. Content alone is easy to vary, especially with generative models.

## Deep dive 2: graphs

Fraud rings look normal one by one and obvious together. Cluster accounts by shared attributes, propagate risk from confirmed bad nodes, or learn graph embeddings; PinSage shows graph convolutions working at billions of nodes, and TwHIN describes heterogeneous graph embeddings helping several Twitter tasks including offensive content detection. Act on clusters with care: shared networks include offices and universities.

## Deep dive 3: labels and feedback

Labels come from reviewers, user reports (noisy, and weaponised), appeals and confirmed campaigns. Blocked actions never reveal what they would have done, so **hold out a tiny sample** or review a random slice to measure precision honestly.

## Deep dive 4: adaptation

Attackers probe and change. Rules deploy in minutes, models retrain daily, and monitoring watches for sudden shifts in traffic mix or reports. Randomise thresholds slightly so they are harder to find.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Over-blocking | real users locked out | graded actions, fast appeals |
| Model drift | abuse rises | monitoring, retraining |
| Feature outage | decisions blind | fail open with limits, not closed |
| Report brigading | victims punished | weight reporter reliability |
| Rule pile-up | contradictions | expiry and ownership for rules |

## Rollout, operations and cost

New rules and models run in **shadow** first, recording what they would do; review a sample before enforcing, then ramp. Measure prevalence (how much abuse users see), appeal overturn rate and time to contain a new campaign. Cost is mostly review labour; automation priority goes to the clearest cases.

## Going deeper: explainability and fairness

Every decision needs reasons for reviewers and appeals. Check error rates across languages and regions, since models often over-block dialects and under-protect low-resource languages.

## Interview pacing

Define abuse types and costs of errors, then layers, actions, features, graph, feedback loop.

## Worked scenario

A wave of new accounts posts the same link with small text variations. Per-account rules see little: each posts twice. Velocity counters keyed by domain and device family fire; the graph job links accounts sharing signup time, network range and target. The response is layered: slow the domain immediately, challenge the cluster, hide posts pending review, and feed confirmed accounts back as labels.

Generative models make text variety free, so defences shift to behaviour, infrastructure and cost: make each fake account expensive to create and keep.

## Serving requirements

The online path must not depend on slow jobs. It reads counters and reputation computed earlier, with a deadline; if scoring times out, apply conservative rate limits and re-score asynchronously, taking action after the fact where needed.

## Privacy

Device and network signals are personal data. Limit retention, restrict access, and be able to justify each signal's use.

## Operating under attack

An incident here looks like a sudden flood: thousands of new accounts, a link posted everywhere, or a credential-stuffing wave. Prepare tools that act in minutes without a deployment: a rules engine where an analyst can block a domain, pattern or network range, rate limits that can be tightened per action, and a switch that adds friction to all new accounts temporarily. Every emergency rule needs an owner and an expiry, or the rule set becomes a pile nobody dares remove, silently blocking legitimate users.

Test rules before enforcing them. Running a rule in shadow mode for a short period shows how many accounts it would hit and lets a human sample them. A rule that would ban a mobile carrier's shared address range is caught here rather than in the news.

## Measuring what you cannot see

You do not know how much abuse you miss. Estimate prevalence by sampling random content or accounts, weighted towards what users actually see, and sending them to careful human review. Report "share of views that were of spam", which reflects harm, rather than the number of accounts removed, which rises when attacks rise. Track precision of each enforcement through review and appeals, and time from first abusive action to action taken, since a spammer removed after a week has already done the damage.

Beware of feedback: a model trained on what was enforced learns to find more of what you already find. Keep a stream of randomly reviewed examples in the training data so that new behaviour can be learned at all.

## The adversary's view

Think through how you would evade your own system. If new accounts are restricted, attackers age accounts or buy old ones, so watch for dormant accounts that suddenly change behaviour. If text classifiers block phrases, they move to images, so hash and classify media. If one signal blocks them immediately, they learn which signal it was by experiment. Delay some enforcement, apply it in batches, and limit reach quietly where appropriate, so that probing gives slower and noisier feedback. Balance this against legitimate users' need to know why something happened and to appeal.

## Friction before punishment

Between allow and ban there is a useful ladder: lower distribution, add a challenge, require a verified contact, limit the rate, hold for review, suspend. A challenge costs a real user a few seconds and costs a bot farm money. Choose the rung from the model's confidence and the harm of the action: a suspicious like deserves less than a suspicious message carrying a payment link. This lets you act earlier with a less certain model, because mistakes on the lower rungs are cheap and reversible.

## Privacy and fairness

Device and network signals are powerful and sensitive. Collect what the purpose requires, restrict access, and set retention periods. Audit error rates across languages and regions, because models trained mostly on one language over-flag or under-protect others, and shared networks, common in many places, look like bot farms if you are not careful.

## Harder follow-ups, answered

**A classifier blocks a real campaign by activists as coordinated behaviour. What now?** Coordination is not by itself abuse. Require additional signals such as fake accounts or automation, send large coordinated clusters to human review before enforcement, offer fast appeal, and record the case so that the policy and features are refined.

**Generated text now looks human. Which signals still work?** Behaviour and infrastructure: account creation patterns, timing, shared devices and networks, link destinations and graph structure. Content alone is a weak signal, so invest where faking is expensive.

## The two-minute answer

"Abuse defence is layered because each layer is cheap to evade alone. At sign-up and on each action I run fast rules and rate limits, then a model over behaviour, device and network features within a few tens of milliseconds, and asynchronously a heavier analysis of graphs and clusters that can act later. Outputs are actions on a ladder, from lower distribution and a challenge to suspension, chosen by confidence and harm. Every decision is logged with its reasons, supports appeal, and feeds labelling. I keep a random review sample so the model learns about behaviour it did not catch and so I can estimate prevalence, which is the metric that reflects harm. Analysts can ship a rule in minutes, in shadow first, with an expiry. Attackers adapt, so I favour signals that cost money to fake and avoid revealing which one caught them. The risks I would raise are false positives on shared networks and under-protected languages, both measured by segment."

## Follow-up questions

**Where do LLMs help?** Classifying ambiguous content and summarising cases for reviewers; too costly for every action.

**How do you stop a signup wave?** Velocity limits, verification friction and cluster action.

**What is your north-star metric?** Prevalence of abuse seen by users, balanced with false positives.
