---
title: Predicting several goals and weighing them up
level: staff
minutes: 14
summary: "Clicks up 31%, and three months later the readers are leaving. Why a ranking has to predict several things, who sets the weights, and why 10% must really mean 10%."
outcomes:
  - Give reasons why a single goal misleads a ranking
  - Explain a model with a shared base and several heads
  - Combine predictions into a value and justify the weights
  - Check calibration and take out position bias
key_points:
  - A ranking gives you exactly what you reward. Clicks alone reward bait.
  - Several predictions share a base. That saves computing and helps rare goals.
  - The model says what will probably happen. The weights say what the company wants.
  - As soon as probabilities are used in calculations, they have to be right and not only in the right order.
  - What's at the top gets clicked. Without a correction, the model confuses place with quality.
references:
  - {kind: paper, title: "Recommending What Video to Watch Next: A Multitask Ranking System", url: "https://research.google/pubs/recommending-what-video-to-watch-next-a-multitask-ranking-system/", source: Google, minutes: 25, why: "YouTube's ranking with several goals and a small separate tower for position."}
  - {kind: paper, title: "Modeling Task Relationships in Multi-task Learning with Multi-gate Mixture-of-Experts", url: "https://research.google/pubs/modeling-task-relationships-in-multi-task-learning-with-multi-gate-mixture-of-experts/", source: Google, minutes: 25, why: "MMoE. How goals share only as much as is good for them."}
  - {kind: article, title: "How to Measure and Mitigate Position Bias", url: "https://eugeneyan.com/writing/position-bias/", source: Eugene Yan, minutes: 12, why: "Compares the ways of measuring the effect of position and taking it out."}
  - {kind: code, title: "X heavy ranker", url: "https://github.com/twitter/the-algorithm-ml/blob/main/projects/home/recap/README.md", source: X, minutes: 8, why: "A real value formula with published weights, such as for replies and reports."}
interview:
  - q: How do you set the weights in the value formula?
    level: staff
    a: "They're a product decision, so I start with the people responsible for the product and ask how many clicks a share is worth, or how many a hidden story costs. I also look in the data at which signals go along with people still being there in four weeks. That gives a starting point. Then I test variants in experiments, against long-term return and with guardrails. I write the weights down and version them, because changing them has more effect than most model changes."
  - q: The ranking is fine by AUC but the calibration is off. When does that matter?
    level: advanced
    a: "Whenever the number is used for something. If I only sort by one score, the order is enough. In a value formula, several predictions are added up, and if one is consistently twice as high as it should be, its weight is secretly doubled. In ads it goes straight into the price. I check with buckets, predicted against observed, also per group, and correct it afterwards with Platt scaling or isotonic regression on fresh data."
---
A regional news app gives its team one goal: **more clicks**. The team is good. In a month, clicks rise by 31%. There's cake.

What does the feed look like? "Doctors warn: STOP doing this with your tea!" "You won't believe what he said." The report about tomorrow's water shutdown is at position 14.

Three months later, fewer people come back. Nobody made a mistake. **The ranking supplied exactly what it was rewarded for.**

## More than one question per story

What would the editor want? That people click **and** read to the end, sometimes share something, and rarely think "I don't want to see that". So the model needs four predictions per story.

Four separate models would be the obvious thing. But that's four times the computing, and sharing happens so rarely that a model of its own would hardly have anything to learn from.

:::slides
title: One base, several heads
nodes:
  x: dataset 0,1.5 Person + story | 900 features
  b: model 5,1.5 Shared base
  h1: panel 10.4,0 Clicks | 0.14
  h2: panel 10.4,1.5 Finishes | 0.11
  h3: panel 10.4,3 Shares / hides | 0.062 / 0.004
  v: gateway 15,1.5 Value | one number
frames:
  - title: "Understand once"
    text: "The large part of the network learns who the person is and what the story is about. That's useful for every question."
    links: ["x ~> b"]
    hot: [b]
  - title: "Answer several times"
    text: "Small heads on top each answer one question. The rare \"shares\" benefits from everything that was learned from millions of clicks."
    links: ["b ~> h1", "b ~> h2", "b ~> h3"]
    hot: [h1, h2, h3]
  - title: "Combine"
    text: "Weights turn four numbers into one to sort by."
    links: ["h1 -> v", "h2 -> v", "h3 -> v"]
    hot: [v]
:::

Sometimes the goals disturb each other. What makes people click can work against reading to the end. Then a change that helps one harms the other. **MMoE** gives every goal its own mixture from several shared parts, so that everyone takes only what suits them.

## Who decides what counts?

Two stories for Meena, at 8:55 in the morning:

| | Clicks | Finishes | Shares | Hides |
|---|---|---|---|---|
| A: "Doctors warn about tea" | 0.31 | 0.04 | 0.010 | 0.090 |
| B: "Water shut off on Thursday" | 0.14 | 0.11 | 0.062 | 0.004 |

Which goes first? **The model can't tell you.** It says what will probably happen, not what's good.

```text
value = 1 × clicks + 5 × finishes + 10 × shares − 20 × hides

A = 0.31 + 0.20 + 0.10 − 1.80 = −1.19
B = 0.14 + 0.55 + 0.62 − 0.08 =  1.23
```

With these weights, B wins clearly. With only `1 × clicks`, A does. **In these four numbers lies what the paper wants to be.** So they belong in the hands of people who are responsible for that, in writing, with a date and a reason.

:::quiz
questions:
  - q: "The newspaper wants less bait. What's the quickest step?"
    options: ["Train a new model", "Raise the weight for hiding and lower the one for clicks, and test it", "Delete all clicks from the data", "Use more features"]
    answer: 2
    why: "The predictions are already there. A change of the weights is live tomorrow, and an experiment shows the consequences."
  - q: "Why is a shared base good for rare events such as sharing?"
    options: ["It isn't", "Because rare events get their own network", "Because it computes faster", "Because it learned from many clicks what a story and a person are, and sharing builds on that"]
    answer: 4
    why: "With 0.5% positive examples, a model of its own would hardly understand anything."
:::

## Does 10% mean 10%?

The formula **adds up** probabilities. That's only right if they are some.

Take all the stories for which the model said "10% will share this". If 10% of them really were shared, the model is **calibrated**. If only 5% were, the share counts twice as much in the formula as you decided. Nobody notices, because the order within "sharing" is right.

Why does that happen? For example because in training you left out part of the many "didn't click" examples to save time. Then the model thinks clicks are more common than they are. It can be calculated back:

```text
kept: 1 in 10 of the negatives      →  w = 0.1
model says                             p = 0.50
true probability  q = p / (p + (1 − p) / w)  = 0.5 / (0.5 + 5) = 0.09
```

:::bars
title: "Checking calibration: the model said 10%"
unit: "%"
caption: "What was observed, by group (an example). The average is right, and for new readers it's far off."
items:
  - {label: "All", value: 9.8}
  - {label: "Regular readers", value: 11.5}
  - {label: "New readers", value: 3.1}
:::

## Why is the first story so good?

Position 1 is clicked 18% of the time, position 10 only 2%. Are the first stories nine times as good? Partly. But put a mediocre story at position 1, and it's clicked too. **Many simply take what's at the top.**

If the model learns from such clicks, it thinks everything it put at the top was right. It confirms itself.

:::compare
title: Take position out
tabs:
  - label: As a feature
    text: |
      In training, the model gets the position too. It learns: "Of these clicks, so much comes from the place."

      In use, you set the position to 1 for **all** of them. Then nobody has an advantage from it. Simple, and often the first step.
  - label: A tower of its own
    text: |
      A small additional network sees only position and device, and its result is added. In use, you leave it out. That's how YouTube describes it.
  - label: By weights
    text: |
      A click at position 10 counts more than one at position 1, because it was less likely there. For this you have to know how often each position is even **looked at**, for example by swapping neighbours at random for a small share of people.
:::

## After the numbers

On the evening of a big victory, the top eight stories are all about cricket. Each one is rightly rated highly. All eight together are boring.

So after the value comes one more step: not too many of the same topic, nothing three days old, nothing from blocked sources. And hard rules, such as those for safety, belong here and **not** in the weights. "Forbidden" isn't a large deduction that enough clicks can make up for.

:::sort
prompt: Where does it belong?
buckets: [In the model, In the weights, In the rules after it]
items:
  - {text: "How likely it is that Meena shares this story", into: In the model, why: "It can be learned from data."}
  - {text: "A share is worth ten clicks", into: In the weights, why: "A decision about what's wanted."}
  - {text: "Never two stories from the same source in a row", into: In the rules after it, why: "It concerns the list, not the single story."}
  - {text: "Nothing that breaks the law", into: In the rules after it, why: "Must not be offset by a high value."}
:::

:::video
youtube_id: 7_E4wnZGJKo
title: "Instagram ML Question - Design a Ranking Model (Full Mock Interview with Senior Meta ML Engineer)"
channel: Aced (formerly Exponent)
minutes: 48
why: "A whole interview about such a ranking. Watch how goals and weights are discussed."
:::

:::think
prompt: |
  A job platform sorts adverts by P(applies). Applications are rising, and companies complain about unsuitable applications. What do you change about goals, weights and data? And what's difficult about it?
answer: |
  **Goals:** the platform has two sides, and only one is being asked. So additionally predict the probability that the company **replies**, and that an interview comes of it.

  **Value:** `P(applies) × P(reply | applied)` instead of only the first. Multiplied, because one without the other brings nothing. Plus a deduction for adverts that people hide.

  **Data:** replies are rare and come after weeks. That's where the shared base helps, and a stand-in such as "company opened the application" within two days. For fresh adverts, calculate that a reply may still come.

  **Difficult:**

  - **Calibration.** Multiplying two probabilities also multiplies their errors.
  - **Fairness.** "Who does this company reply to?" contains its prejudices. The model would learn them and hide adverts from people before they've even tried. So measure by group, and leave out features that stand for origin or age.
  - **Fewer applications** will be the result at first. That has to be announced beforehand, otherwise the project is stopped in the first week.
:::
