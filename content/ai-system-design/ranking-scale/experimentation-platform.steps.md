## 1
Sales rose after the launch, but so did marketing and a holiday began. Splitting users at random at the same time removes those explanations. Without it, teams take credit for seasonal rises.

## 2
`hash(user_id + experiment) % 1000` gives a bucket with no lookup. Separate layers use different salts, so one user can be in several unrelated tests. The same user must get the same answer on every server.

## 3
Record exposure at the moment the experience differs. Logging everyone assigned waters down the effect. A consistent rule for this avoids most disputes.

## 4
Using each user's behaviour before the test to remove noise can cut the sample needed substantially. Report the interval, not only the average. Decide the primary metric before looking.

## 5
A 50/50 test that arrives 52/48 on a million users signals a bug, and its result should be discarded. A/A tests check the machinery. Investigate the cause before rerunning.

## 6
Start at 1%, watch guardrails, then 10% and 50%. An automatic stop limits damage overnight. Make rollback a single switch.

## 7
A pricing or matching change in one group alters supply for the other. Assigning whole cities or hours avoids that, with fewer independent units. Say which method you chose and what power it costs.

## 8
People click new things because they are new. A group held back for months shows the lasting total effect. It also catches harms that build slowly.
