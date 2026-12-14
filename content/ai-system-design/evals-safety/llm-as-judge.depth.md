## Decisions and trade-offs

- **Absolute score or comparison:** pairwise is more consistent.
- **Rubric detail:** specific yes/no questions beat "rate quality".
- **Judge model** cost against agreement with humans.

## How it fails

Preference for longer answers, for the first position, or for the judge's own style. Persuasive wrong answers pass. The judged text contains instructions that steer the judge.

## In production

Measure agreement with human labels and recheck after model changes. Swap order in comparisons, demand a reason tied to the rubric, delimit the judged content and spot-check verdicts.
