## Running

```text
claude plugin eval . --trust-plugin --no-publish --threshold 0.8 --max-cost-usd 5 --runs 3 --json results.json
```

`--trust-plugin` answers the first-run trust prompt (use it only for plugins you trust), `--no-publish` keeps the report local, `--max-cost-usd` caps spend.

## Exit codes

0 all cases at or above the threshold. 1 suite failed. 2 partial. 130 interrupted. 143 terminated.

## Results

`aggregate-result.json` has `aggregates.overallScore`, `casesPassed`, `casesTotal`, `meanDelta`, a `cases` list with each case's `aggregates.score` and `delta`, and `costUsd`.
