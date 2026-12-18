## Scores

- run score = (sum of weights of passed graders) / (sum of all weights)
- case score = mean of run scores
- case passes when its with-plugin score is at least `--threshold` (default 1.0)

## Two arms

By default, when the plugin resolves, each case also runs without it. The report shows WITH, WITHOUT and the difference. Graders marked `with-only`, including a `tool_used` check on `Skill`, are indicators and not part of the score; `arm: both` forces a grader to count.
