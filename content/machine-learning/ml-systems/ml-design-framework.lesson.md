---
title: A framework for ML design questions
level: advanced
minutes: 14
summary: "Six stations from \"build recommendations\" to a system that's still right in a year. And why the model comes only at number four."
outcomes:
  - Lead an ML design interview from the goal to monitoring without getting lost
  - Turn a business goal into a label and state its weakness
  - Set offline metrics, online metrics and guardrails for one task
  - Split up a latency budget and choose between batch and online
key_points:
  - "The order is goal, metrics, data, model, serving, operation. Whoever starts with the model has skipped the difficult part."
  - Every label is a stand-in for what you really want. Say out loud what's wrong with it.
  - "You need three kinds of number: offline, online and guardrails."
  - Start with a rule, then a simple model. Every further step has to earn its place.
  - Logs only show what was shown. Without a bit of exploration, the system only learns about itself.
references:
  - {kind: article, title: "System Design for Recommendations and Search", url: "https://eugeneyan.com/writing/system-design-for-discovery/", source: Eugene Yan, minutes: 20, why: "Compares how several companies split their systems into offline and online, retrieval and ranking."}
  - {kind: course, title: "Machine learning systems design", url: "https://huyenchip.com/machine-learning-systems-design/toc.html", source: Chip Huyen, minutes: 45, why: "A free text on designing ML systems, with many exercise questions."}
  - {kind: paper, title: "The ML Test Score: A Rubric for ML Production Readiness", url: "https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/", source: Google, minutes: 25, why: "28 checks for data, model, infrastructure and monitoring. A good checklist for station six."}
  - {kind: article, title: "Rules of Machine Learning", url: "https://developers.google.com/machine-learning/guides/rules-of-ml", source: Google, minutes: 40, why: "Shows in which phase which effort is worthwhile."}
interview:
  - q: Design the restaurant recommendations for the home screen of a delivery app. How do you begin?
    level: advanced
    a: "With the goal, before any model. I'd ask whether it's about more orders, more satisfied customers or fairer distribution among restaurants. Suppose it's completed orders per week. Then I'd predict the probability that this person orders from this restaurant now, and rank by it. As the label I take orders within the session, knowing that this favours what was at the top. Then metrics, data, a baseline with \"ordered again plus popular nearby\", and only after that a model. I'd say how much time I plan for each part, so that you can steer."
  - q: Your new model is better offline and changes nothing online. What could be the reason?
    level: advanced
    a: "Several things. The offline data come from the old model and only reward what it showed. The metric may not fit the goal, such as AUC over all pairs when only the first five places count. Features may be computed differently in production. The model may be better where the order doesn't change. Or a later step, such as business rules, overwrites the ranking. I'd first compare the features from the logs with those from training, and then see in how many sessions the first five places really differ."
---
"Design the restaurant recommendations for our home screen."

Many people answer: "I'd take a two-tower model with a transformer and put the embeddings in a vector database." It sounds knowledgeable. And it's already going badly, because nobody has yet asked **what the recommendations are for**.

There's an order in which hardly anything gets forgotten. It has six stations, and it also works outside interviews.

:::slides
title: Six stations
nodes:
  g: note 0,0 1 Goal
  m: panel 4.6,0 2 Metrics
  d: dataset 9.2,0 3 Data
  mo: model 9.2,3 4 Model
  s: service 4.6,3 5 Serving
  o: search 0,3 6 Operation
frames:
  - title: "1. Goal"
    text: "What's to get better, and for whom? What does the model predict, so that this happens?"
    links: ["g -> m"]
    hot: [g]
  - title: "2. Metrics"
    text: "How do we notice that it worked? Decide that now. Later, any result gets declared a success."
    links: ["g -> m", "m -> d"]
    hot: [m]
  - title: "3. Data"
    text: "Where do examples and labels come from? What's crooked about them? This is where most projects are decided."
    links: ["m -> d", "d -> mo"]
    hot: [d]
  - title: "4. Model"
    text: "First a rule, then something simple, then something bigger. Each step only if the last one isn't enough."
    links: ["d -> mo", "mo -> s"]
    hot: [mo]
  - title: "5. Serving"
    text: "In advance or live? How many milliseconds may each part have?"
    links: ["mo -> s", "s -> o"]
    hot: [s]
  - title: "6. Operation"
    text: "Release step by step, watch, retrain. And then back to the start, because now you know more."
    links: ["s -> o", "o ..> g: what we've learned"]
    hot: [o]
:::

## 1. The goal, and the label

The company says "more orders". A model can't do that. It can only predict something:

> The probability that **this person** orders from **this restaurant** **in this session**.

Sort by that number and you have recommendations.

But the label "ordered" is only a stand-in. What does it get wrong? It rewards what was at the top anyway. It rewards the familiar pizza over a discovery. And it knows nothing about whether the food was cold.

**Say these weaknesses out loud.** Perhaps you take "ordered and not complained" instead, or weight by rating. Whoever names the crooked places in their label shows more experience than with any architecture.

## 2. Three kinds of number

:::compare
title: Each one answers a different question
tabs:
  - label: Offline
    text: |
      **"Does it rank better on last month's data?"** For example NDCG@10.

      Quick and safe. You try out twenty ideas in an afternoon. But the data come from the old system.
  - label: Online
    text: |
      **"Do people behave differently?"** For example completed orders per user and week.

      This is the truth, and it takes two weeks per attempt.
  - label: Guardrails
    text: |
      **"What mustn't break?"** Loading time, cancellations, complaints, the share of orders going to small restaurants.

      Without them, you win orders today and lose the restaurants tomorrow.
:::

:::sort
prompt: A video app wants people to stay in the long term. What kind of number is this?
buckets: [Offline, Online goal, Guardrail]
items:
  - {text: "Share of users who come back in the fourth week", into: Online goal, why: "It's what you really want. It's slow, though, so people often add a faster stand-in."}
  - {text: "Recall@500 of the candidate generation", into: Offline, why: "Measured on old data, before anything goes live."}
  - {text: "Time until the first video starts", into: Guardrail, why: "It isn't the goal, but it mustn't get worse because of a heavier model."}
  - {text: "Reports of harmful content per million views", into: Guardrail, why: "A model that only wants watch time could drive this up."}
:::

## 3. The data

"We've been logging for three years." Great. And three questions follow at once:

- **What's a negative example?** Not ordered may mean: didn't like it. Or: never saw it. Only what was really on the screen counts.
- **How crooked is it?** Position 1 is ordered from more often, just because it's position 1. So record the position, and take it out of the calculation later.
- **What did we know at the time?** The restaurant's rating *on that day*, not today's.

For the features, it helps to walk through four groups: the **person** (favourite cuisine, price range), the **restaurant** (rating, current delivery time), the **situation** (time, weather, weekday) and the **combination** (how often has this person already ordered *there*?). The last group is usually the strongest.

:::quiz
questions:
  - q: "Your training data only contain restaurants that the old system displayed. What follows from that?"
    options: ["Nothing, more data balance it out", "It must be trained more slowly", "The label is missing", "The model can hardly learn anything about restaurants that were never shown"]
    answer: 4
    why: "And because it doesn't know them, it doesn't show them either. So the circle closes. A few percent of places with a bit of chance open it up again."
  - q: "What do you do first at station 4?"
    options: ["Choose the largest model that fits the latency", "Compare three architectures", "Build a rule such as 'ordered again, then popular nearby' and measure it", "Collect more features"]
    answer: 3
    why: "The rule is the yardstick for everything else, runs in production from the first day, and serves as a fallback later when the model fails."
:::

## 4. The model, a ladder

:::cards
title: How far up do you really have to go?
items:
  - {front: "Step 0: a rule", back: "\"Ordered from before, then popular within 3 km.\" **One day's work, and often surprisingly good.**"}
  - {front: "Step 1: decision trees", back: "LightGBM on 50 features. Trains in minutes, is easy to examine, takes care of most cases. **Many companies stay here for good.**"}
  - {front: "Step 2: a neural network", back: "Worth it with very many users and restaurants that need embeddings, or several goals at the same time."}
  - {front: "Step 3: several stages", back: "First 500 candidates out of millions, then rank them exactly. **Only needed if there are too many to assess them all.** A city has 2,000 restaurants, so you may not need it."}
:::

## 5. Three hundred milliseconds

Somebody opens the app at 8:40 in the evening. The screen should be there in 300 ms. Split it up out loud:

| Part | Time |
|---|---|
| Network there and back | 100 ms |
| Fetch the restaurants that deliver here | 20 ms |
| Fetch features for 300 of them | 30 ms |
| Run the model | 20 ms |
| Rules, assemble the page | 30 ms |
| **Reserve** | **100 ms** |

Then the question: does it have to be calculated **now**? A weekly email can be computed overnight (*batch*). The home screen depends on the time of day and on what's open, so it has to be live. Often it's a mixture: the person's taste overnight, the ranking live.

And always say **what happens if the model doesn't answer**. After 50 ms, the rule from step 0 is shown. Nobody sees an empty page.

## 6. After the launch

Launch day is the middle, not the end.

:::order
prompt: Bring a new model carefully to the users.
items:
  - "Compare offline with the current model"
  - "Let it run along in the shadow, without showing its results"
  - "Give it to 1% and watch errors and latency"
  - "Run an A/B test with half the users for two weeks"
  - "Switch everyone over and keep the old model ready"
why: "Each step risks a little more and shows something the previous one couldn't. The shadow finds features that are computed wrongly. The test finds out whether it helps."
:::

After that: watch the input and the scores, compare with reality when the labels arrive, retrain regularly. The next lessons go into each part of this.

:::note
kind: tip
title: Time in an interview
text: "In 45 minutes, about 5 for the goal, 5 for metrics, 10 for data and features, 10 for the model, 10 for serving and 5 for operation. If after 15 minutes you're still talking about layers, something has gone wrong. Say the plan at the start, and the interviewer will tell you where they want to go deeper."
:::

:::video
youtube_id: 9U48NlbOzCU
title: "Full ML Design Mock by ex-Meta Staff Engineer (with feedback)"
channel: MLEpath
minutes: 33
why: "A practice interview with comments. Pay attention to when the model comes up, and what's been clarified by then."
:::

:::think
prompt: |
  "Design a system that decides when we send push notifications." Go through the six stations in one or two sentences each.
answer: |
  1. **Goal:** People should come back and not switch notifications off. Prediction: the probability of opening, *and* the probability of unsubscribing, for this message to this person now.
  2. **Metrics:** Offline PR-AUC and calibration, because we calculate with the probability. Online, active days per week. Guardrail: share of people who switch notifications off.
  3. **Data:** Logs of everything sent. Skewed, because we only know about messages we did send. So hold back a few percent at random, and we learn what would have happened without them. That's the most valuable data in the system.
  4. **Model:** Baseline "at most one a day, at 6 p.m.". Then decision trees for both probabilities. Send if benefit minus cost is above a limit.
  5. **Serving:** No hurry. Calculate every hour for everyone, and put the messages in a queue. Quiet hours and daily limits are hard rules, not part of the model.
  6. **Operation:** Shadow, 1%, A/B test over at least four weeks, because annoyance only builds up slowly. Two weeks would show the gain in opens and overlook the unsubscribing.
:::
