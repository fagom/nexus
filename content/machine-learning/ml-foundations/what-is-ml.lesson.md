---
title: What machine learning is
level: beginner
minutes: 13
summary: When rules stop getting better, let a program find them in examples. And know the cases where a rule is still the right answer.
outcomes:
  - Say in one sentence how machine learning differs from ordinary code
  - Tell the four kinds of learning apart by where the answers come from
  - Turn a product wish into a prediction a model can make
  - Recognise problems that need a rule and not a model
key_points:
  - Ordinary code turns rules and input into answers. Machine learning turns inputs and answers into rules.
  - The kinds of learning differ in one thing, namely where the signal "that's right" comes from.
  - Training and serving are two separate systems with different needs.
  - "Before you train anything, write down four things: what is predicted, from what, when, and what happens afterwards."
  - Start with a simple rule. It's your baseline, your fallback and sometimes all you need.
references:
  - {kind: article, title: "Rules of Machine Learning", url: "https://developers.google.com/machine-learning/guides/rules-of-ml", source: Google, minutes: 40, why: "43 rules from practice. Rule 1 says not to be afraid of launching without machine learning."}
  - {kind: course, title: "Introduction to Machine Learning Problem Framing", url: "https://developers.google.com/machine-learning/problem-framing", source: Google, minutes: 45, why: "Shows how to get from a business goal to a prediction, step by step."}
  - {kind: paper, title: "Hidden Technical Debt in Machine Learning Systems", url: "https://research.google/pubs/hidden-technical-debt-in-machine-learning-systems/", source: Google, minutes: 30, why: "Explains why the model is only a small box in the middle of a large system."}
interview:
  - q: How would you turn "show users more relevant notifications" into a machine learning problem?
    level: intermediate
    a: "I'd predict the probability that this user opens this notification now, from the user, the content and the time. The labels are in the logs of notifications we've already sent. We send if that probability, minus a cost for annoying people, is above a limit. I wouldn't judge it by opens alone, because a loud title gets opens too. In an A/B test I'd watch long-term use and how many people switch notifications off."
  - q: Why not simply write rules?
    level: beginner
    a: I'd start with rules, because they're quick to build and give me a baseline. I'd change over when new rules break as much as they fix, when the input is open-ended, such as language or pictures, and when we already have many examples with the right answer. If the rule is known and has to be exact, like a tax calculation, I'd stay with code.
---
A software company gets 2,000 support tickets a day. Each has to go to the right team: billing, bugs or accounts.

You write a few rules. If the text contains "charged", it goes to billing. If it contains "error", it goes to bugs. On Friday it works well.

On Monday someone writes: "I get an **error** when I try to pay my **invoice**." And another customer writes in a mix of Hindi and English that money was taken but the upgrade never happened. No rule fits.

## Where rules stop helping

So you add rules. After six months there are 400 of them, and 71% of the tickets go to the right place (an example). It doesn't get better any more, and there's a reason.

**Every new rule fixes about as much as it breaks.** Rules get in each other's way. Their order matters. And there's no finished list of the ways to say "you took my money".

:::bars
title: Rules get you a long way at first, and then no further
unit: "%"
caption: "Tickets sent to the right team, by number of rules. Numbers are an example."
items:
  - {label: "25 rules", value: 40}
  - {label: "100 rules", value: 60}
  - {label: "200 rules", value: 69}
  - {label: "400 rules", value: 71}
:::

But the company owns something valuable. For three years, people have been sorting tickets by hand. In the database there are 80,000 tickets, each with the right team next to it. **The answers are already there.**

Machine learning is this move: you don't write the rule. You let a program search for a rule that gets those 80,000 right.

:::slides
title: The same box, filled in a different way
nodes:
  r: user 0,0 You | write rules
  t: doc 0,3 Ticket
  b: dataset 5,0 80,000 examples | ticket + team
  m: model 5,3 Model | the rule
  a: queue 10.6,3 Team
frames:
  - title: "Ordinary code"
    text: "You think up the rule and type it in. **Rules + input = answer.**"
    links: ["r -> m: 400 rules", "t ~> m", "m ~> a"]
  - title: "Training"
    text: "Now the program sees examples with their answers. It adjusts its numbers until it gets most of them right. **Inputs + answers = rule.**"
    links: ["b ~> m: training"]
    hot: [m]
  - title: "Use"
    text: "The finished model gets a ticket it has never seen, and says which team it belongs to. Nobody told it that \"charged twice\" is about money. It found that in the examples."
    links: ["t ~> m", "m ~> a: billing, 97%"]
:::

Four words you'll need all the time:

| Word | In our case |
|---|---|
| **Example** | one old ticket |
| **Feature** | what the model may look at, here the text |
| **Label** | the right answer, here the team |
| **Model** | the function that comes out, in practice a pile of numbers called **weights** |

The model also gives you something the rules never did: **how sure it is**. "Charged twice" is 97% billing. "Hi, quick question" is 38% anything. You let the first one through automatically, and give the second to a person.

:::quiz
questions:
  - q: "The company launches a new product called Payroll. What does the model need so that it sorts these tickets well?"
    options: ["New rules for the word 'payroll'", "Nothing, it learns on its own while running", "Examples of such tickets with the right team, and another round of training", "A larger computer"]
    answer: 3
    why: "The model only knows what was in its examples. For a few weeks people sort the new tickets by hand, and then it's trained again with them. Most models don't learn while they run."
  - q: "What is a label?"
    options: ["The name of the model", "A column the model may look at", "The confidence of the prediction", "The right answer to an example"]
    answer: 4
    why: "In the training data it stands next to every example. What the model may look at are the features."
:::

## Where do the answers come from?

Here we were lucky, because people had already sorted the tickets. Often nobody has. The kinds of learning are best told apart by exactly that question.

:::compare
title: Four sources for "that's right"
tabs:
  - label: Supervised
    text: |
      **The right answer stands next to every example.** Ticket → team. Loan application → repaid or not.

      The label needn't be typed by a person. Often reality supplies it: did they click? Did the money come back?

      By far the most common kind in companies.
  - label: Unsupervised
    text: |
      **There's no answer, only data.** You're looking for patterns: which customers are alike? Which payment looks like no other?

      Useful for exploring. Hard to judge, because nothing tells you whether the result is right.
  - label: Self-supervised
    text: |
      **The data itself is the answer.** Cover up the next word in a sentence and let the model guess it. Then uncover it.

      So every text on the internet becomes an exercise with a solution. This is how large language models begin.
  - label: Reinforcement
    text: |
      **There's a reward, but no sample answer.** The program tries something and learns afterwards how well it went. A game is won or lost.

      Strong where you can try things a million times. Difficult where every attempt affects a real customer.
:::

:::sort
prompt: Which kind of learning is it?
buckets: [Supervised, Unsupervised, Self-supervised]
items:
  - {text: "Estimate a flat's price from 50,000 past sales", into: Supervised, why: "The price paid is the label, and it's in the records."}
  - {text: "Divide shoppers into groups that behave alike", into: Unsupervised, why: "Nobody has said beforehand which groups there are."}
  - {text: "Hide a word in the text and let the model guess it", into: Self-supervised, why: "The solution was in the text the whole time."}
  - {text: "Detect a defect from photos an inspector has marked", into: Supervised, why: "The inspector's mark is the label."}
:::

## Two systems, not one

You've trained the model on your laptop. 92% right. "Great," says your manager, "switch it on."

At this point many people notice that they're missing half of it. **Training** and **use** are two different systems.

:::diagram
title: What's behind "we have a model"
nodes:
  d: dataset 0,0 Old tickets
  t: worker 4.6,0 Training | hours, nobody waits
  m: model 9.4,0 Model | version 12
  n: user 0,3 New ticket
  s: server 4.6,3 Service | milliseconds
  q: queue 9.4,3 Team
links: ["d -> t", "t -> m", "m ..> s: new version", "n ~> s", "s ~> q", "q ..> d: corrections"]
hot: [t, s]
caption: "Above, it's about thoroughness. Below, somebody is waiting. The dashed line back from the team is worth the most, because corrections are new examples."
:::

Training may take hours, and if it fails, you run it again. In use, an answer has to come in milliseconds, day and night. Most of what this course is about lies between those two halves.

## From a wish to a prediction

"Make the notifications more relevant." You can't train that. A model can only **predict something**. So before the first line of code, four questions need an answer:

1. **What** do we predict? "Will this person open this notification within an hour?"
2. **From what?** Only from things known at the moment of sending.
3. **When** and how fast? Once a night for everyone, or live?
4. **And then?** Who does what with the number?

The last one is forgotten most often. A prediction that changes nothing isn't worth anything.

:::order
prompt: Put the start of a project in a sensible order.
items:
  - "Clarify which decision should get better"
  - "Define what is predicted, from what and when"
  - "Build a simple rule and measure how good it is"
  - "Collect examples and check them"
  - "Train a first small model and compare it with the rule"
why: "The rule comes before the model. Without it you don't know whether 85% is good. And often the comparison shows that the rule is already enough."
:::

## When to leave it alone

"We should use AI to calculate the sales tax." You could. Take a million invoices, train, and get 98.5% right.

Then **one invoice in 67 is wrong**, and it goes to the tax office. The rule is written in the law. It takes twenty lines of code and is always right.

:::cards
title: Model or rule? Decide before turning the card.
items:
  - {front: "Is this password long enough?", back: "**Rule.** The answer is exact and known."}
  - {front: "Is there a cat in this photo?", back: "**Model.** Everyone can see it, and nobody can write down how."}
  - {front: "A new shop with 40 orders should predict demand", back: "**Rule, for now.** There are far too few examples. Take last week's figure and collect data."}
  - {front: "Reject a loan, and give the legal reason", back: "**Careful.** If every decision has to be explained, a simple model with few features or a rule is often better than a strong one nobody can explain."}
:::

A model suits you when the rule can't be written down, there are plenty of examples, and **some mistakes are acceptable**. If one of the three is missing, stop and think again.

:::video
youtube_id: nKW8Ndu7Mjw
title: "The 7 steps of machine learning"
channel: Google Cloud Tech
minutes: 10
why: "Goes once through the whole process, from collecting data to predicting, with beer and wine as the example."
:::

:::think
prompt: |
  A delivery service wants to "use AI so that fewer parcels are returned". Turn that into a prediction: what, from what, when, and what happens then? And what would be a simple rule for comparison?
answer: |
  One possible version:

  **What:** the probability that nobody is at home at the planned time, so the delivery fails.

  **From what:** address, day of the week, time window, type of building and earlier attempts at this address. Not the note "nobody opened". That only exists afterwards.

  **When:** in the evening, for all of the next day's parcels. So it can run overnight, and speed isn't a problem.

  **And then:** above 40%, the customer gets a message with a choice of a different time or a pickup point. That's the part that saves money. The number alone doesn't.

  **Rule for comparison:** send the message to everyone who had a failed delivery in the past three months. If the model barely beats that, keep the rule.
:::
