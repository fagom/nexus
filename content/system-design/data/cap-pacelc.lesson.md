---
title: CAP and what it really says
level: intermediate
minutes: 13
summary: Two data centres can no longer talk to each other. Does each go on answering, or does one keep quiet? You can't avoid the choice, only make it well.
outcomes:
  - Explain CAP without the misleading "two out of three"
  - Name the everyday trade-off that's left out of CAP
  - Choose the right strictness for each feature
key_points:
  - If the connection is cut, you can answer or be right, but not both everywhere.
  - Cuts happen whether you like it or not. So the only choice is what to do then.
  - Even without a cut, being right costs time, because the copies have to agree.
  - Decide for each feature, and not for the whole system.
references:
  - {kind: article, title: Please stop calling databases CP or AP, url: "https://martin.kleppmann.com/2015/05/11/please-stop-calling-databases-cp-or-ap.html", source: Martin Kleppmann, minutes: 20, why: "Why the labels are nearly always wrong, and what to ask instead."}
  - {kind: paper, title: Consistency tradeoffs in modern distributed database system design, url: "https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf", source: Daniel Abadi, minutes: 20, why: "The original of PACELC. Short and readable."}
  - {kind: docs, title: Consistency models, url: "https://jepsen.io/consistency/models", source: Jepsen, minutes: 15, why: "A map of all the levels between strict and loose, each with an explanation."}
interview:
  - q: Is your design CP or AP?
    level: intermediate
    a: I'd rather answer per feature. If the connection between regions is cut, posting and reading in the feed should go on working, even if likes are counted differently for a while, and that can be reconciled later. For payments, I'd rather have one side refuse than charge someone twice. So one system contains both. I'd then say what the user sees in each case, because that's what the choice is about.
  - q: Why does strong consistency cost something even when nothing is broken?
    level: advanced
    a: Because a copy can't answer by itself whether it's up to date. For a write, a majority must confirm, and for a strict read, a node has to make sure that it's still the current one. Between regions, that means a round trip of perhaps 80 milliseconds. PACELC describes it as follows. In a partition you choose between availability and consistency, and otherwise between latency and consistency.
---
Two branches of a bank share one account book. Each has a copy, and after every entry they ring each other.

One afternoon, the line is dead. Mia is standing in branch A and would like to withdraw 100 euros. In the book it says 100. **Can the clerk pay out?**

Perhaps her partner is standing in branch B at this very moment, asking for the same 100.

## Two honest answers

:::slides
title: The line is dead
nodes:
  m: client 0,0 Mia
  p: client 0,3 Partner
  a: server 5,0 Branch A
  b: server 5,3 Branch B
  k: db 10.4,1.5 Account | 100 euros
frames:
  - title: "Normal"
    text: Every entry goes to both. The two books always say the same.
    links: ["a <-> b: agreed", "a -> k", "b -> k"]
  - title: "The line is cut"
    text: Both branches are open and both are working. They just can't hear each other.
    links: ["m ~> a: 100, please", "p ~> b: 100, please"]
    hot: [a, b]
  - title: "Answer 1: keep serving"
    text: "Both pay out. The customers are happy. Later it turns out that the account is 100 in the red. **Available, but no longer agreed.**"
    links: ["a ~> m: 100", "b ~> p: 100"]
  - title: "Answer 2: better not"
    text: "Branch B says \"not possible at the moment\". Nobody gets too much, but one customer leaves empty-handed. **Agreed, but no longer available everywhere.**"
    links: ["a ~> m: 100", "b ..> p: not now"]
:::

There's no third answer. That isn't a weakness of today's technology but can be proved: A can't know what B is doing.

That's all the **CAP theorem** says. C stands for consistency (everybody sees the same), A for availability (everyone gets an answer), P for partition (the line is cut).

## The misleading triangle

You'll often read: *"Choose two of three."* It sounds as if you could pick C and A and leave out P.

You can't. **The line will be cut at some point**, whether you've chosen that or not. An excavator, a misconfigured switch, an overloaded server that doesn't answer for 20 seconds. The real question is only:

> If it happens, do you go on answering, or do you stay right?

:::quiz
questions:
  - q: "Someone says: \"Our system is CA, we don't need partition tolerance.\" What's wrong with that?"
    options: ["Nothing", "CA is only for banks", "They mean CP", "Partitions aren't an option you can deselect. If one comes, the system will have to give up C or A"]
    answer: 4
    why: "It only makes sense for a single machine, because it has no line that could be cut."
  - q: "Does a minority of nodes that refuses to answer during a partition count as \"available\" in the sense of CAP?"
    options: ["Yes, the others are still answering", "Only with more than five nodes", "No, every node that's running would have to answer", "Yes, if it's quick to refuse"]
    answer: 3
    why: "CAP's definition is very strict. In practice, a system in which the majority goes on working is often available enough, because users can be directed there. That's one reason why the labels are of so little help."
:::

## What CAP keeps quiet about

Cut lines are rare. What about the other 99.9% of the time?

There's a price then, too. If all the copies are to agree **before** you answer, you have to wait for them. If they're in different parts of the world, that's 80 or 150 milliseconds, for each write.

The extension has the unwieldy name **PACELC**: *if there's a **P**artition, choose **A** or **C**; **E**lse, choose **L**atency or **C**onsistency*. The second half is the one you'll be dealing with every day.

:::compare
title: The same question on a normal day
tabs:
  - label: Rather fast
    text: |
      The nearest copy answers at once. It may be half a second behind.

      **For example** product pages, feeds, view counters. DynamoDB reads like this unless you ask for more.
  - label: Rather right
    text: |
      A majority has to agree first. You pay with waiting time for every operation.

      **For example** balances, seats, usernames. Spanner always works like this.
:::

## More than two levels

"Consistent" isn't a switch. Between "always exactly right" and "it'll be right some day" there are several levels, and the middle ones are the most useful.

:::cards
title: The levels, in plain words
items:
  - {front: "Linearizable (the strictest)", back: "It behaves as though there were only one copy. As soon as somebody has seen a new value, nobody sees the old one any more."}
  - {front: "Causal", back: "Causes come before their effects. Nobody sees an answer before the question."}
  - {front: "Read your own writes", back: "You see your own changes at once. Others may have to wait."}
  - {front: "Monotonic reads", back: "Time doesn't run backwards for you. What you've seen once doesn't disappear again."}
  - {front: "Eventual (the loosest)", back: "If nobody changes anything any more, at some point all the copies are the same. When, it doesn't say."}
:::

Most users are perfectly happy with "I see my own changes, and time doesn't run backwards". That's far cheaper than the strictest level and feels nearly the same.

## Decide per feature

:::sort
prompt: The connection to the other region is cut. What should this feature do?
buckets: [Keep answering, Better refuse]
items:
  - {text: "Counting likes", into: Keep answering, why: "The counts are added together later. Nobody's harmed."}
  - {text: "Assigning a username", into: Better refuse, why: "Two people with the same name can hardly be sorted out afterwards."}
  - {text: "Putting something in the basket", into: Keep answering, why: "Amazon's famous example. A refused basket costs revenue, and two baskets can be merged."}
  - {text: "Selling the last seat on row 12", into: Better refuse, why: "Unless you'd rather apologise. Airlines do exactly that on purpose, and pay compensation."}
:::

The last explanation is worth thinking about. Even with money, "keep answering" can be right, if the damage is small and can be put right. Cash machines go on paying out small amounts when they can't reach the bank. The bank accepts that a few people will overdraw, because an empty-handed customer costs it more.

**So it's not a technical question but a business one:** what's more expensive, a wrong answer or none?

:::note
kind: tip
title: How to say it in an interview
text: "Avoid \"I choose AP\". Say what the user experiences: *\"If the regions are separated, you can go on posting. Your post may appear a few minutes later for others. Purchases are only possible in the region where the stock is kept.\"* Everyone understands that, and it shows that you've grasped the meaning."
:::

:::video
youtube_id: BHqjEjzAicA
title: "CAP Theorem Simplified"
channel: ByteByteGo
minutes: 5
why: "The bank example in animated form, along with the usual misunderstandings."
:::

:::think
prompt: |
  A chain has 300 shops. The tills ask a central service for the stock before each sale. If the internet goes down in a shop, nothing can be sold. The boss wants that to change. What do you suggest, and what do you tell them honestly?
answer: |
  Let the tills sell even without a connection. The till has the price list and records the sales. When the connection is back, it sends them and the stock is corrected. In a shop, that's particularly harmless: the customer is holding the goods, so they do exist, whatever the computer thinks.

  And honestly: during that time, the online shop doesn't know what's been sold here. It might promise an item that's no longer on the shelf. You could reduce that by keeping a small reserve that isn't shown online. Prices may be a few hours old as well. And card payments without a connection carry a risk that the bank has to agree to, usually up to a limit.

  So the boss gets "you can always sell" and pays with "now and then we have to apologise to an online customer". For a shop, that's a good deal. For concert tickets, it would be a bad one.
:::
