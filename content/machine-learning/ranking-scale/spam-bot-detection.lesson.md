---
title: Spam and bots
level: staff
minutes: 14
summary: "An opponent who reads along, tries things out and adapts. How several cheap layers, graded responses and a view of connections help, and why 98% precision proves nothing."
outcomes:
  - Build a defence in layers, from cheap to expensive
  - Respond in steps depending on certainty, and not only block
  - Recognise groups that look inconspicuous one by one
  - Measure honestly, although blocked cases supply no answers
key_points:
  - Other models work against chance. This one works against someone who adapts.
  - Cheap filters first. The expensive model and people see only what's left.
  - Between "allow" and "block" there are many steps. In the uncertain area, a small hurdle is best.
  - One fake account looks harmless. Forty with the same phone don't.
  - Without a small random share that's let through, nobody knows how many innocent people you block.
references:
  - {kind: paper, title: "Inductive Representation Learning on Large Graphs", url: "https://arxiv.org/abs/1706.02216", source: Stanford, minutes: 30, why: "GraphSAGE. Computes an embedding for a node from its neighbours, for new accounts too."}
  - {kind: docs, title: "PyTorch Geometric", url: "https://pytorch-geometric.readthedocs.io/en/latest/", source: PyG, minutes: 20, why: "The usual library for learning on graphs, with examples."}
  - {kind: article, title: "Data Distribution Shifts and Monitoring", url: "https://huyenchip.com/2022/02/07/data-distribution-shifts-and-monitoring.html", source: Chip Huyen, minutes: 40, why: "Shifts in general. With spam, someone causes them on purpose."}
  - {kind: article, title: "Rules of Machine Learning", url: "https://developers.google.com/machine-learning/guides/rules-of-ml", source: Google, minutes: 40, why: "Rule 34 explains how to get clean data in filtering, by letting through a small held-out share."}
interview:
  - q: How do you estimate the recall of a spam system?
    level: staff
    a: "Not from the blocked cases, they only give precision. I need to know what got through. For that, I draw a random sample from everything allowed and have people judge it, more heavily among medium scores, and with weights I calculate back to the whole. Reports by users are an additional sign, but they only find what annoys people. The result has a range, and I'd state it, for example 70 to 80 percent."
  - q: Why not show the user precisely why they were blocked?
    level: advanced
    a: "It's a balance. An honest person needs to know what they can do, so I name the area and the way to appeal. The attacker would like to know which signal caught them, because then they change exactly that. So I say 'this advert appears to break our rules on advance payments', but not 'your phone is linked to 40 accounts'. The law may require a reason too, so I'd clear that up with the legal team."
---
A classified ads app. Someone offers a lovely flat for ₹7,000 a month. The "landlord" would like a ₹2,000 booking fee in advance. The flat doesn't exist.

You build a filter: adverts with "booking fee" get blocked. On Monday, it catches 400 a day. On Thursday, 30. Has the fraud stopped?

No. **It's now called "b00king amount", and it's in the photo.**

That's what makes this area special. The weather doesn't read your code. **This opponent does.**

:::sort
prompt: Does the subject adapt to the model?
buckets: ["Yes", "No"]
items:
  - {text: "Predict rain", into: "No", why: "The cloud doesn't care about your prediction."}
  - {text: "Recognise fake reviews", into: "Yes", why: "Whoever sells them earns by getting through."}
  - {text: "Read handwritten postcodes", into: "No", why: "Nobody writes badly on purpose to fool the machine."}
  - {text: "Find bots that buy up concert tickets", into: "Yes", why: "With every countermeasure, a new version appears."}
:::

It follows that no measure lasts forever. What counts is **how expensive you make it for the other side**, and how fast you can respond.

## Like at the airport

600,000 adverts a day, 200 milliseconds each. Kamla wants to sell a sofa and mustn't notice any of the checks.

At the airport, not everyone gets the same check either. Everybody goes through the gate. Some get their bags opened. Very few go to a separate room.

:::slides
title: Each layer passes on less
nodes:
  a: crowd 0,1.5 600,000 adverts
  r: guardrail 4.4,1.5 Rules | 1 ms
  m: model 8.8,1.5 Model | 20 ms
  g: search 13.2,1.5 Connections | minutes
  p: user 17.6,1.5 People
frames:
  - title: "Rules"
    text: "Known bad links, 50 adverts in a minute, the same photo for the thousandth time. Catches the crude part, costs almost nothing, and can be changed **within minutes**."
    links: ["a ~> r: everything"]
    hot: [r]
  - title: "Model"
    text: "Text, picture, price compared with similar ones, age of the account, pace. Gives a number between 0 and 1."
    links: ["r ~> m: 580,000"]
    hot: [m]
  - title: "Connections"
    text: "Runs in the background: who shares a device, bank account or photos with whom? Can also take something down **afterwards**."
    links: ["m ~> g: conspicuous ones"]
    hot: [g]
  - title: "People"
    text: "A few thousand a day that nobody is sure about. Their decisions are at the same time the best training examples."
    links: ["g ~> p: 2,700"]
    hot: [p]
:::

## 0.71

The model gives an advert for a games console 0.71. New account, slightly cheap, third advert today. Is that fraud?

Out of a hundred such adverts, seventy are fraud and **thirty are students selling a console before their exams**. If you block all of them, you hit thirty innocent people. If you let all of them through, seventy people get cheated.

So don't choose only between yes and no:

:::cards
title: Steps between allowing and blocking
items:
  - {front: "0.2 to 0.5: let through, less visible", back: "The advert appears, but not right at the top. Costs an honest person little and a fraudster much."}
  - {front: "0.5 to 0.8: a small hurdle", back: "\"Please take a photo of the console next to today's date.\" **The student does that in a minute. Someone with 500 fake adverts can't.** At the same time you get a label."}
  - {front: "0.8 to 0.97: a person has a look", back: "Hold it back for an hour until someone has decided."}
  - {front: "Above 0.97: block", back: "With a reason and a way to appeal. Even at 0.98, two in a hundred are innocent."}
:::

:::quiz
questions:
  - q: "What makes a good hurdle for the uncertain area?"
    options: ["It's difficult for everyone", "It's as secret as possible", "It lasts for several days", "It costs an honest person little, and someone who has to do it a thousand times a lot"]
    answer: 4
    why: "Fraud lives from quantity. What takes a minute once takes a week for 10,000 accounts."
  - q: "Why does the model run before the people and not the other way round?"
    options: ["People are less accurate", "Because the model is responsible in law", "Because people can manage a few thousand a day and not 600,000", "Because people are more expensive and less good"]
    answer: 3
    why: "People are better in hard cases. So send them exactly those."
:::

## Forty completely normal people

Deepak has an account in front of them. Sofa for sale, five weeks old, phone number confirmed, polite replies. The model says 0.08. **And it's right: there's nothing wrong with this account.**

Only when Deepak draws a line to everything it shares with others does it become visible:

:::diagram
title: Harmless one by one, clear together
nodes:
  a: user 0,0 Account 1 | sofa
  b: user 0,1.6 Account 2 | flat
  c: user 0,3.2 Account 3–40 | mixed
  d: client 6,0.6 1 device
  k: db 6,2.7 1 bank account
  x: guardrail 11.6,1.6 A ring
links: ["a -> d", "b -> d", "c -> d", "b -> k", "c -> k", "d -> x", "k -> x"]
hot: [d, k]
caption: "Forty normal people don't share a phone. But careful, a family of five does, and an internet café shares its address with hundreds."
:::

This is called a **graph**: accounts, devices and bank accounts are nodes, and what they share are edges. The simplest version is a feature such as "number of other accounts on this device". A *graph neural network* goes further and lets each node learn from its neighbours.

If one account is recognised, you can look at the rest of the ring straight away. That makes it really expensive for the opponent, because they don't lose one but all forty.

## 98% precision

The manager shows: "Of the blocked adverts, 98% were spam." Someone from finance asks: **"How do you know?"**

"We check a sample of the blocked ones." Good. But two things are missing from that:

- **How much gets through?** That isn't in the blocked pile.
- **How would a blocked advert have turned out?** Nobody ever finds out. The next model learns from the old one's decisions, and repeats its mistakes with more and more confidence.

:::compare
title: Honest measuring costs something
tabs:
  - label: Sample from what's allowed
    text: |
      A few hundred random adverts a day that **weren't** noticed go to people. Only that shows what you overlook.

      Draw more heavily where the model is unsure, and calculate it back.
  - label: Let a few through
    text: |
      0.5% of the cases that would normally be blocked are allowed and watched closely. Only this way do you learn whether the block was right.

      **Not for dangerous things.** Links to malware, or anything about children, aren't let through for statistics.
  - label: What really counts
    text: |
      Harm to people: money lost, reports per 10,000 visits. And on the other side: successful appeals.

      "Blocked adverts" is not a success. That number also rises when there's more spam.
:::

## They're trying you out

Deepak notices a strange spike: an unusual number of adverts score **just under 0.70**. That's where the hurdle begins.

That's no accident. Someone is sending the same advert in fifty variants and changing it until it gets through. They're **measuring your threshold.**

What helps: a threshold that varies slightly. Respond with a delay, so that it isn't clear which attempt was the problem. Count attempts per device and not just per account. And use the spike itself as a feature, because honest people don't try fifty versions of a sofa.

:::note
kind: warning
title: And when a layer fails?
text: "The counters are gone for 19 minutes. For each advert, the code asks \"how many in the last hour?\" and gets **nothing**. If that becomes 0, everyone counts as unsuspicious, and that's the moment someone will use. So \"unknown\" needs an answer of its own: known accounts carry on, new ones get the small hurdle."
:::

:::video
youtube_id: MZGuz-o7Fl0
title: "Fraud Detection with Graph Neural Networks"
channel: DeepFindr
minutes: 12
why: "Shows how neighbours in a graph become a prediction, using fraud as the example."
:::

:::think
prompt: |
  A petition platform suspects that bots are signing. The suggestion on the table: "CAPTCHA for everyone and block everything above 0.9." What would you do instead, and how would you know afterwards whether it works?
answer: |
  A CAPTCHA for everyone hits the many honest people, and those with a visual impairment hardest. And larger operators buy solutions for fractions of a cent.

  **Instead, in steps:**

  1. Accept every signature **straight away**, but count it only after a check. That way the attacker gets no signal about what was noticed.
  2. Rules: 300 signatures a minute from one address range, throwaway email domains.
  3. Look at groups: created in the same minute, names in alphabetical order, identical browsers. That says more here than any single signature.
  4. In the uncertain area, a confirmation by email or phone.

  **Nothing gets deleted**, only marked as "not counted", with a date and a reason. If something turns out to be wrong, it can be reversed.

  **How do I know?** Every week, write to 300 random counted signatures and ask whether they signed. The same for 300 uncounted ones. The first shows what gets through, the second whom we're doing wrong. Without the second number, I wouldn't switch the system on, because in a petition, an ignored honest person is a serious matter.
:::
