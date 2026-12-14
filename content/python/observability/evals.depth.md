## What to measure

An evaluation runs a fixed set of inputs through the system and scores the results. Decide what "good" means first: the right tool chosen, facts supported by sources, a valid format, refusal when appropriate.

## Scorers

Code checks are exact, cheap and repeatable. A model as judge handles open text and has its own biases, so calibrate it against human labels on a sample. Humans are the reference and the most expensive.

## The dataset

Collect real cases, especially failures, plus edge cases and hostile ones. Keep it versioned. A set that is never updated stops representing reality; one tuned against too long no longer measures anything new.

## Worked example: a gate for releases

```python
def compare(cases, old, new, score, tolerance=0.02):
    results = [(c["id"], score(c, old(c["input"])), score(c, new(c["input"]))) for c in cases]
    n = len(results)
    before = sum(a for _, a, _ in results) / n
    after = sum(b for _, _, b in results) / n
    broke = [i for i, a, b in results if a == 1 and b == 0]
    must = {c["id"] for c in cases if c.get("critical")}
    ok = after >= before - tolerance and not must.intersection(broke)
    return {"before": before, "after": after, "regressions": broke, "ship": ok}
```

Averages can stay level while different cases break, so regressions are listed by id. Cases marked critical, such as a safety refusal, block the release on their own. With non-deterministic systems, run each case several times and compare rates.

## Decisions and trade-offs

- **Small and curated or large and sampled?** Start with a few dozen good cases.
- **Offline or online?** Offline catches regressions before release; live metrics show what users experience.
- **One score or several?** One number is easy to gate on and hides trade-offs.

## How it fails

- A judge that favours longer or confident answers.
- Test cases leaking into prompts as examples.
- Differences within noise treated as improvements.
- A passing suite that does not include what users actually ask.

## In production

Run evaluations in CI for every change to prompts, models, tools and retrieval. Turn each reported failure into a case. Track scores over time with the versions that produced them, and review a random sample of live conversations regularly, under your privacy rules.

## Debugging it

When a score drops, read the failing cases before touching the prompt. Sort them into groups: a real model mistake, a wrong expected answer, a grader that is too strict, and an input the product was never meant to handle. Only the first is solved by changing the system. When a score rises unexpectedly, suspect leakage: examples from the test set may have found their way into the prompt.

## Testing it

The evaluation harness is code. Feed it a perfect system and a broken one and check that the scores are near one and near zero. Verify a model judge against a few hundred human labels, and repeat that when the judge model changes. Run identical configurations twice to learn how much the score moves by itself; differences smaller than that are noise.

## Building the dataset

Start with real requests, including the ugly ones, and add every production failure you fix. Keep slices for important groups such as language or customer type, because an average can rise while one group gets much worse. Keep a held-out part that you do not tune against. Version the dataset with the code, so a score always refers to a known set.

## Interview follow-ups

**Offline or online?** Offline evaluation gates a release quickly and repeatably; online measurement shows whether users are actually better served. Use both.

**What should block a release?** Any safety case failing, a meaningful drop overall or in an important slice, or a large rise in cost or latency. Decide the thresholds before seeing the results.

**Why not one quality score?** It hides which behaviour changed. Separate correctness, grounding, format and safety.

## Under load

A large suite on a large model is slow and costs real money, so people stop running it. Keep a small fast set for every change and the full set for releases, run cases concurrently within rate limits, and cache results keyed by model, prompt, input and settings. Treat timeouts and provider errors as their own outcome, not as wrong answers, and do not let a run with many of them count as a pass.

## Keeping it alive

A dataset goes stale as the product and its users change. Review it on a schedule, retire cases that no longer describe real use, and give it an owner. Report the size and date of the set next to every score.

## Check yourself

You have 40 cases and the score moves from 85 to 90 per cent. That is two cases. Say whether you would ship on it, what you would run again and which cases you would read first.
