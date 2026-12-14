## 1
Watch time alone rewards bait. Include completions, shares, follows, “not interested” and return visits, and agree how they are weighed. State guardrails too, such as reports and diversity, which must not get worse.

## 2
Each source finds different things: similarity to liked videos, creators followed, what is popular now and new uploads with no history. Merge and remove videos already seen before ranking. A source can be added or removed without touching the ranker.

## 3
A cheap model cuts 1,500 to 200; a larger one predicts several actions, combined into one score. Latency budget is split between the stages. If ranking times out, serve the light model's order rather than nothing.

## 4
Without guaranteed exposure, new videos never gather data and are never shown. Cap repeats of one creator or topic on a page. Judge each new video on early completion rates, then widen or reduce its audience.

## 5
What someone skipped a minute ago is the strongest signal. Streaming it into features lets the next request respond. A full retrain is not needed for this, only fresh inputs to the same model.

## 6
Items at the top get watched because they are at the top. Log position, and show a small random share to learn what else might work.

## 7
Recent events are appended to the user's sequence, which the ranking model reads at request time, without retraining. Without this, the viewer keeps seeing the topic they are clearly tired of.

## 8
Optimising each request alone narrows the feed until people tire of it. Measure variety and long-term retention against a holdout. A small random share also provides less biased data for the next model.
