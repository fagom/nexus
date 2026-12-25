---
title: "Case study: predicting ad clicks"
level: advanced
minutes: 16
summary: "In an ad auction, the prediction is part of the price. So it isn't enough for the order to be right, the number itself has to be. With late clicks, sampling and a model that learns by the hour."
outcomes:
  - Explain how the auction uses the prediction
  - Lead a request from two million ads to one within the time
  - Correct for sampling and check calibration
  - Weigh up freshness against labels that arrive late
key_points:
  - Rank = bid × click probability. A prediction that's twice too high costs real money.
  - Rules throw out 99.9% before a model calculates.
  - Memory for combinations and generalisation to new things. Good models have both.
  - If you leave out negatives, you have to calculate the probability back.
  - A click that hasn't come yet isn't a no.
references:
  - {kind: paper, title: "Ad Click Prediction: a View from the Trenches", url: "https://research.google/pubs/ad-click-prediction-a-view-from-the-trenches/", source: Google, minutes: 30, why: "Full of practical detail about memory, calibration and learning from a stream."}
  - {kind: paper, title: "Practical Lessons from Predicting Clicks on Ads at Facebook", url: "https://research.facebook.com/publications/practical-lessons-from-predicting-clicks-on-ads-at-facebook/", source: Meta, minutes: 25, why: "Shows how much freshness, features and sampling each bring. The correction formula comes from here."}
  - {kind: paper, title: "DCN V2: Improved Deep & Cross Network", url: "https://arxiv.org/abs/2008.13535", source: Google, minutes: 30, why: "How a network learns crossings of features by itself that used to be built by hand."}
  - {kind: paper, title: "Wide & Deep Learning for Recommender Systems", url: "https://arxiv.org/abs/1606.07792", source: Google, minutes: 15, why: "The simple idea of memory and generalisation side by side."}
  - {kind: article, title: "Generalized second-price auction", url: "https://en.wikipedia.org/wiki/Generalized_second-price_auction", source: Wikipedia, minutes: 6, why: "The auction on which the calculation is based."}
interview:
  - q: Why is calibration so important in ads, while in a feed the order is often enough?
    level: advanced
    a: "Because the number goes into a multiplication with money. The rank is bid times click probability, and the price per click is calculated from it as well. If the model says 2 percent instead of 1 for an ad, it beats better ones and earns half of what was expected. If all of them are too high by the same factor, the order stays right, but reserve prices and budgets are wrong. So I check predicted against observed clicks, overall and by advertiser, country and device."
  - q: You keep only 10 percent of the negatives. Derive the correction.
    level: advanced
    a: "I count. Take 10,000 impressions with 100 clicks, so 1 percent. I keep all 100 clicks and 990 of the 9,900 others. The model now sees 100 out of 1,090, about 9.2 percent. To get back, I undo the thinning, so divide the no part by the rate. q equals p over p plus one minus p over w. With p 0.092 and w 0.1 that gives 0.092 over 0.092 plus 9.08, so 1 percent again."
---
Divya opens a cricket app. Between the score and the commentary there's room for one ad. **While the page is loading**, a few thousand advertisers compete for it. One wins, and a price is set. That happens 200,000 times a second.

At the centre stands one number: **how likely is it that Divya taps this ad?**

## The prediction is part of the price

Advertisers pay per **click**. But the app has only **places**. So it has to convert:

| | Bid per click | Click probability | Expected per view |
|---|---|---|---|
| Cricket bat | ₹8 | 3.0% | **₹0.240** |
| Phone | ₹20 | 0.9% | ₹0.180 |
| Loan | ₹45 | 0.2% | ₹0.090 |

The bat wins, although it offers the least. That's good for everyone: Divya sees something suitable, and the app earns the most.

And the price? In a second-price auction, the winner pays only as much as they had to in order to win: `0.180 ÷ 0.030 = ₹6` per click, not ₹8. So **the probability is in the bill, twice**.

Now suppose the model wrongly gives the loan 0.6% and not 0.2%. Expected ₹0.27, it wins. In reality it brings ₹0.09. **The app has just lost 60% on this place**, and no error message turns up anywhere.

:::quiz
questions:
  - q: "The model overestimates all ads by exactly a factor of 2. What happens?"
    options: ["Nothing at all", "The cheapest ad always wins", "The clicks double", "The order stays the same, but expected revenue, minimum prices and budget planning are wrong"]
    answer: 4
    why: "AUC notices nothing, because it only knows the order. That's why you need calibration as a separate metric."
  - q: "Why isn't the highest bid simply taken?"
    options: ["Without clicks, a high bid earns nothing, and unsuitable ads drive people away", "It would be illegal", "Because bids are secret", "Because all bids are the same"]
    answer: 1
    why: "What's paid for is clicks. ₹45 at 0.2% is less than ₹8 at 3%."
:::

## Two million ads, 20 milliseconds

:::slides
title: Who's even allowed to take part?
nodes:
  a: dataset 0,1.5 2 million ads
  f: guardrail 4.6,1.5 Rules | 5 ms
  l: model 9.2,1.5 Light model
  m: gpu 13.8,1.5 Strong model | 20 ms
  w: panel 18.4,1.5 Auction
frames:
  - title: "Rules: 99.9% go"
    text: "Wrong city, wrong language, budget used up, already seen four times today. **No model needed**, only an index that answers \"which ads want Pune + 25–34 + cricket?\"."
    links: ["a ~> f: 2,000"]
    hot: [f]
  - title: "Light model"
    text: "Leaves the 300 most promising. Here bid × estimate counts already, so that a high bid isn't lost."
    links: ["f ~> l: 300"]
    hot: [l]
  - title: "Strong model"
    text: "300 predictions at once on a GPU. It has to be calibrated."
    links: ["l ~> m"]
    hot: [m]
  - title: "Auction"
    text: "Bid × probability, sort, compute the price, deduct from the budget."
    links: ["m ~> w: 1"]
    hot: [w]
:::

## What would you want to know?

Before any model: what would a sensible person ask? Is the ad good at all (its click rate so far)? Does it suit Divya? Does it suit this moment, cricket app, 8 p.m.? How often have they already seen it?

:::compare
title: Remember or understand?
tabs:
  - label: Remember
    text: |
      "Cricket bat × cricket app × evening" was clicked 3.1% of the time, 400,000 cases. A simple model with crossed features **knows it by heart**.

      Unbeatable for what's common. Helpless with an ad that has been running for ten minutes.
  - label: Understand
    text: |
      A deep network with embeddings: "sports equipment in a sports app, similar to things that worked before."

      Can say something about **new** things. But sometimes generalises too boldly.
  - label: Both
    text: |
      Both parts side by side, trained together. That's *Wide & Deep*. **DCN** learns the crossings itself, so nobody has to think up "bat × app × evening" any more.

      Before that, though: gradient-boosted trees with well-chosen features. They're a comparison that you have to beat first.
:::

## Undo what you left out

Of 10,000 impressions, 100 are clicked. For training, you keep all the clicks but only a tenth of the rest, because 9,900 boring examples cost a lot and teach little.

Now the model sees a different world. **Just count:**

```text
real:     100 clicks,  9,900 without  →  100 / 10,000 = 1.0%
trained:  100 clicks,    990 without  →  100 /  1,090 = 9.2%
```

It'll say 9.2%, and it's right in *its* world. To get back, multiply the "without" by 10 again:

```text
q = p / ( p + (1 − p) / w )      w = 0.1  (share kept)
  = 0.092 / (0.092 + 0.908 / 0.1)  =  0.092 / 9.17  =  1.0%
```

If someone forgets this line, everything's nine times too high. That has happened to more than one team.

## The click hasn't come yet

A campaign starts at 14:25. At 14:26, it's shown for the first time. **From when on can the model learn from it?**

:::diagram
title: Two streams that have to find each other
nodes:
  i: stream 0,0 Shown | id 77, 14:26:03
  c: stream 0,3 Clicked | id 77, 14:26:41
  j: worker 6,1.5 Join | waits up to 30 min
  t: dataset 11.8,1.5 Training
links: ["i ~> j", "c ~> j", "j ~> t: 77 → clicked"]
hot: [j]
caption: "Connected by the ID that was given at the time of display. Along with it, the features as they were then are stored."
:::

"No click" isn't an event. Nobody sends it. You can only **wait** and at some point decide that nothing more is coming.

:::bars
title: Share of clicks that have arrived after …
unit: "%"
caption: "An example. For purchases instead of clicks, it's days, not minutes."
items:
  - {label: "1 minute", value: 68}
  - {label: "5 minutes", value: 87}
  - {label: "30 minutes", value: 98}
  - {label: "24 hours", value: 100}
:::

If you wait for 30 minutes, the labels are right and the model is half an hour behind. If you wait for one minute, a third of the clicks count as "no", and it underestimates everything. A middle way: count "no" early, and when a click comes after all, send a **correcting** example. The weights for this can be calculated so that it's right on average.

## Stale by lunchtime

At 2 p.m., India unexpectedly wins. Within twenty minutes, everything about cricket is clicked twice as often. Sunday's model doesn't know.

:::sort
prompt: How often do you update what?
buckets: [Within minutes, Every hour, Every day or less often]
items:
  - {text: "Counter: how often was this ad shown and clicked today?", into: Within minutes, why: "A feature, not a weight. Brings most of the freshness and is the least dangerous."}
  - {text: "Weights and embeddings of the ads", into: Every hour, why: "Carry on training with the last hour, check, distribute."}
  - {text: "Structure of the model, new features", into: Every day or less often, why: "Via an experiment, not automatically."}
  - {text: "Calibration layer on top", into: Every hour, why: "Very small, so quickly learned. Catches general shifts."}
:::

A brand-new ad has no history. It gets an estimate from similar ones by the same advertiser, and a bit of extra traffic so that it can show what it can do. Afterwards, its own data count more and more.

## All green, and money's missing

Tuesday, 11:40. On the model's dashboard: AUC 0.791 (yesterday 0.790), 17 ms, no errors. Finance writes: **revenue is down 14% in the last hour.**

The hourly update had come with a mistake in the correction: `w` was 0.1, but the sampling had been changed to 0.05. The order was the same, so AUC was the same. All the probabilities were wrong by a factor of two, and most ads no longer reached the minimum price or lost against others that were calculated separately.

:::order
prompt: Which checks must an hourly model pass before it goes live?
items:
  - "Were the last hour's data complete, with a usual click rate?"
  - "AUC on the latest hour not worse than the live model's"
  - "Predicted ÷ observed clicks between 0.97 and 1.03, also per country and device"
  - "Live for 1% of requests, compare revenue and click rate"
  - "To everyone, with automatic return if the ratio drifts"
why: "The third point would have found it in seconds. And the previous model stays loaded, so that going back is a switch and not a deployment."
:::

:::video
youtube_id: pSrMjULESZQ
title: "Machine Learning in Ads Ranking"
channel: Codementor
minutes: 72
why: "Oleg Tishutin, an engineer at Meta, explains the parts of a real ad system in peace and quiet, with plenty about the auction."
:::

:::think
prompt: |
  Advertisers no longer want to pay per click but per **purchase**. The purchase happens on their own website, on average two days later, for 1 in 50 clicks. What changes about the model, the labels and the risk?
answer: |
  **Calculation:** `value = bid per purchase × P(click) × P(purchase | click)`. So a second model that only learns from clicks. Both must be calibrated, because errors multiply.

  **Labels:** only 2% of the clicks lead to a purchase, and it takes days. If I wait a week, the model is a week old. So use early signs that go along with a purchase (product page opened, put in the basket) as additional goals with a shared base. And model the delay: how likely is it that a purchase is still to come after two days?

  **The data belong to others.** The advertiser reports the purchases. Some don't report, some report too late, and some have a reason to report **too few**, because they pay for them. So compare reported purchases with what similar advertisers have, and notice sudden drops. In addition, many people object to being tracked, so part of the purchases is only available as totals.

  **The risk moves.** With pay per click, a bad website is the advertiser's problem. Now it's ours: we've given away the place and get nothing. A new advertiser with a broken shop costs us money. So limits for new ones until enough purchases are known.
:::
