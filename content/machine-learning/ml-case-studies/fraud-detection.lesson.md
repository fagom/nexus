---
title: "Case study: fraud in 100 milliseconds"
level: advanced
minutes: 16
summary: "₹48,000 at 1:12 a.m., a new phone, an unknown recipient. How rules, a model and people decide together, what a mistake costs in each direction, and what happens when everything fails."
outcomes:
  - Work out which behaviour of the last few minutes and months counts
  - Divide the work between rules, model and people
  - Turn a probability into a decision by using costs
  - Introduce a new model without risking money
key_points:
  - A payment on its own says almost nothing. What tells is the comparison with this person's usual behaviour.
  - Rules respond within minutes, models see patterns nobody wrote down. You need both.
  - The threshold follows from the costs of both mistakes, and depends on the amount.
  - "\"Please confirm\" is often better than yes or no."
  - Accuracy is worthless with rare cases. Measure in saved rupees and annoyed customers.
references:
  - {kind: article, title: "How we built it: Stripe Radar", url: "https://stripe.com/blog/how-we-built-it-stripe-radar", source: Stripe, minutes: 12, why: "How a payment company developed its model over the years, and why it gave up a combination of two models."}
  - {kind: article, title: "Stripe Radar technical guide", url: "https://stripe.com/guides/primer-on-machine-learning-for-fraud-protection", source: Stripe, minutes: 20, why: "Explains precision, recall and choosing a threshold with real payment examples."}
  - {kind: course, title: "Reproducible Machine Learning for Credit Card Fraud Detection", url: "https://fraud-detection-handbook.github.io/fraud-detection-handbook/Foreword.html", source: Université Libre de Bruxelles, minutes: 180, why: "A free book with simulated data and notebooks. Particularly good on correct validation."}
  - {kind: article, title: "Real-time machine learning: challenges and solutions", url: "https://huyenchip.com/2022/01/02/real-time-machine-learning-challenges-and-solutions.html", source: Chip Huyen, minutes: 35, why: "The basis for counting within minutes."}
interview:
  - q: How do you set the threshold?
    level: advanced
    a: "By expected costs, not at 0.5. Letting a fraud through costs the amount. Blocking an honest payment costs, say, 200 rupees in support and lost trust. So I block when probability times amount is larger than the cost of a wrong block times the chance that it's honest. For 48,000 rupees that's already the case at well below 1 percent, for 200 rupees only at 50. In between I ask for confirmation, because that's cheap for honest people."
  - q: What do you do when the scoring service doesn't answer?
    level: staff
    a: "I decide by amount and what I still know. Letting everything through would be an invitation, and stopping everything would halt the country's payments. So there's a small set of rules running locally without the feature store. Known recipient and small amount goes through, large and new gets an extra confirmation. Every such payment is marked and checked afterwards as soon as the service is back. That has to be agreed with the business beforehand and practised."
---
1:12 in the morning. A payment:

```text
from    Lakshmi, customer since 2019
to      quickfix.services, never paid before
amount  ₹48,000        usual: ₹300 to ₹4,000
device  first seen 40 minutes ago
```

Fraud? **Perhaps Lakshmi has a burst pipe, a new phone, and is paying a plumber.** Perhaps somebody has talked them into handing over their access. You have 100 milliseconds.

## One payment says almost nothing

Is ₹48,000 a lot? For a student, enormous. For a jeweller, a quiet afternoon. Is 1:12 a.m. suspicious? Not for a nurse on night duty.

**Only the comparison tells you something**, and for that you need memory:

:::cards
title: What should the system remember?
items:
  - {front: "The last few minutes", back: "Attempts with this card in 5 minutes, failed codes, how many different recipients in an hour. Counted from a stream."}
  - {front: "The last few months", back: "Usual amounts, times, recipients, places. Computed overnight. **\"12 times the usual\"** says more than \"₹48,000\"."}
  - {front: "The other side", back: "How old is the recipient's account? How many people have paid it for the first time **today**? 80 new senders since noon is the strongest sign of all."}
  - {front: "The device", back: "New? Used by how many accounts? Is screen sharing running at the moment? In that case, someone may be dictating to Lakshmi."}
:::

## Rules and a model

Wednesday, 10:40. Since 9 o'clock, eleven people have paid exactly ₹4,999 to recipients with "electricity-board" in their name.

A new model takes one to three weeks. **A rule takes ten minutes:** "First payment, name contains X, amount 4,999 → confirm."

:::slides
title: Three voices, one decision
nodes:
  p: client 0,1.5 Payment
  f: cache 4.4,1.5 Features | 20 ms
  r: guardrail 9,0 Rules
  m: model 9,3 Model | 0.34
  d: gateway 13.6,1.5 Decision
  o: panel 18.2,1.5 Yes / ask / no
frames:
  - title: "Fetch what we know"
    text: "Up to 150 values about sender, recipient and device in one go."
    links: ["p ~> f"]
    hot: [f]
  - title: "Rules"
    text: "What's certain or required by law: blocked lists, limits, the scam since this morning. Explainable, instant, but they get out of date and become too many."
    links: ["f ~> r"]
    hot: [r]
  - title: "Model"
    text: "Sees combinations that nobody would write down as a rule. Usually boosted trees, because they're strong with tables, fast and explainable."
    links: ["f ~> m"]
    hot: [m]
  - title: "Decide"
    text: "Rules may stop anything. Otherwise the probability **and the amount** count."
    links: ["r -> d", "m -> d", "d ~> o"]
    hot: [d]
:::

Rules need an expiry date. Without one, after three years there are 900 of them, a third contradict each other, and nobody dares to delete any.

## 0.34. And now?

The model says 34%. That's a measurement and not a decision.

"Above 0.5 is fraud" sounds natural. **But where does 0.5 come from? It's simply the middle.** What counts is what the mistakes cost:

- Fraud let through: the amount, so ₹48,000.
- Honest payment blocked: say ₹200 (a call to support, annoyance, perhaps a lost customer).

```text
block when   P × amount  >  (1 − P) × 200

₹48,000:  from P ≈ 0.4%
 ₹2,000:  from P ≈ 9%
   ₹200:  from P = 50%
```

For the plumber, 34% is therefore far above it. For a cinema ticket, it would be let through.

But blocking at 0.4% would mean 249 honest people for each fraud. So there's a third answer: **asking**.

:::compare
title: Three answers for the same payment
tabs:
  - label: Let through
    text: |
      Costs nothing if it's honest, and everything if it isn't.

      For more than 99% of all payments.
  - label: Ask
    text: |
      "You're paying **quickfix.services** for the first time. 14 people have reported this account this week. Is somebody on the phone with you right now?"

      Costs an honest person ten seconds. **And it's the only thing that helps against being talked into it**, because there the right person is paying with the right password.
  - label: Block
    text: |
      Only when it's nearly certain or the damage is very high. Always with a quick way to get in touch with a person.
:::

:::quiz
questions:
  - q: "A vendor offers a fraud model with 99.9% accuracy. Fraud is 1 in 1,000. What do you say?"
    options: ["Impressive", "\"Never fraud\" also achieves 99.9%, so I ask for precision and recall in rupees", "Too low, at least 99.99% is needed", "Accuracy is the only thing that counts"]
    answer: 2
    why: "With rare events, accuracy rewards doing nothing."
  - q: "Why is the threshold different for ₹48,000 than for ₹200?"
    options: ["The damage from a miss is the amount, and that from a false alarm is always about the same", "Large amounts are always fraud", "So that the model computes faster", "Because the law wants it"]
    answer: 1
    why: "Expected loss = probability × amount. At the same probability, ₹48,000 is 240 times as much."
:::

## The ones nobody's sure about

₹3.2 lakh from a small textile company to a new supplier, 0.22. If you block, someone may lose their Diwali goods. If you let it through, the money may be gone.

For this there are people. They need everything on **one** page: the customer's history, the recipient's, the three strongest reasons for the score, and similar cases. And the queue isn't sorted by arrival, but by **expected damage**, with a time limit, because a person is waiting on the other end.

Their judgements become labels. But careful: they only see what the model found suspicious. So send a few random ones that were let through as well.

## Labels that arrive late

:::sort
prompt: When do you learn the truth?
buckets: [Within hours, After weeks, Perhaps never]
items:
  - {text: "Customer calls straight away", into: Within hours, why: "Fast and reliable. But only some do it."}
  - {text: "Complaint after the monthly statement", into: After weeks, why: "That's why this month's fraud rate always looks too good."}
  - {text: "Blocked payment, customer doesn't get in touch", into: Perhaps never, why: "Was it a caught fraudster or an honest person who paid with another bank? For a clean estimate, let a small random share of small amounts through."}
  - {text: "Someone is ashamed and says nothing", into: Perhaps never, why: "Frequent with scams. The true number is higher than the known one."}
:::

For training, this means: the last few weeks don't have reliable "no" labels yet. Either leave them out or weight them. And always test on a **later** period, as fraudsters change.

## The service is down

8:40 p.m. on the first of the month. Wages have arrived, and the country is paying rent. **For ninety seconds, the features don't answer.** 12,000 payments a second are waiting.

"Let everything through"? Word gets around, and someone will cause the next failure on purpose. "Stop everything"? Then nobody pays any rent.

So a small third way that needs nothing but what's in the message and a local list: a known recipient or under ₹2,000 goes through. New **and** large: confirm. Everything is marked and assessed afterwards.

## The first day of the new model

v32 catches 9% more damage on old data. At 12,000 a second, a mistake would hit tens of thousands of people in ten minutes.

:::order
prompt: How does v32 go live?
items:
  - "In the shadow: it calculates along with every payment, and its answer is only logged"
  - "Look at the cases where v31 and v32 disagree, by hand"
  - "1% of payments, with a brake if the share of blocks rises"
  - "10%, wait for some weeks of labels, compare damage and complaints"
  - "All of them, with v31 ready to go back"
why: "The second step is the most instructive. In the first 100 disagreements, you see within an hour whether v32 is cleverer or just stricter."
:::

:::video
youtube_id: Mo7JMC_oDlI
title: "Fraud Detection with AI: Ensemble of AI Models Improve Precision & Speed"
channel: IBM Technology
minutes: 10
why: "Shows one variant: a fast model for tables, and a language model only for the unclear cases with text."
:::

:::think
prompt: |
  You find: customers over 65 are asked for confirmation three times as often as others. Is that a problem? What do you check, and what would you do?
answer: |
  **It could be right or wrong, and the number alone doesn't say which.** Older people are targeted more often by certain scams. Then asking more often would protect them.

  **Check:** of those asked, how many were really about to be cheated, by age group? If the share is similar (say 1 in 30 in both), then the risk is higher and the asking is appropriate. If it's 1 in 100 among older people and 1 in 30 among the others, **the model is wrongly strict with them**.

  And why? Perhaps "new device" and "unusual time" weigh a lot, and older people simply have fewer payments, so everything looks unusual. That would be a lack of data and not a risk. Remedy: take into account how much history there is.

  **Check as well what it does:** how many give up after being asked? A confirmation that takes ten seconds for some may be impossible for others, for example with poor eyesight. Then "asking" is in effect "blocking".

  **Do:** make the wording clearer and offer a phone call. Check the rates by group regularly, not just once. Don't put age into the model as a feature without the legal team. And note that leaving it out doesn't prove fairness, since other features may stand for it.
:::
