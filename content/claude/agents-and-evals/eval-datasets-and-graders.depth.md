## Evals as the specification of behaviour

For a probabilistic component, the eval set is the closest thing to a specification. Requirements documents say what you hope; the eval says what you check. A mature team treats cases as first-class artifacts: versioned, reviewed, tagged by capability and risk, and traceable to their origin (this production incident, that customer complaint). When someone proposes a change, the question is "what does the eval say?", and when production surprises you, the first action is to add a case. Over time the set becomes the institutional memory of what the system must handle.

## Measurement validity

Every eval has a gap between what it measures and what you care about. Close it deliberately. **Content validity**: do the cases cover the real distribution of inputs and the important edge cases? Sample from production, stratify by type, and over-represent the costly failures. **Criterion validity**: does a higher score predict better outcomes for users? Spot-check by comparing eval scores with online metrics (task completion, escalation rate, thumbs-down). **Construct validity**: is the grader measuring the quality you intend or a proxy (length, politeness)? Include adversarial pairs where the proxy and the quality diverge. Revisit all three when the product changes.

## Statistics for small sets

With fifty cases, a score of 0.80 has a wide uncertainty: roughly plus or minus ten points at conventional confidence. Differences of two or three points between configurations are noise unless the comparison is paired and the cases are the same. Use paired comparisons by case (which cases flipped), report the number of flips both ways, and run repeated trials for stochastic systems. Use bootstrap intervals or exact tests if a decision depends on a small difference. When the stakes are high, grow the set until the interval is narrower than the effect you care about, rather than arguing over decimals.

## Judge engineering

Treat a judge as a model-based classifier with its own eval. Version its prompt and model. Store its reasoning. Calibrate against people on a held-out sample and report chance-corrected agreement alongside precision and recall per class, since the cost of false passes and false fails usually differs. Prefer pairwise or reference-based judgments to absolute scoring where possible. Monitor judge drift when its model changes. For critical gates, combine a judge with deterministic checks, and sample human review of the passes as well as the fails.

## Data governance

Eval sets built from real traffic can contain personal or confidential information. Apply retention and access rules, redact before storing, avoid copying secrets into repositories, and record consent and provenance. Synthetic data derived from real cases can still leak; review it. Keep a held-out portion that is not used for prompt tuning, to avoid overfitting to the benchmark.

## Decisions and trade-offs

Large sets give stable numbers and cost time and money to run and review; small sets are fast and noisy. Deterministic graders are cheap, stable and narrow; judges are broad, costly and fallible. End-to-end outcome evals are realistic and slow; component evals are fast and may miss integration failures. Real data is faithful and restricted; synthetic is plentiful and optimistic. Choose a layered approach: fast deterministic checks on every commit, the fuller eval nightly or on release candidates.

## How it fails

Evals fail through unrepresentative cases, duplicates, answer leakage into inputs, ambiguous expectations, lenient or buggy graders, judge bias, unbalanced classes hidden by accuracy, overfitting to a small set, nondeterministic harnesses (shared state, live data), unreported variance, and the absence of any check that the eval can detect a regression.

## In production

Teams store cases and results in version control or a results store, tag them, run the harness in CI with pinned versions, keep traces for every case, review disagreements between judge and humans on a schedule, add a case for every production incident, and track the eval score alongside online metrics.

## Interview angles

- "How would you evaluate an LLM feature?" Define one flow, build a reviewed set from real inputs and failures, choose deterministic graders where possible and a calibrated judge where not, and measure by tag with variance.
- "How do you know your LLM judge is good?" Compare it with human labels using a chance-corrected statistic such as Cohen's kappa, read the disagreements and re-calibrate when anything changes.
- "Why is accuracy a poor judge metric on unbalanced data?" A judge that always says pass can score high accuracy; kappa corrects for chance.
- "How many eval cases do you need?" Enough to be representative and reviewable, about fifteen to a hundred to start, with more where decisions are close.
- "How do you avoid overfitting to the eval?" Hold out cases, vary phrasing, add fresh production cases and do not tune on the test split.
