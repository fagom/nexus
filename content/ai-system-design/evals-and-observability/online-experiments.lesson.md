---
title: Online experiments
level: advanced
minutes: 12
summary: Your tests say it's better. Do your users agree? How to release carefully and find out for certain.
outcomes:
  - Release a change step by step, with a way back
  - Set up an A/B test for an AI feature
  - Avoid the typical wrong conclusions
key_points:
  - Offline tests tell you whether a change may go out. Users tell you whether it was worth it.
  - First let it run in the background, then for a few, then compare properly.
  - Decide on one main number and the duration before you start.
  - Divide by users, not by messages.
references:
  - {kind: article, title: "Beyond prompts: a data-driven approach to LLM optimization", url: "https://www.statsig.com/blog/llm-optimization-online-experimentation", source: Statsig, minutes: 12, why: "Shows which parts of an LLM product can be tested like this, with examples."}
  - {kind: article, title: Canarying releases, url: "https://sre.google/workbook/canarying-releases/", source: Google SRE, minutes: 25, why: "How to let a change out carefully. Written for ordinary software, and it applies fully."}
  - {kind: article, title: Trustworthy online controlled experiments, url: "https://experimentguide.com/", source: "Kohavi, Tang and Xu", minutes: 5, why: "The website of the standard book. The first chapter is free and worth reading."}
interview:
  - q: Offline the new prompt is better by five points. In the A/B test nothing changes. How do you explain that?
    level: advanced
    a: Several explanations are possible. The test set may not represent real traffic, so the improvement concerns cases that hardly occur. The improvement may be real but not noticeable to users, or it doesn't affect the number I'm looking at. Or the experiment was too small to see it. I check first how many users would have been needed. Then I look at only those conversations in which the two versions really behave differently.
  - q: Why do you assign users and not single requests to the variants?
    level: intermediate
    a: Because someone who gets version A and then version B in the same conversation has a confusing experience, and the two influence each other. The effect also often appears later, for example whether people come back. That can only be measured per person. The price is that I have fewer independent units than requests, so the experiment needs more time.
---
The new version of Kite's assistant is better. 91% of the tests pass, and before it was 86%. It answers more thoroughly and quotes its sources.

After the release, the number of completed orders falls.

What happened? The thorough answers are twice as long, and on a phone nobody reads them. The tests couldn't know that. **Tests check whether an answer is good. Only users show whether it helps them.**

## From safe to certain

Between "tests are green" and "everyone has it" lie three careful steps:

:::slides
title: A new version gets closer to the users
nodes:
  u: crowd 0,1.5 Users
  g: gateway 4.4,1.5 Distribution
  a: llm 9,0 Old version
  b: llm 9,3 New version
  l: doc 13.4,3 Log
frames:
  - title: "1. In the shadows"
    text: The new version gets the same questions, but nobody sees its answers. You find out whether it's fast enough, what it costs, and how often it differs from the old one.
    links: ["u ~> g", "g ~> a: answers", "g ~> b: copy", "b ~> l: only recorded"]
  - title: "2. For a few"
    text: "5% of users get it. You're looking for trouble: errors, complaints, cost, people giving up. If something is wrong, a switch turns it off."
    links: ["g ~> a: 95%", "g ~> b: 5%"]
  - title: "3. Half and half"
    text: "Now it's a fair comparison: two equal groups, at the same time, over the same period. This is an A/B test, and it shows whether the change achieves something."
    links: ["g ~> a: 50%", "g ~> b: 50%"]
  - title: "4. Everyone"
    text: The old version stays ready for a while, so that you can go back within minutes.
    links: ["g ~> b: 100%"]
:::

Be careful with the first step if the assistant **acts**. A shadow copy mustn't send emails or book anything. It gets stand-ins for all tools that change something.

:::compare
title: Three steps, three questions
tabs:
  - label: Shadow
    text: "**Does it run?** Speed, cost, errors. Nobody is affected. It says nothing about whether users like it."
  - label: A few users
    text: "**Does it do harm?** You're looking for the big problems, and quickly. Too small for fine differences."
  - label: A/B test
    text: "**Does it help?** Enough users and enough time to tell a real effect from chance."
:::

## What do you measure?

Decide **before the start** which *one* number decides. If you look at twenty afterwards, one will have improved by chance, and it's human nature to pick that one.

It should be close to what users really want:

- Support: **the problem is solved**, meaning no further contact within three days.
- Shopping: a completed order that isn't returned.
- Writing: the text is used, and **how much is changed first**.

In addition, a few **guard rails** that mustn't get worse: cost, waiting time, complaints.

:::sort
prompt: Is this a good main number for a support assistant?
buckets: [Good, Misleading]
items:
  - {text: "Share of problems solved without a second contact", into: Good, why: "That's what customers want, and the company as well."}
  - {text: "Number of messages in a conversation", into: Misleading, why: "Many can mean interest, or that nobody understands anybody."}
  - {text: "Share of conversations without a human", into: Misleading, why: "It also rises if you hide the button to reach one."}
  - {text: "Time until the problem is solved", into: Good, why: "As long as you count only the ones that were really solved."}
:::

:::quiz
questions:
  - q: "After two days, version B is 4% ahead. Your colleague wants to stop and release B. What do you say?"
    options: ["We wait until the duration that we agreed on, because early leads often disappear", "Agreed, quick decisions are good", "We extend it only if A is ahead", "We ask the model which one is better"]
    answer: 1
    why: "Early on the numbers vary a lot. If you stop as soon as it looks good, you'll collect accidents."
  - q: "How do you divide the users into groups?"
    options: ["Mornings A, evenings B", "At random by user, and each stays in their group", "Loyal customers A, new ones B", "By message, alternating"]
    answer: 2
    why: "Any other rule makes the groups different, and then you're measuring that difference."
:::

## What's special about AI

Three things make experiments with models harder than with a button:

**The variation is larger.** Answers differ even within one version. So you need more users to see the same effect.

**The effects are often rare.** Perhaps the new version only differs in 10% of the conversations. If you look at all of them, the effect is buried. So record in which cases the versions would really have answered differently, and compare those.

**Users have to get used to it.** In the first days people try out anything new, or are annoyed by it. Let it run for at least one or two full weeks. Weekends are different from Mondays, too.

:::bars
title: Users needed for each group
unit: users
caption: "To see an improvement reliably when 60% of problems are solved today. Usual assumptions: 5% error probability, 80% power."
items:
  - {label: "From 60% to 70%", value: 360}
  - {label: "From 60% to 65%", value: 1470}
  - {label: "From 60% to 62%", value: 9300}
:::

Do this sum first. If you have 500 users a week, you'll never be able to prove an improvement of two points. That's not a shame. Then rely on your tests, careful release and conversations with users, and use experiments only for big changes.

:::note
kind: tip
title: Let people compare directly
text: "If you have few users, there's a more sensitive method. Show some of them two answers and ask which is better. Because the same person sees both, you need far fewer. This suits writing and search. In support, it would be an imposition."
:::

:::order
prompt: Put a clean experiment in order.
items:
  - State an expectation and one main number
  - Calculate how many users and how much time you need
  - Let it run in the background, and then for a few
  - Compare two equal groups until the agreed end
  - Decide, and note what you learned
why: "Failures belong in the notes too. Next year someone will have the same idea."
:::

:::think
prompt: |
  Your A/B test shows: with the new assistant, 6% more problems are solved, but the cost for each conversation doubles, from 5 to 10 cents. Do you release it?
answer: |
  Work it out. With 100,000 conversations a month, the new one costs an additional 5,000 dollars. In return, about 6,000 more problems are solved without a person, if the 6% are percentage points. If a case handled by a person costs 5 dollars, that saves 30,000. So yes, clearly. But look closer before you do. Where does the double cost come from? Perhaps from longer thinking for *all* questions, although it only helps with the hard ones. Then you could have most of the benefit for half of the extra. And check the groups: maybe it's better for complicated cases and slower without any gain for simple ones. A result like this is rarely the end. It's usually the start of the next, better version.
:::
