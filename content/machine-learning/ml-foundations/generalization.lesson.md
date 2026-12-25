---
title: Learning or memorising
level: beginner
minutes: 14
summary: "A model that knows its examples by heart is worthless. How to notice, what to do about it, and how to split data without cheating yourself."
outcomes:
  - Tell underfitting and overfitting apart from two numbers
  - Name remedies for overfitting, in a sensible order
  - Split data by time or by person when chance isn't enough
  - Spot leakage before it reaches production
key_points:
  - What counts is only how good a model is on data it has never seen.
  - Bad on both is underfitting. Very good in training and clearly worse on new data is overfitting.
  - More and better data helps against overfitting more reliably than any trick.
  - Split the way the model will be used, by time if it's to predict the future.
  - A result that's too good is nearly always leakage. Look for it before you celebrate.
references:
  - {kind: article, title: "The Bias-Variance Tradeoff", url: "https://mlu-explain.github.io/bias-variance/", source: MLU-Explain (Amazon), minutes: 12, why: "Turn the model from too simple to too complicated yourself, and watch both errors."}
  - {kind: docs, title: "Common pitfalls and recommended practices", url: "https://scikit-learn.org/stable/common_pitfalls.html", source: scikit-learn, minutes: 12, why: "Shows leakage during preparation in real code, wrong and right side by side."}
  - {kind: paper, title: "Leakage and the Reproducibility Crisis in ML-based Science", url: "https://reproducible.cs.princeton.edu/", source: Princeton, minutes: 15, why: "Collects published studies from many fields whose results were too good because of leakage. It happens to professionals too."}
  - {kind: course, title: "Machine Learning Crash Course: Overfitting", url: "https://developers.google.com/machine-learning/crash-course/overfitting", source: Google, minutes: 20, why: "The same subject with exercises."}
interview:
  - q: A fraud model reaches an AUC of 0.99 offline and is useless in production. What's the likely cause?
    level: intermediate
    a: "Leakage. Either a feature only comes into being after the fraud, for example \"chargeback filed\" or an account status that support sets later. Or the data was split at random, and the model learned from the future. I'd look at the strongest features first and ask for each one whether we knew its value at the moment of the decision. Then I'd rebuild the features as of that moment, split by time and measure again."
  - q: How do you decide between more data and a larger model?
    level: intermediate
    a: From the two losses. If the model is bad on the training data already, more of the same won't help. It needs better features or more capacity. If training is good and validation is bad, more data helps. I check it with a learning curve, training on 25, 50 and 100 percent. If validation is still improving at the end, collecting more is worth it.
---
Rohan is preparing for a maths exam. He has 200 old questions with solutions, and he practises until he gets all of them right.

In the exam it says: "A train leaves the station at **70** km/h." In his practice question it was 60. He writes down the answer for 60.

Rohan hasn't learned any maths. **He has learned 200 answers.** Models do exactly the same thing if you let them.

## Two ways to fail

A model should find the general rule. It can miss it in two directions.

:::compare
title: "Predicting the rent from the distance to the station"
tabs:
  - label: Too simple
    text: |
      A straight line. But in reality the rent falls quickly at first and then hardly at all.

      The line can't bend. It's off **everywhere**, on the old flats and the new ones.

      This is **underfitting**.
  - label: About right
    text: |
      A smooth curve. It doesn't hit any flat exactly, and it isn't supposed to. One had a new kitchen, another a generous landlord.

      It has found the rule and **ignored the chance**.
  - label: Too clever
    text: |
      A wild line that goes exactly through every single point. Zero mistakes on the known flats.

      For the next flat it says something absurd, because it has learned the new kitchen as if it were a law of nature.

      This is **overfitting**.
:::

You can't always see a curve. But you can always put two numbers next to each other: how good is the model on its own examples, and how good on new ones?

| Training | New data | Diagnosis |
|---|---|---|
| 72% | 71% | underfitting: it hasn't even learned the examples |
| 93% | 91% | good |
| 99.8% | 81% | overfitting: the gap is the warning |

:::quiz
questions:
  - q: "Training 70%, new data 69%, but people manage 95%. What helps?"
    options: ["A more capable model or better features", "More of the same examples", "Stop training earlier", "Nothing, the gap is small, so all is well"]
    answer: 1
    why: "The small gap only says that it isn't memorising. It hasn't understood the matter yet. More examples of the same kind don't help someone who can't use the ones they have."
  - q: "The training loss falls, and the loss on new data starts rising. What's happening?"
    options: ["The learning rate is too small", "The data has been split wrongly", "The model has begun to memorise", "That's normal and will sort itself out"]
    answer: 3
    why: "From this point it learns the chance details of the examples. Take the version from before the turn. That's called early stopping."
:::

## What helps against memorising

There's a short list, and the order isn't random. Start at the top.

1. **More data.** Somebody who has to practise 5 million questions can't memorise them. Learning the rule becomes the easier way.
2. **Less to cling to.** Throw out features such as the customer number. It's tempting to memorise, and it says nothing about the next customer.
3. **Slightly changed copies.** Mirror, crop or darken photos. A cat stays a cat. This is called *augmentation*.
4. **Stop earlier**, at the lowest loss on new data.
5. **Make complicated solutions expensive.** *Weight decay* adds a small penalty for large weights. *Dropout* switches off random parts of the network during training, so that no part can rely on another.
6. **A smaller model.** Works, but usually comes last, because it takes away ability too.

## Three piles

You need new data for measuring. So put some aside **before** you do anything else.

:::slides
title: What the three piles are for
nodes:
  a: dataset 0,1.5 All examples
  t: dataset 5,0 Training | about 80%
  v: dataset 5,1.5 Validation | about 10%
  e: lock 5,3 Test | about 10%
  m: model 10.4,0.7 Model
  r: panel 10.4,3 The honest number
frames:
  - title: "Split first"
    text: "Before looking at the data more closely, before scaling, before filling gaps. Whatever you compute on all of it carries knowledge from one pile to the others."
    links: ["a -> t", "a -> v", "a -> e"]
  - title: "Training: the textbook"
    text: "From this pile the model learns its weights. As often as you like."
    links: ["t ~> m: learn"]
  - title: "Validation: the mock exam"
    text: "You use it to decide: which learning rate, which features, when to stop. You'll look at it a hundred times. **With that, it's slightly used up**, because you choose what suits it."
    links: ["m ~> v: how good?", "v ~> m: change something"]
    hot: [v]
  - title: "Test: the exam"
    text: "Once, at the very end. This number goes into the report. If you then go on tuning, it was just another mock exam."
    links: ["m ~> e", "e ~> r"]
    hot: [e]
:::

## Chance is often the wrong way to split

Most tools split at random. That's convenient and often wrong. Ask yourself: **what will be new when the model is in use?** The split should imitate that.

- The model is to predict **next month**? Then train on January to October, and test on November. With a random split it would know Tuesday and Thursday and be tested on Wednesday. Easy.
- It should work for **new patients**? Then nobody may be in two piles. Otherwise it recognises the person and not the illness.

:::sort
prompt: How do you split?
buckets: [At random, By time, By person or group]
items:
  - {text: "Predict tomorrow's electricity demand", into: By time, why: "In use, tomorrow is always unknown. It has to be in the test too."}
  - {text: "Detect lung disease on X-rays, with several images per patient", into: By person or group, why: "Otherwise images of the same person are in training and in the test."}
  - {text: "Read single handwritten digits from very many different writers, one from each", into: At random, why: "Each example stands alone, so chance is fine."}
  - {text: "Predict fraud, where the tricks change every month", into: By time, why: "You want to know how it copes with tricks it hasn't seen."}
:::

## Too good to be true

A telecom company wants to know which customers will leave next month. The first attempt gives **99%**.

The right reaction is suspicion. People leave because of a cousin's recommendation or a house move. Nobody can know that to 99%.

They look at what the model relies on. Far ahead: `last_call_to_cancellation_line`. Of course. Whoever is leaving has already called there. In use, that information **wouldn't exist yet**.

That's called **leakage**: the answer is hidden somewhere in the input.

:::cards
title: Four places where the answer hides
items:
  - {front: "A field that's filled in later", back: "\"Refund paid\" when predicting fraud. Ask for each feature: **did we know this at the moment of the decision?**"}
  - {front: "A value that's been overwritten", back: "The database only holds today's account status, not the one from back then. History is missing, so the future slips in."}
  - {front: "Preparation done on everything", back: "You compute the average over all data and then split. Now the training pile knows a bit about the test."}
  - {front: "Duplicates", back: "The same photo twice, once in training and once in the test. Remove duplicates **before** splitting."}
:::

:::note
kind: warning
title: Leakage doesn't show up in your numbers
text: "On the contrary, it makes them look wonderful. It only shows in production, weeks later. So the rule is: the better the first result, the more thoroughly you look at the three strongest features."
:::

:::video
youtube_id: EuBBz3bI-aA
title: "Machine Learning Fundamentals: Bias and Variance"
channel: StatQuest with Josh Starmer
minutes: 6
why: "The straight line and the wild line, drawn. After this you won't mix up the two terms again."
:::

:::think
prompt: |
  A hospital wants to predict at admission who will need intensive care. The data scientist splits 60,000 stays at random and gets an excellent result. Among the features are age, blood pressure on admission, number of blood tests during the stay, and ward. What bothers you, and how would you do it?
answer: |
  **Two features are leaks.** The number of blood tests *during the stay* isn't known at admission, and very ill people are tested more often. And the ward can be "intensive care", which is the answer itself. Only things that are known at admission may go in.

  **The split is wrong twice.** The same person may have several stays and end up in both piles, so split by person. And treatment and equipment change, so the test should come from the most recent months.

  **What to expect:** the result will be clearly worse. That's no step backwards. It's the first time that the number is true. If it's still better than the rule the admission staff use today, it's worth something.
:::
