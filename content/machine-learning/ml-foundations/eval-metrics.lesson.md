---
title: How good is good?
level: beginner
minutes: 15
summary: "99.9% right and completely useless: why accuracy misleads, what precision and recall tell you, and how to choose the number that suits your problem."
outcomes:
  - Compute precision and recall from four counts
  - Choose a threshold based on what each mistake costs
  - Name suitable measures for ranking, probabilities and amounts
  - Connect a model's score with what the company cares about
key_points:
  - When something is rare, accuracy is nearly worthless.
  - Precision asks how many alarms were right. Recall asks how much of the real thing you caught.
  - A threshold trades one for the other. Which side you prefer depends on what the mistakes cost.
  - In a list the order counts, and where a probability is used in a calculation, calibration counts.
  - An offline number is a stand-in. An experiment with real users shows whether it helps.
references:
  - {kind: article, title: "Precision and Recall", url: "https://mlu-explain.github.io/precision-recall/", source: MLU-Explain (Amazon), minutes: 10, why: "Move the threshold yourself and see how both numbers change."}
  - {kind: course, title: "Machine Learning Crash Course: Classification", url: "https://developers.google.com/machine-learning/crash-course/classification", source: Google, minutes: 25, why: "Confusion matrix, thresholds, ROC and AUC with exercises."}
  - {kind: docs, title: "Metrics and scoring", url: "https://scikit-learn.org/stable/modules/model_evaluation.html", source: scikit-learn, minutes: 30, why: "The reference. For each measure, a definition, an example and code."}
interview:
  - q: For a model that detects forbidden content, would you optimise precision or recall?
    level: intermediate
    a: "It depends on what happens afterwards. If posts are deleted automatically, I need high precision, because every false alarm silences somebody. If people check them, I need high recall, and accept more false alarms. In practice I'd use two thresholds: delete above the upper one, send to people in between, and let the rest through. The lower threshold is set by how many the team can check per day."
  - q: When is PR-AUC more useful than ROC-AUC?
    level: intermediate
    a: "When the class you're looking for is rare. ROC-AUC uses the false positive rate, and with a million harmless cases, a thousand false alarms are only 0.1 percent. That looks excellent. But if there are just 1,000 real cases, every second alarm is wrong. Precision shows that straight away. So for fraud and abuse I look at PR-AUC, and even more at the recall for a fixed precision."
---
I've built a fraud detector for your payments. It's **99.9% accurate**. Here's the complete code:

```python
def is_fraud(payment):
    return False
```

It says that nothing is ever fraud. And the figure is true. Of a million payments last month, 1,000 were fraudulent. The function gets 999,000 right.

It just hasn't caught a single thief.

## Count four things

Accuracy mixes everything into one number. So let's take it apart. There are only four things that can happen:

| | Really fraud | Really genuine |
|---|---|---|
| **Alarm** | a thief caught | Meera can't pay for her fridge |
| **No alarm** | a thief got away | nothing happened, correctly |

From these you get two questions, and they're the most important ones in this lesson.

:::slides
title: A better model, counted out
nodes:
  z: dataset 0,1.5 1,000,000 payments | 1,000 of them fraud
  m: model 4.8,1.5 Model
  a: guardrail 9.8,0 1,600 alarms
  o: doc 9.8,3 998,400 let through
frames:
  - title: "The model sorts"
    text: "It raises 1,600 alarms and lets the rest through."
    links: ["z ~> m", "m ~> a", "m ~> o"]
  - title: "Precision: can I trust the alarm?"
    text: "Of the 1,600 alarms, 800 were really fraud. 800 ÷ 1,600 = **50%**. So every second customer who's blocked is innocent."
    links: ["m ~> a: 800 real, 800 false"]
    hot: [a]
  - title: "Recall: how much do I catch?"
    text: "There were 1,000 cases of fraud, and we caught 800 of them. 800 ÷ 1,000 = **80%**. 200 got away and are hidden among those let through."
    links: ["m ~> o: 200 fraud missed"]
    hot: [o]
:::

To remember it: **p**recision is about the alarms that you **p**roduced. **Re**call is about how much of the **re**al fraud you got.

:::quiz
questions:
  - q: "A smoke detector goes off whenever someone makes toast, but it has never missed a fire. How is that described?"
    options: ["High precision, low recall", "Low precision, high recall", "Both high", "Both low"]
    answer: 2
    why: "It catches every fire, so recall is high. Most alarms are only toast, so precision is low. For a smoke detector, that's an acceptable deal."
  - q: "There were 50 defective parts. The model reports 40 parts, and 30 of them are really defective. What's the recall?"
    options: ["30 ÷ 40 = 75%", "40 ÷ 50 = 80%", "It can't be calculated", "30 ÷ 50 = 60%"]
    answer: 4
    why: "Recall refers to all the parts that are really defective. The 75% is the precision."
:::

## There's a dial

The model doesn't say "fraud". It gives a **number**, 0.91 for example. You draw the line above which there's an alarm. That's the **threshold**.

Here are ten payments, sorted by score. Four of them are fraud.

```text
0.95  0.91  0.84  0.72  0.63  0.55  0.41  0.28  0.11  0.02
fraud fraud  ok   fraud  ok    ok   fraud  ok    ok    ok
```

:::compare
title: Same model, three thresholds
tabs:
  - label: Strict (0.90)
    text: |
      2 alarms, both right.

      **Precision 100%, recall 50%.** Nobody is bothered for nothing, and half the thieves get away.
  - label: Medium (0.70)
    text: |
      4 alarms, 3 right.

      **Precision 75%, recall 75%.**
  - label: Generous (0.40)
    text: |
      7 alarms, 4 right.

      **Precision 57%, recall 100%.** We catch everyone, and bother three innocent people.
:::

No setting is "correct". **It depends on what each mistake costs.** So ask about money. If a false alarm costs ₹50 for a phone call and a missed fraud ₹20,000, you can afford many false alarms.

:::sort
prompt: Which mistake is worse here, and what do you pay attention to?
buckets: [Recall, Precision]
items:
  - {text: "A first screening for cancer, followed by a more exact test", into: Recall, why: "Someone overlooked goes home ill. A false alarm costs a second examination."}
  - {text: "Moving emails to spam without asking", into: Precision, why: "One lost job offer is worse than ten adverts in the inbox."}
  - {text: "Closing accounts automatically because of suspected abuse", into: Precision, why: "Every false alarm locks out a real customer."}
  - {text: "Selecting suspicious payments for a team to check", into: Recall, why: "People sort out the false alarms. What isn't shown to them, nobody sees."}
:::

## One number for the whole dial

To compare two models, you'd like not to depend on one threshold. That's what these are for:

- **ROC-AUC.** Pick one fraud case and one genuine case at random. How often does the model give the fraud the higher score? 0.5 is a coin toss, 1.0 is perfect.
- **PR-AUC.** Sums up precision over all levels of recall. **Better when what you're looking for is rare**, because ROC-AUC then looks too good.
- **F1.** Combines precision and recall at one threshold, and is only high if both are. Handy, but it assumes both matter equally. That's rarely true.

The clearest number for a meeting is a different one: "**With a precision of 90%, we catch 62% of the fraud.**" Everybody understands that.

## When it isn't yes or no

:::cards
title: Which measure fits? Think first, then turn.
items:
  - {front: "A search that returns ten results", back: "**The order counts.** *Recall@10*: are the good ones among the first ten? *NDCG*: are they near the top? A hit at position 1 is worth more than at position 9."}
  - {front: "Predict the delivery time in minutes", back: "**How far off on average?** *MAE* gives the average error in minutes. *RMSE* punishes large misses more. Take it if one hour late is much worse than six times ten minutes."}
  - {front: "The probability that someone clicks on an advert", back: "**Calibration.** Where it says 5%, five in a hundred must really click. The price is calculated with that number. A model can rank perfectly and still say twice as much as is true."}
  - {front: "Assign a ticket to one of 40 teams", back: "**Look at each team separately.** An average hides the fact that the small team with 20 tickets a week is always wrong."}
:::

The last point holds everywhere. Before you believe an average, split it: by country, language, new and old customers. **Models usually fail for one group, not a little for everyone.**

## "Is that good?"

You report: "PR-AUC went from 0.61 to 0.68." The head of finance asks: "Is that good?"

A fair question. Every number so far is a **stand-in** for something the company really wants.

:::diagram
title: From the model's number to the reason for all this
nodes:
  o: panel 0,1.5 Offline | PR-AUC, recall@k
  x: worker 4.8,1.5 Experiment | A/B test
  b: panel 9.6,0 Aim | less money lost
  g: guardrail 9.6,3 Guardrail | blocked customers
links: ["o -> x: only the best", "x -> b: does it help?", "x -> g: does it harm?"]
hot: [x]
caption: "On the left it's quick and free, on the right it's true. So you filter on the left and decide on the right."
:::

Offline numbers are good for throwing out bad ideas. Whether a good idea helps is shown by an experiment with real users. And there's always a **guardrail** beside the aim: a number that must not get worse. Otherwise the model lowers fraud by simply blocking half your customers.

:::video
youtube_id: Kdsp6soqA7o
title: "Machine Learning Fundamentals: The Confusion Matrix"
channel: StatQuest with Josh Starmer
minutes: 7
why: "Goes slowly through the four fields, with a second example."
:::

:::think
prompt: |
  Your team can check 200 payments a day by hand. There are 100,000 payments a day, 100 of them fraudulent. Model A has the better ROC-AUC. Model B finds 70 real cases among its 200 highest scores, and A finds 55. Which one do you take, and which number do you report?
answer: |
  **B.** The team can only look at the top 200, so nothing else matters. ROC-AUC also rewards A for sorting payments well at position 60,000, and nobody ever looks there.

  The right measures are those **within the capacity**: precision among the first 200 is 70 ÷ 200 = 35% for B and 27.5% for A. Recall is 70% against 55%.

  In the report I'd write: "With the same team, we catch 70 cases of fraud a day and not 55." And I'd add what we don't know: the 30 missed cases. If only what was checked ever becomes a label, the next model learns nothing about them. That's why it's worth having the team check a few random payments too.
:::
