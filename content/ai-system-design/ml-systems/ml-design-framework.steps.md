## 1
“Reduce churn” is a goal; “predict cancellation within 30 days so support can call” is a task. If no action follows the prediction, question the whole project. Also ask what happens today without a model, which gives the baseline.

## 2
A higher ranking score means little unless orders or retention rise. Guardrails such as latency and complaint rate stop one gain costing something else. Name the guardrails before launching, so they cannot be chosen afterwards.

## 3
Clicks arrive quickly and are biased by position; returns arrive weeks later. A feature not available at prediction time makes offline results worthless. Ask who creates each label and whether the current system's choices decided which examples ever got one.

## 4
“Recommend the most popular” or a few rules may get most of the value. It also proves the data and serving path before the model is complex. If the simple version is already good enough, shipping it and stopping is a sound answer.

## 5
Scoring nightly is cheap and simple; scoring on request reacts to what the user just did and needs fast features and a tight budget. Many systems mix them: heavy embeddings computed nightly, a light ranker run on each request.

## 6
Compare with the current system on a time-based split, run an experiment, then monitor. Say how often it retrains and what would trigger a rollback.
