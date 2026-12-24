## Questions to ask first

Which policies and content types are in scope, what must be blocked before publication, how fast must the rest be actioned, and how many reviewers and languages do we have?

## 1. Requirements

**Functional**

- Detect policy-violating text, images and video in user content.
- Actions: allow, limit reach, age-gate, remove, escalate.
- Human review queues, user notifications and **appeals**.

**Non-functional**

- 500M posts a day.
- The most severe harms must be blocked **before** publication.
- Consistent, auditable decisions; regional law compliance.
- Adversaries deliberately evade.

## 2. Estimates

- 500M/day ≈ 6k/s, peak ~20k/s; a fraction contain images or video.
- Violations are rare (perhaps 0.5–1%) → 3–5M items a day. Human review can handle maybe 100k–500k a day, so **automation decides most cases** and people get the hard and important ones.

## 3. A cascade, cheapest first

1. **Hash matching** against known illegal or previously removed media (perceptual hashes) — instant and precise.
2. **Rules** and blocklists for obvious cases.
3. **Fast classifiers** per modality (text, image, audio transcript, video frames).
4. A **multimodal LLM** reasons over the written policy for ambiguous cases, a few percent of traffic.
5. **Human reviewers** for the uncertain, severe or appealed.

Each stage handles what the previous one was unsure of, which keeps cost bounded.

## 4. Pre- vs post-publication

Run fast checks synchronously before publishing. Slower analysis runs afterwards; content can be **held** for high-risk accounts or categories. Re-scan when content goes viral or when reported — exposure changes priority.

## 5. Thresholds per category

Precision and recall trade off differently. For child safety, favour recall and escalate aggressively. For political speech, favour precision and human judgement. Each category has its own thresholds, actions and service level.

## 6. Human review

- Priority = severity × predicted reach × confidence gap.
- Blurred previews, rotation and support for reviewer wellbeing.
- Quality audits and inter-reviewer agreement.
- Decisions become training labels and policy examples.

## 7. Appeals and transparency

Tell users what rule applied, let them appeal to a **different** reviewer, and restore content when wrong. Appeal overturn rate is a key quality signal.

## 8. Adversarial behaviour

Misspellings, text inside images, coded language, edited video. Respond with robust preprocessing (OCR, transcription), account and network signals, rapid rule updates and frequent retraining.

## 9. Evaluation and monitoring

Precision and recall per category, language and region on a labelled set; **prevalence** (how much violating content users actually see, estimated by random sampling); time to action; reviewer backlog. Check for bias across dialects and languages.

## Worked example: where the thresholds sit

A text classifier returns a violation score between 0 and 1. For one category, on 500M posts a day:

| Score | Action | Share of traffic | Items a day |
|---|---|---|---|
| below 0.60 | allow | 98.9% | ~494M |
| 0.60 to 0.95 | LLM policy check, then people if still unsure | 1.0% | 5M |
| above 0.95 | remove automatically, user can appeal | 0.1% | 500k |

If the LLM check resolves 95% of its 5M items, 250k reach human review. With a reviewer handling about 500 items a day, that is **500 reviewers** for this category alone.

Raising the lower threshold to 0.70 might halve the middle band and the review cost, but it lets more violations through. That is a product and policy decision: show the recall you lose and the headcount you save, and let the policy owner choose. Re-measure after every model update, because score distributions move and a fixed threshold silently changes meaning.

## 10. Staff-level concerns

Policy changes must roll out quickly and be versioned; legal obligations and evidence retention; crisis surges during events; transparency reporting; the fact that errors in both directions are public.

## In production

Twitter described learning embeddings over its heterogeneous graph of users, posts and other entities, which improved several downstream tasks including offensive content detection: [TwHIN](https://arxiv.org/abs/2202.05387). Context from who and what is connected often settles what the text alone cannot.

## Worked capacity

500M posts a day is about 6,000 a second. If hash matching resolves 1%, a small classifier handles all the rest, a large model sees 2% and people 0.1%, that is 500,000 human reviews a day: at 500 per reviewer, 1,000 reviewers. Every point of threshold has a staffing cost.

## API and data model

```
check(content, author, surface) → {action, category, score, policy_version}
case(id, content_id, category, priority, state)   decision(case_id, reviewer, verdict, reason)
appeal(decision_id, outcome)
```

## Deep dive: media

Perceptual hashes match known images despite resizing and re-encoding; video is sampled into frames plus a transcript of the audio; live streams need periodic sampling and fast takedown.

## Deep dive: queue priority

Order review by severity, expected views and confidence, not arrival time. A borderline post going viral matters more than one with no viewers. Protect reviewers: blur by default, rotate categories, limit exposure.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Classifier outage | harm visible | hold high-risk content, limit reach |
| Policy change | old labels wrong | version policies, relabel samples |
| Coordinated reporting | wrongful removal | weight reporters, review |
| Uneven language quality | bias | per-language metrics and reviewers |

## Rollout and cost

Shadow a new model, compare removals by category and language, and sample both sides of the threshold. Report prevalence of violating content viewed and appeal overturn rate.

## Debugging a wrong decision

A harmless post was removed, or a harmful one stayed up. Every decision should record which checks ran, their model versions and scores, the threshold applied, the policy cited and any human action. Then ask: was the policy unclear, the classifier wrong, the threshold badly placed, or the content never routed to the check that would catch it? A single mistake is noise; group mistakes by policy, language and format to find the systematic ones, and add them to the evaluation set.

## Changing policy

Policies change faster than models can be retrained, sometimes within hours during a crisis. Keep the ability to act by rules, hash matching and threshold changes without a release, and use a language model given the written policy as a flexible classifier for new categories while labelled data accumulates. Version the policy text, and record which version judged each item, so that reversals can be applied consistently when a rule is relaxed.

## The people in the loop

Reviewers are part of the system and have limits. Blur graphic media by default, limit exposure time, rotate queues, provide support, and measure reviewer agreement. Disagreement between reviewers is often a sign that the guidance is ambiguous rather than that someone is careless. Send a sample of automated decisions to humans continuously, both removals and approvals, since auditing only what was removed cannot reveal what was missed.

## Measuring harm, not activity

Removal counts rise when attacks rise. Estimate prevalence: sample what users actually viewed, label it carefully, and report the share of views that violated policy. Track time to action for severe categories and the share of harmful views that happened before action, plus appeal overturn rates by language and group to find unfairness.

## Arguing the trade-off

Every threshold trades missed harm against removed speech, and the right point differs by category: very aggressive for the most severe content, where a wrong removal is recoverable and a miss is not, and conservative for borderline opinion. Intermediate actions (reduce distribution, add a label, ask the author to reconsider) let the system act on uncertainty without a binary choice. State that the thresholds are owned by policy people with the numbers in front of them, not chosen by the engineer alone. That answers the question interviewers are really asking.

## Capacity during events

Volume and severity spike together. Keep headroom in classifiers, prioritise the human queue by predicted severity times reach, and have a plan to hold or slow the most viral items until reviewed. A live stream needs its own path with sampled frames and audio and a fast way to cut it.

## Harder follow-ups, answered

**A new harmful trend appears today. What can you do in an hour?** Block known media by hash, add text and pattern rules in shadow then enforce, ask a policy-prompted model to classify candidates for human review, and collect labels for the next model.

**How do you handle a language with no training data?** Use multilingual models, check their error rates on a small labelled sample, set more cautious automation thresholds and hire reviewers who speak it.

## The two-minute answer

"A cascade: hash matches, cheap rules and classifiers, stronger multimodal models for the uncertain, then people, prioritised by severity and reach. Thresholds and actions differ by category, with appeals and transparency. Severe content is checked before publishing; the rest after, with fast takedown. I measure prevalence in what people view, not removal counts, and keep reviewers' wellbeing in the design."

## What interviewers look for

- **Mid level:** classifiers and a review queue.
- **Senior:** cascade by cost, thresholds per category, appeals, pre/post publish, feedback into training.
- **Staff:** prevalence measurement, adversaries, fairness across languages, policy operations and legal duties.
