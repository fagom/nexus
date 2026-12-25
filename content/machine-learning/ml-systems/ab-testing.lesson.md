---
title: A/B tests for models
level: advanced
minutes: 15
summary: "Orders are up 12% since the new model. It was also a holiday. How to find out what your change did, and five ways of fooling yourself."
outcomes:
  - Explain why before-and-after comparisons mislead
  - Set up a test with the right unit, main metric and size
  - Read a confidence interval and make a decision with it
  - Recognise peeking, wrong exposure and interference
key_points:
  - Only chance makes two groups comparable. Everything else has a hidden difference.
  - Assign per person and permanently, and count only those who could really see a difference.
  - Set the main metric, guardrails and duration before the start.
  - Anyone who looks every day and stops at the first success usually finds chance.
  - Where people affect each other, a normal test measures the wrong thing. Then split by region or time.
references:
  - {kind: article, title: "How Not To Run an A/B Test", url: "https://www.evanmiller.org/how-not-to-run-an-ab-test.html", source: Evan Miller, minutes: 8, why: "The classic about peeking, with a table of how wrong you'll be."}
  - {kind: code, title: "Sample Size Calculator", url: "https://www.evanmiller.org/ab-testing/sample-size.html", source: Evan Miller, minutes: 3, why: "Move the smallest effect and see how the number of people explodes."}
  - {kind: course, title: "Trustworthy Online Controlled Experiments", url: "https://experimentguide.com/", source: "Kohavi, Tang and Xu", minutes: 30, why: "The standard work by people who ran experiments at Microsoft, Google and LinkedIn. The website has free chapters and slides."}
  - {kind: paper, title: "Online Controlled Experiments at Large Scale", url: "https://www.exp-platform.com/Documents/2013%20controlledExperimentsAtScale.pdf", source: Microsoft, minutes: 30, why: "How Bing runs hundreds of experiments at once, and what it learned from that."}
interview:
  - q: How long should an A/B test run?
    level: intermediate
    a: "I calculate the number of people beforehand from three things: the current value and its spread, the smallest difference that matters to us, and the error rates we accept, usually 5 percent and 80 percent power. From that and the daily traffic, I get the duration. I take at least one or two whole weeks, because weekends are different. Then I stick to it. If I want to look earlier, I use a method made for that, such as sequential testing."
  - q: You're testing a new assignment of drivers to rides. Why is a normal A/B test wrong?
    level: advanced
    a: "Because both groups share the same drivers. If the new group snatches the closest driver, the old group has to wait longer. So it looks worse than it would without the test, and I overestimate the difference. I'd switch whole cities or time slots, for example the new version every other 30 minutes, in random order. That's a switchback. I then have fewer independent units, so it takes longer, and I leave out the minutes just after switching."
---
A delivery service introduces a new ranking model on 20 October. At the end of the month, a slide says: **"New model: orders up 12%."** 🚀

Everyone's delighted. At the back of the room, an engineer is looking at the calendar. The biggest festival of the year was on the 29th.

Were the 12% the model or the festival? With these data, **nobody can say**. And that's a problem that no larger amount of data solves.

## Two worlds at the same time

What you'd really like to know is: what would have happened **without** the new model, in the same days, with the same weather and the same festival?

You can't travel back. But you can split people into two groups at random and let them live through the same week.

:::slides
title: Why chance does the trick
nodes:
  u: crowd 0,1.5 2,000,000 people
  z: lock 4.4,1.5 Coin | fixed per person
  a: model 9,0 Old model
  b: model 9,3 New model
  v: panel 13.4,1.5 Compare
frames:
  - title: "Before and after"
    text: "Everyone gets the new model. The festival, the weather and the advertising all fall into the same time. You see the sum of everything."
    links: ["u -> b"]
  - title: "Split at random"
    text: "Now each person is assigned to one group. Frequent customers, night owls, people who are celebrating: there are **about as many on both sides**, without you having to know them."
    links: ["u -> z", "z ~> a: 50%", "z ~> b: 50%"]
    hot: [z]
  - title: "The only difference"
    text: "The festival affects both groups. The advertising too. What remains between them comes from the model, or from chance."
    links: ["a ~> v: 3.41 per person", "b ~> v: 3.48 per person"]
    hot: [v]
:::

## Splitting properly

It sounds like one line of code. It can be got wrong in several ways.

**Per person, not per request.** Otherwise Ananya sees the new home page in the morning, the old one at noon and the new one in the evening. That's confusing, and you can't tell which version made them order.

**Permanently.** So don't roll a die each time, but calculate it from the ID:

```python
def group(user_id, experiment):
    h = sha256(f"{experiment}:{user_id}".encode()).hexdigest()
    return "new" if int(h, 16) % 100 < 50 else "old"
```

The name of the experiment is in there on purpose. Otherwise the same people would always be in the "new" group, in every test, and the effects of the last one would drag into the next.

**Only count those it concerns.** You're testing a new search ranking, but only 8% of people use the search at all. If you compare *all* of them, 92% haven't noticed anything, and the difference drowns. So log at which moment somebody **really came past the difference**, the same way in both groups.

:::quiz
questions:
  - q: "You planned 50/50 and find 1,000,000 people in the old group and 985,000 in the new one. What now?"
    options: ["Nothing, it's roughly half", "Don't trust the result until the cause has been found", "Divide by the number of people, then it doesn't matter", "Extend the test"]
    answer: 2
    why: "With numbers this large, that's no longer chance. Perhaps the new page crashes on some devices, and exactly these people are missing. That's called a *sample ratio mismatch*, and it's the best alarm there is for a broken test."
  - q: "Why isn't a user assigned anew with each visit?"
    options: ["It confuses people, and later effects can't be attributed any more", "It would be too slow", "It costs more storage", "It isn't allowed"]
    answer: 1
    why: "The decision to stay with an app is made over weeks. You only see it if a person stays in the same world."
:::

## Is 2% real?

The dashboard says: 3.41 against 3.48 orders. **+2.1%.** Real or chance?

Toss a fair coin 100 times. You rarely get exactly 50 heads, but often 46 or 55. Two groups are **always** a little different, even if you treat them exactly the same. The question is only whether the difference is larger than this noise.

That's what the **confidence interval** tells you:

:::compare
title: Three results that all say "+2.1%"
tabs:
  - label: "+1.6% to +2.6%"
    text: |
      Clearly above zero, and narrow. **The effect is there, and we know its size.** Switch it on, if the guardrails are all right.
  - label: "−1.0% to +5.2%"
    text: |
      Zero is inside. It could be a great success or do slight harm. **We don't know.** That isn't the same as "it doesn't work". The test was too small.
  - label: "+0.1% to +4.1%"
    text: |
      Just above zero. "Significant", but the true size could be tiny. **Careful.** If it costs a lot to run, test it for longer.
:::

How many people do you need? It depends above all on **how small** a difference you still want to see. And it grows with the square:

:::bars
title: People per group for a conversion of 5%
unit: thousand
caption: "Rough calculation with the usual error rates (5% and 80%). Half the effect, four times the people."
items:
  - {label: "find +20%", value: 8}
  - {label: "find +10%", value: 31}
  - {label: "find +5%", value: 122}
  - {label: "find +2%", value: 750}
:::

That's why teams with little traffic can't test small improvements. They're better off trying bold changes.

## Five ways to fool yourself

:::cards
title: What went wrong here?
items:
  - {front: "\"We look every morning, and as soon as it's significant we stop.\"", back: "**Peeking.** On each day, chance has another go. If you look daily for two weeks, a test without any effect often \"succeeds\" one time in four or five, and not one in twenty. Set the duration beforehand, or use a sequential method."}
  - {front: "\"Orders didn't rise, but the number of searches did, significantly!\"", back: "**Too many metrics.** With 20 numbers, on average one hits by chance. Name **one** main metric before the start. The others are for understanding."}
  - {front: "\"In the first week +8%!\"", back: "**Novelty.** People try new things. Or the opposite: they're annoyed that something is in a different place. Look at whether the effect lasts over the weeks."}
  - {front: "\"On average no effect\"", back: "**The average hides.** Perhaps +10% for new customers and −3% for regulars. But decide **beforehand** which groups you'll look at, otherwise it's trap two again."}
  - {front: "\"Clicks +5%, launch it!\"", back: "**No guardrail.** At the same time, returns rose. What mustn't get worse belongs in the plan from the start."}
:::

## When people affect each other

All of this assumes that what group A does doesn't matter to group B. Often it isn't true.

At a taxi service, the new version assigns drivers more cleverly and takes the closest one. For group B, that driver is gone. **B gets worse because of the test.** The difference looks large, and when you introduce it for everyone, half of it disappears.

The way out is to split larger units that hardly touch each other:

- **By region:** Pune gets the new version, Nagpur the old one.
- **By time:** the whole city switches every 30 minutes, in random order (*switchback*).

:::sort
prompt: Is a normal split by person all right?
buckets: [By person, By region or time]
items:
  - {text: "New order of the search results in a web shop with enough stock", into: By person, why: "What one person sees doesn't change anything for another."}
  - {text: "Surge pricing at a taxi service", into: By region or time, why: "Everyone shares the same drivers."}
  - {text: "A new filter for videos in the feed", into: By person, why: "Largely independent. For creators, there may be effects, but not for viewers."}
  - {text: "A new way of sharing photos with friends", into: By region or time, why: "It only works if the friends have it too. Better split by groups that know each other, or by country."}
:::

:::video
youtube_id: FKPec6RoJOg
title: "Sample Size Estimation in A/B Testing: Easy Explanation for Data Science Interviews"
channel: Emma Ding
minutes: 8
why: "Derives the formula for the number of people calmly, and shows what each part does."
:::

:::think
prompt: |
  A new recommendation model runs in the test for two weeks. Main metric: purchases per person, +0.8%, interval −0.3% to +1.9%. Loading time rose by 90 ms. The team says: "The trend is positive, let's switch it on." What do you say?
answer: |
  The interval contains zero, so **we don't know** whether it helps. "Positive trend" is a nice way of saying that.

  The loading time, on the other hand, is a **certain** disadvantage. And it might even explain why the gain is so small: better recommendations, but a slower page.

  **My suggestion:** don't switch it on, don't throw it away either. First bring the time down, for example with a smaller model or by computing part of it beforehand. Then test again, and calculate the duration first: if +0.8% is worth it to us, we need considerably more people than this time.

  If neither is possible, the next question is what the model costs to run. An uncertain gain of 0.8% and a certain bill for GPUs are usually a no.
:::
