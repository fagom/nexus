---
title: Building a platform for experiments
level: staff
minutes: 14
summary: "One A/B test is statistics. A thousand at once are a distributed system. Assignment without a database, layers, automatic brakes, and why 61 wins don't add up."
outcomes:
  - Design assignment without storing it and without a network call
  - Let many tests run at the same time without them disturbing each other
  - Make experiments more sensitive without having more people
  - Build automatic checks against broken and harmful tests
key_points:
  - The group follows from a hash of user and experiment. So everyone calculates the same without asking.
  - Log the exposure at the moment the difference becomes visible, in both groups.
  - Behaviour from before the test explains a large part of the noise. CUPED takes it out.
  - First check whether the test is intact, and only then look at the result.
  - Keep a small group without all the innovations. Only it shows what the whole year brought.
references:
  - {kind: paper, title: "Overlapping Experiment Infrastructure: More, Better, Faster Experimentation", url: "https://research.google/pubs/overlapping-experiment-infrastructure-more-better-faster-experimentation/", source: Google, minutes: 30, why: "The origin of layers and domains. Nearly every platform is built like this today."}
  - {kind: paper, title: "Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data", url: "https://exp-platform.com/Documents/2013-02-CUPED-ImprovingSensitivityOfControlledExperiments.pdf", source: Microsoft, minutes: 30, why: "CUPED. A small formula that can halve the variance."}
  - {kind: article, title: "Deep Dive Into Variance Reduction", url: "https://www.microsoft.com/en-us/research/articles/deep-dive-into-variance-reduction/", source: Microsoft, minutes: 15, why: "Explains when CUPED helps a lot and when hardly at all."}
  - {kind: article, title: "CUPED Explained", url: "https://www.statsig.com/blog/cuped", source: Statsig, minutes: 10, why: "The same calculation, more gently, with pictures."}
interview:
  - q: How do you assign users to groups for thousands of experiments, without slowing anything down?
    level: staff
    a: "I don't store it, I calculate it. A hash of the experiment's salt and the user ID gives a number between 0 and 9,999, and ranges of it belong to the groups. The configuration of all running experiments is distributed to the servers and cached there, so the decision takes microseconds and also works when the platform is down. The same user always gets the same group, and because of the salt, different experiments are independent."
  - q: Two teams are testing on the same page at the same time. Is that a problem?
    level: staff
    a: "Usually not. If both assign independently, each group of one test contains the same mix of the other, and the effect of the other cancels out. It gets difficult if the changes affect each other, such as black text in one and a black background in the other. For that, there are layers. Within a layer, a user is in at most one experiment, and between layers it's independent. What could collide goes into the same layer."
---
A delivery service in Ahmedabad has understood what A/B tests are. In the first year they run eight. In the second there are eight **hundred**, by forty teams, at the same time.

Now it's no longer about statistics alone. It's about a system that decides, logs, calculates and warns for every page view. And **trust** matters most. If people don't believe the results, all of it was for nothing.

:::slides
title: The parts of the platform
nodes:
  c: doc 0,0 Configuration | who gets what
  a: service 5.4,0 App
  l: stream 10.8,0 Exposure
  m: stream 10.8,3 Events | orders …
  s: worker 5.4,3 Evaluation
  d: panel 0,3 Result
frames:
  - title: "Decide"
    text: "The configuration lies on every server. The app computes the group itself, without asking anyone."
    links: ["c ~> a: every minute"]
    hot: [a]
  - title: "Log"
    text: "At the moment the difference becomes visible: who, which experiment, which group, when."
    links: ["a ~> l: saw variant B"]
    hot: [l]
  - title: "Connect"
    text: "Exposure and later orders are joined. **Only what happened after the first exposure counts.**"
    links: ["l ~> s", "m ~> s"]
    hot: [s]
  - title: "Check, then show"
    text: "First it's checked whether the test is intact. Only then does a result appear."
    links: ["s ~> d"]
    hot: [d]
:::

## Don't store, calculate

Someone sees the new checkout at 8 in the morning. At 1 p.m. it has to be the new one again, and on the tablet in the evening too.

You could store that. Then every page view needs a database query, for eight hundred experiments. And if this database is down, the app is down.

```python
def bucket(user_id, salt):
    return int(sha256(f"{salt}:{user_id}".encode()).hexdigest(), 16) % 10_000

# "checkout-v2":  0–4,999 old,  5,000–9,999 new
```

A hash always gives the same for the same input, and still looks random. **No memory, no network, the same answer everywhere.**

The `salt` is different in each experiment. That makes them independent: whoever is in "new" in one is just as likely to be in "old" or "new" in the next.

:::quiz
questions:
  - q: "A test is extended from 10% to 50% of people. What mustn't happen?"
    options: ["That people who had the new version suddenly get the old one", "That new people join", "That the salt stays the same", "That the logs get bigger"]
    answer: 1
    why: "So only **extend** the ranges and don't rearrange them, and leave the salt alone. Whoever was in stays in."
  - q: "All experiments use the same salt. What's the result?"
    options: ["Nothing, it's only a name", "The same people are always in the 'new' group, and effects of different tests get mixed up", "The hash gets slower", "The groups become unequal in size"]
    answer: 2
    why: "Half of the people would get all the innovations and the other half none. Nobody could tell which one did it."
:::

## Many at once

Do tests disturb each other? With independent assignment, usually not. In both groups of test A, there's the same mixture of test B. What B does cancels out.

Except when two changes **collide**: one makes the text white, the other the background. For this there are **layers**.

:::compare
title: How many tests can a person be in?
tabs:
  - label: Only one
    text: |
      Nothing collides. But with 800 tests, 0.1% of the people are left for each. Far too few to see anything.
  - label: In all of them
    text: |
      Everyone's in everything. Maximum number of people per test. Dangerous where two change the same thing.
  - label: In layers
    text: |
      Layer "checkout", layer "search ranking", layer "colours".

      **Within** a layer you're in at most one test. **Between** the layers it's independent. So collisions are excluded where they threaten, and everywhere else you use all the people.
:::

## See more with the same people

People differ a lot. Some order twenty times a month, some never. This noise covers up small effects.

But much of it you **already knew before the test**. Whoever ordered 20 times last month will do so this month too, with either version. So deduct what was to be expected:

```text
adjusted value = this month − θ × (last month − average of last month)
```

This is called **CUPED**. The average difference stays right, because chance has distributed the earlier behaviour evenly. Only the noise gets smaller. If the two months are correlated at 0.7, the variance falls by half (0.7² ≈ 0.49), and **you need half the people**.

One rule: only use values from **before** the first exposure. Something measured during the test could have been influenced by it, and then you'd be deducting part of the effect.

:::bars
title: Days until the same effect is visible
unit: days
caption: "An example with a correlation of 0.7. For new customers without a history, it brings nothing."
items:
  - {label: "Without CUPED", value: 28}
  - {label: "With CUPED", value: 14}
:::

## +12%, and something's wrong

"New restaurant cards: +12%, interval +10% to +14%." The best result of the year.

Kiran distrusts good news and checks one number: how many people are in each group? Planned 50/50. Actually **1,000,000 and 958,000**.

With so many people, that isn't chance. The new cards crashed on old phones **before** the exposure was logged. On those phones there are people who order rarely. They're missing from the new group, so its average looks better. **The entire gain was these missing people.**

:::cards
title: What the platform checks before it shows a result
items:
  - {front: "Are the group sizes right?", back: "**Sample ratio mismatch.** If the split doesn't fit the plan, no result is shown, just a warning. It's the most important check of all."}
  - {front: "Does nothing really give nothing?", back: "**A/A test.** Both groups get the same thing. In 5% of them, a \"significant\" difference may appear. If it's 15%, the evaluation is wrong."}
  - {front: "Were they equal before?", back: "Compare the groups in the week **before** the test. If they already differed then, it isn't the change."}
  - {front: "Are all the data there?", back: "Mobile apps often send events days later. Mark fresh days as provisional."}
:::

## Friday, 7:52 p.m.

A test in the payment page has been running since 7. On an old Android version, the "Pay" button does nothing any more. It's the strongest hour of the week. **The team is already on its way home.**

A platform mustn't rely on someone looking. Every few minutes it checks a few important numbers: errors, crashes, successful payments. If they collapse, it **switches the test off by itself** and wakes the team afterwards.

So as not to fall for chance with so many checks, it takes a method that allows for constant looking (sequential testing), and a high bar: only stop for large, clear damage.

:::order
prompt: A test from the idea to the decision
items:
  - "Write down the assumption, main metric, guardrails and duration"
  - "Start with 1%, with the automatic brake on"
  - "Extend to 50% if nothing's broken"
  - "Wait for the planned duration"
  - "Check whether the test is intact"
  - "Read the result and decide, and write down the reason"
why: "The first point protects against choosing a metric afterwards that happens to look good. The last one, against repeating the same test in two years."
:::

## Sixty-one wins

At the end of the year, somebody adds up: 61 successful tests, +1.8%, +2.9%, +3.4%… together **+74%**. The company grew by 11%.

Nobody lied. Several things come together:

- **The winner's curse.** You pick the ones that turned out best. Some of them were lucky, so their true effect is smaller than measured.
- **Novelty.** Part of the effect fades after weeks.
- **Overlap.** Two improvements to the same moment don't both bring their full effect.

:::sort
prompt: How do you find out the true sum?
buckets: [Shows it, Doesn't show it]
items:
  - {text: "1% of people get none of the year's innovations, and are compared at the end", into: Shows it, why: "The **holdout**. It measures everything together, with all overlaps and after the novelty has gone."}
  - {text: "Add up all the individual effects", into: Doesn't show it, why: "Counts luck and overlap in full."}
  - {text: "Repeat a big win half a year later the other way round", into: Shows it, why: "Take it away from a small group again. If it was real, you'll see it."}
  - {text: "Compare sales with last year", into: Doesn't show it, why: "Contains market, prices, advertising and weather."}
:::

:::video
youtube_id: ojewuOMxJ0c
title: "WTF is variance reduction in A/B testing?"
channel: Simon Jackson
minutes: 50
why: "Takes its time over why less noise is worth as much as more people."
:::

:::think
prompt: |
  Your platform is meant to cover the dispatching of delivery riders too. A team tested by order: half of the orders get priority for the nearest rider. Result: −18% delivery time. After the launch for everyone: −1%. What happened, and what does the platform need for such tests?
answer: |
  **The treated orders took the riders away from the others.** The new group got faster **because** the old one got slower. The difference between the groups was real, and it can't be repeated once everyone has priority. If everyone has priority, nobody has.

  The basic assumption was broken: what one group gets mustn't affect the other.

  **What the platform needs:** other units than people or orders.

  - **Switchback:** the whole city switches between old and new every 60 minutes or so, in random order. The unit is the time slot. Leave out the first minutes after each switch, because riders are still under way from the old rule.
  - **By region**, if cities hardly share riders.

  The evaluation has to calculate with the number of **time slots**, not of orders. 50,000 orders in 200 slots are 200 observations. Otherwise everything looks significant. That's the mistake a platform should make impossible: when creating the test, it asks "do the units share something scarce?" and then suggests the right kind of split.
:::
