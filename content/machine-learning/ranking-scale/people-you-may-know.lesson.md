---
title: People you may know
level: staff
minutes: 14
summary: "Friends of friends sounds like one line of SQL. Then come accounts with a million contacts, the question of who'd accept at all, and suggestions that must never be made."
outcomes:
  - Compute friends of friends on a graph with a billion nodes
  - Defuse nodes with extremely many connections
  - Choose a goal that also counts for the person on the other side
  - Recognise suggestions that are correct and still do harm
key_points:
  - Shared contacts are the strongest sign. They count for more, the fewer contacts the connecting person has.
  - A few accounts with very many contacts decide the running time. Cap them.
  - Optimise accepted requests and not sent ones.
  - Compute in advance, filter at the moment of display. Blocks have to apply at once.
  - Not everything true may be shown. This list of exceptions is part of the design.
references:
  - {kind: article, title: "Building a Large-Scale Recommendation System: People You May Know", url: "https://www.linkedin.com/blog/engineering/recommendations/building-a-large-scale-recommendation-system-people-you-may-know", source: LinkedIn, minutes: 12, why: "How the inventors of the feature build it today, with several sources, ranking and fairness."}
  - {kind: paper, title: "Graph Convolutional Neural Networks for Web-Scale Recommender Systems", url: "https://arxiv.org/abs/1806.01973", source: Pinterest, minutes: 35, why: "PinSage. Embeddings from neighbours, with 3 billion nodes, through clever sampling."}
  - {kind: paper, title: "Inductive Representation Learning on Large Graphs", url: "https://arxiv.org/abs/1706.02216", source: Stanford, minutes: 30, why: "Why you only draw a few neighbours per node, and how new people get a vector."}
interview:
  - q: Your friends-of-friends job hangs at 99 percent for hours. Why, and what do you do?
    level: staff
    a: "Skew. Pairs arise via each shared contact, so with the square of the number of contacts. An account with a million of them gives 500 billion pairs and lands in one partition. I'd first cap, so nobody with more than say 5,000 contacts acts as a connector, because that says little anyway. If I need them, I take a random sample of their contacts. And I'd spread large keys over several partitions."
  - q: What metric would you optimise, and with what guardrail?
    level: staff
    a: "Accepted connections that lead to something, such as an exchange within 30 days. Not sent requests, because you raise those by suggesting people who get a lot of them. The guardrail is on the receiving side, so requests received per person, share ignored or reported, and suggestions hidden. I also look at how the suggestions are distributed, because otherwise a few popular people get most of the requests."
---
Nisha joins a professional network, enters their university and their employer, and adds two colleagues. The next day there's a row of faces:

> **Rohit Menon**, 12 shared contacts
> **Ananya Das**, you both studied at CUSAT

"How does it know that?" Nisha didn't tell it. But **the others** did.

## Who do you both know?

You meet a stranger at a wedding. After a minute, everyone does the same: "Where did you study? Do you know Jacob?" By the third name you both know, you're fairly sure that you should already know each other.

So the most important source is simple: **friends of friends**, sorted by the number of shared contacts. One improvement brings a lot: not every shared contact says the same.

:::slides
title: Not every shared contact counts the same
nodes:
  n: user 0,1.5 Nisha
  j: user 5,0 Jacob | 40 contacts
  s: user 5,3 A star | 900,000 contacts
  r: user 10.4,0 Rohit
  x: user 10.4,3 Someone
frames:
  - title: "Two paths"
    text: "Nisha is connected with Rohit through Jacob, and with someone else through a star. One shared contact each."
    links: ["n -> j", "j -> r", "n -> s", "s -> x"]
  - title: "Jacob says a lot"
    text: "Jacob knows 40 people. If he knows both of them, they probably come from the same place."
    links: ["n ~> j", "j ~> r: 1 ÷ log(40) = 0.27"]
    hot: [j, r]
  - title: "The star says little"
    text: "900,000 people follow the star. That two of them have something to do with each other is close to chance."
    links: ["n -> s", "s -> x: 1 ÷ log(900,000) = 0.07"]
    hot: [s]
:::

This weighting (it's called *Adamic-Adar*) fits into one line and is hard to beat. In addition there are other sources: same employer at the same time, same school year, invited from the address book.

## 99%, and then nothing more

In the test, the nightly job runs beautifully. On the real graph, it reaches 99% after 50 minutes. **Then it stands still for eleven hours, until the disk is full.**

Look at how pairs come about. Every contact gives as many pairs as there are combinations of the people they know:

:::bars
title: Pairs created by a single account
unit: million
caption: "n × (n − 1) ÷ 2. The number of contacts grows by 10, the pairs by 100."
items:
  - {label: "500 contacts", value: 0.12}
  - {label: "5,000 contacts", value: 12.5}
  - {label: "50,000 contacts", value: 1250}
:::

An account with a million contacts creates 500 **billion**. And because everything about one account is processed in one place, a single machine is still calculating when all the others are done.

The solution is pleasantly simple. **Whoever has more than 5,000 contacts doesn't count as a connector.** That sounds like a compromise, but we've just seen that such contacts hardly say anything. You leave out the most expensive part, and lose the least useful.

:::quiz
questions:
  - q: "Why does the number of contacts have a squared effect?"
    options: ["Because the graph has two directions", "Because of the storage format", "Because it's computed twice", "Each pair of a person's contacts becomes a possible suggestion"]
    answer: 4
    why: "If Jacob knows 40 people, there are 780 pairs that he connects."
  - q: "The cap at 5,000 removes 0.1% of accounts. How much computing time does that save?"
    options: ["About 0.1%", "Nothing, they're distributed", "Possibly the largest part, because the few large ones create most of the pairs", "Exactly half"]
    answer: 3
    why: "With skewed distributions, the tail decides the time. So always look at the largest keys, not at the average."
:::

## Will they accept?

A thousand candidates, five of which will be looked at. If you simply sort by shared contacts, at the top there's often somebody who **never accepts anything**, or Nisha's ex-boss, whom Nisha knows perfectly well and doesn't want.

So a model predicts, and there are **two** people involved:

```text
value = P(Nisha sends a request) × P(the other person accepts)
```

:::compare
title: What does the goal reward?
tabs:
  - label: Sent requests
    text: |
      +23% in the experiment, a rocket in the chat.

      Three months later: far more requests are ignored, and popular people get 40 a day and switch off notifications. **The success on one side was the burden on the other.**
  - label: Accepted requests
    text: |
      Better. Both wanted it.

      But strongly in favour of people who accept everyone.
  - label: Accepted and used
    text: |
      Both have been in touch within 30 days. Slow, rare, and closest to what it's for.

      In practice, optimise for the second and watch the third.
:::

And an ordinary A/B test measures this badly: if Nisha is in the new group and Rohit in the old one, Nisha's request affects Rohit too. So split by **groups who know each other**, and look at what the receivers experience.

## Prepared overnight, checked live

Suggestions change slowly. So they're computed at night and 200 per person are put aside. When Nisha opens the app, the service only fetches the list.

**Only?** Since last night, Nisha may have blocked someone. Someone may have deleted their account. They may already be connected.

:::order
prompt: What happens in the 40 milliseconds?
items:
  - "Fetch the 200 prepared suggestions"
  - "Fetch the current list: contacts, blocked in both directions, already hidden, open requests"
  - "Remove all of these"
  - "Leave out deleted and locked accounts"
  - "Put the rest in order and show five"
why: "The expensive part is old and that's fine. What concerns safety has to be from this second. If the block list can't be reached, show no suggestions at all."
:::

One exception needs more speed. It's Arvind's first day at work. At 10:15 they connect with their team lead. At 10:16, their colleagues should appear, **not tomorrow**. So with each new connection, a small update runs only for these two: take the new contact's contacts, weight, and mix in.

## True, and still not to be shown

Four suggestions that the system could make as designed. Read them as the person who receives them.

:::cards
title: What's the harm here?
items:
  - {front: "\"You and Sara both have Dr Kurian in your contacts.\"", back: "Dr Kurian is a psychiatrist. The suggestion tells two patients about each other. **Never name such a contact as the reason, and don't use address books like that at all.**"}
  - {front: "Someone who left a violent relationship is suggested to their former partner", back: "There are many shared contacts, so the score is very high. Blocks have to work in both directions and also cover **new** accounts by the same person, as far as recognisable."}
  - {front: "\"Do you know him? He was in your address book\"", back: "The other person never signed up. Their data come from others. Legally and humanly delicate: don't build shadow profiles."}
  - {front: "A pupil is suggested to an unknown adult", back: "A shared school isn't enough here. **Minors aren't suggested to unknown adults**, as a fixed rule and not as a deduction."}
:::

None of these cases is a mistake in the calculation. **The model has recognised correctly and still caused harm.** That's why this list is made at the start, together with people from safety and data protection, and not after the first newspaper article.

:::sort
prompt: How do you treat it?
buckets: [Hard rule before display, Feature in the model]
items:
  - {text: "One of the two has blocked the other", into: Hard rule before display, why: "No score may outweigh that."}
  - {text: "Number of shared contacts, weighted", into: Feature in the model, why: "The core of the prediction."}
  - {text: "Nisha has hidden this suggestion twice", into: Hard rule before display, why: "They answered. Asking again is disrespectful."}
  - {text: "The other person rarely accepts requests", into: Feature in the model, why: "It lowers the probability, nothing more."}
:::

:::video
youtube_id: F6Irf8Ow06g
title: "Designing Linkedln's People you may know | End-to-End ML System Design"
channel: Jatin Wadhwa
minutes: 59
why: "Goes through the whole system once at the whiteboard. Watch whether safety and the receiver's side come up."
:::

:::think
prompt: |
  A university wants "find study partners" in its app: 30,000 students, suggestions by shared courses. What can you take over from this lesson, what don't you need, and which exceptions would you clear up beforehand?
answer: |
  **Take over:** the weighting. A shared seminar with 12 people says far more than the introductory lecture with 900. Same formula, course in place of contact. And the two-sided view: suggest only those who are looking too.

  **Don't need:** clusters, nightly mass computation, neural networks. 30,000 students with 6 courses each are 180,000 rows. A query on demand takes milliseconds. Even the large lecture with 900 people is no problem.

  **A better source than courses:** just ask. "What are you looking for help with? When do you have time?" That's more accurate than any derivation.

  **Clear up beforehand:**

  - Taking part is voluntary, **off by default**. A list of courses can reveal something, for example about religion or state of health.
  - Blocking works in both directions and at once.
  - No reasons that reveal too much ("repeating the exam").
  - What happens with someone who never gets a match? Perhaps offer them groups, so that nobody gets the message "nobody for you".
:::
