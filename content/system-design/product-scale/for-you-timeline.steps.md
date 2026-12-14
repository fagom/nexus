## 1
The hard part is choosing a few dozen posts out of hundreds of millions for each request, within a time budget of a few hundred milliseconds.

## 2
This context, who is followed, what was liked and what was already seen, drives both which candidates to fetch and how to score them. It is fetched in parallel with a tight deadline, since every later stage waits for it.

## 3
With recent posts in memory, gathering from a few hundred followed accounts is fast and avoids writing to millions of feeds for each popular author.

## 4
Vectors place users and posts so that nearby means likely interest. An approximate search returns a few hundred candidates from accounts you do not follow. Without this source, a new user with few follows would see almost nothing.

## 5
Weights express product judgement: a predicted block or report counts strongly against. Diversity rules stop one author filling the screen. Changing the weights changes what people see at once, so treat them like code with experiments.

## 6
Scoring is expensive, so drop what can never be shown first. Safety and visibility checks run again at the end, since state can change.

## 7
Each source gets a deadline and is skipped if late. A simple recency feed is better than an error or a long spinner.

## 8
Optimising clicks alone can raise short-term numbers while users leave. A holdout group that never gets changes shows the long-term effect. Ship to a small share first and compare hides and reports as closely as likes.
