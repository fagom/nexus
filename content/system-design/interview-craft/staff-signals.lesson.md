---
title: What makes a staff-level answer
level: staff
minutes: 14
summary: The same task, the same 45 minutes, and yet one answer sounds like "can build it" and the other like "I'd entrust it to them". What the difference is.
outcomes:
  - Recognise what's assessed above the senior level
  - Lead a conversation rather than being led through it
  - Take operation, cost and people into the design
key_points:
  - Senior solves the task. Staff first asks whether it's the right one.
  - You lead, so you suggest where to go deep and keep an eye on the clock.
  - The design includes how it gets there from today, how you notice faults and what it costs.
  - The best signal is often something you leave out.
references:
  - {kind: article, title: Staff engineer guides, url: "https://staffeng.com/guides/", source: Will Larson, minutes: 40, why: "What the role is about beyond interviews, with stories from people who do it."}
  - {kind: article, title: Irrational Exuberance, url: "https://lethain.com/", source: Will Larson, minutes: 30, why: "Essays on technical strategy. Search for \"migrations\", which is exactly the topic that's missing in most design answers."}
  - {kind: article, title: Design docs at Google, url: "https://www.industrialempathy.com/posts/design-docs-at-google/", source: Malte Ubl, minutes: 15, why: "How experienced people put scope, non-goals and alternatives on paper."}
interview:
  - q: At the end, the interviewer asks, "anything else you'd want to consider?" What does a good answer cover?
    level: staff
    a: I choose two or three things that would really decide on success, instead of a list. For example, how we get there from today's system without a standstill, and at which point we could still go back. Which part I'd expect to break first and what alarm would tell us. And what I'm least sure about, together with the experiment I'd use to find out before we invest three months. If it fits, a word on which team should own which part.
  - q: How do you deal with a task that's far too large for 45 minutes?
    level: staff
    a: I say so and make a suggestion. I'd name the three or four parts, say which one bears the greatest risk and why, and suggest giving two thirds of the time to that one. The other parts get one sentence each and an interface, so that the whole thing holds together. Then I ask whether that suits them. That's also how I'd do it at work. Choosing what isn't looked at today is part of the job.
---
Three carpenters are asked for a bridge over a stream.

The first one asks: *"How wide?"* and builds a good bridge.

The second asks: *"How wide, and what's to go over it?"* and builds a better one.

The third one asks: ***"Why do you want to get to the other side?"*** It turns out that you wanted to fetch water. They dig you a well on this side.

All three can do carpentry. The third is the one you call when it's important.

## What changes

:::compare
title: The same sentence, three levels
tabs:
  - label: Mid
    text: |
      "I'd put a cache in front of it."

      Knows the building block.
  - label: Senior
    text: |
      "A cache with 60 seconds. The price is that prices may be a minute old. At the checkout we read directly."

      Knows the price, and finds the place where it hurts.
  - label: Staff
    text: |
      "Before we build a cache: these queries are slow because the search and the reports use the same database. If the reports move to a copy, we probably don't need one. I'd measure that first, it takes two days. If it isn't enough, then the cache."

      Questions the task, knows the cheapest experiment, and has a plan B.
:::

It isn't that staff engineers know *more technologies*. They look at **more**: what was there before, what comes afterwards, what it costs, who looks after it, and whether it's necessary at all.

## Six signals

:::cards
title: What's written down on the other side of the table
items:
  - {front: "Leads the conversation", back: "\"I'll do the overview in ten minutes, then the distribution of the feed, since that's where the risk is. All right?\" And notices by themselves when it's time to go on."}
  - {front: "Finds the real problem", back: "\"The numbers are harmless. What's hard here is that nothing may be paid twice. So let's spend the time on that.\""}
  - {front: "Thinks about the way there", back: "There's nearly always an **old system**. How do we move without stopping it? When can we no longer go back?"}
  - {front: "Thinks about the night", back: "What breaks first? How do we notice? What does the person who's just been woken do?"}
  - {front: "Knows what it costs", back: "\"This is about 30,000 a month, and two thirds of it is sending. A better compression would bring more than anything else.\""}
  - {front: "Leaves things out", back: "\"I had a queue here. We don't need it. Out.\""}
:::

:::quiz
questions:
  - q: "You've got ten minutes left. Which is the strongest use of them?"
    options: ["Name three more technologies", "Explain how you'd get from the present system to this one in steps, and what you'd watch while doing so", "Draw the boxes more neatly", "Repeat the beginning"]
    answer: 2
    why: "Nearly every candidate shows a target picture. Hardly any show the way there. In reality, that's 80% of the work and nearly all of the risk."
:::

## The way there

A design on a green field is an exercise. In real life, a system's already running, with customers, and it must not stop. This is what the way typically looks like:

:::order
prompt: "Replacing an old system without a standstill"
items:
  - "Put something in front that can direct requests to old or new"
  - "Build the new one, and copy the data over"
  - "Write to both, and still read from the old one"
  - "Ask both, compare, but only use the old answer"
  - "Let the new one answer, 1% first"
  - "Switch the old one off, once nobody has asked it for weeks"
why: "Up to the fifth step, there's a way back at any time. The fourth is the most valuable, because the comparison finds rules that nobody had written down. And plan the last one firmly, or you'll have two systems for ever."
:::

## Less

The hardest signal, because it's invisible. After 30 minutes, the board's full of boxes. A staff engineer steps back and asks: *"What of this could go?"*

Every box has to be operated, monitored, updated and explained to new people. A design with five parts that does 95% usually beats one with twelve parts that does 100%.

:::sort
prompt: A sign of experience or a sign of nerves?
buckets: [Experience, Nerves]
items:
  - {text: "\"One database is enough here for two years. Then I'd divide it by customer.\"", into: Experience, why: "Simple today, with a plan for tomorrow."}
  - {text: "\"Then Kafka, Flink, Redis, Cassandra and Elasticsearch.\"", into: Nerves, why: "Five systems, and not one reason."}
  - {text: "\"I'm not sure about this. I'd try it out with a load test before we decide.\"", into: Experience, why: "Knowing where you don't know is a skill."}
  - {text: "\"We'll make it scale without limit.\"", into: Nerves, why: "Nothing does. Up to where, and what then?"}
:::

## People are part of it

Systems are built and looked after by teams. Whoever draws the boundaries of services also draws the **boundaries between people**. If two teams have to agree for every small change, the cut is in the wrong place, however elegant it looks on the board.

So one sentence like this is worth a lot: *"I'd give these two parts to one team, because they always change together."* Or: *"We'd buy this. It isn't what we earn our money with."*

:::note
kind: warning
title: It isn't acting
text: "You can't learn these signals like vocabulary. Whoever says \"blast radius\" and \"operational burden\" without a story behind it is caught at the first \"for example?\". So prepare **your own** examples: a migration, an outage, something you left out. Three real stories, told honestly including what went wrong, bring more than any phrase from this page."
:::

:::note
kind: tip
title: And if you aren't there yet?
text: "Then don't act as if you were. A solid senior answer is better than an imitated staff answer. But begin with a small habit at work: for every larger task, ask \"what happens if we *don't* do it?\". You'll be surprised how often the answer is interesting."
:::

:::think
prompt: |
  "Our search is slow. Design a new one." That's all you're told. How do your first five minutes go at staff level?
answer: |
  "Before I design a new one, I'd like to understand what 'slow' means, because there may be a smaller step."

  Then questions, each with a consequence. **For whom?** All users, or the largest customers? In the second case, it's a problem of the data and not of the search. **Since when?** If it was fast three months ago, something has changed, and we should find it. **How slow, and how fast must it be?** From 3 seconds to 300 ms is a different project than from 300 to 100. **What does it cost us?** Are people giving up? Without that, I can't say how much effort is justified.

  Then I'd state a direction: "I assume that it's running on the main database, and is slow for large customers. Then there are three stages. An index and a limit on expensive queries, one week. A separate search engine, fed from the change log, about two months. Ranking with meaning, only if the *results* are bad too. I'd draw the second, because it's the most interesting, and say how we get there from the first. Is that what you had in mind?"

  With this, you've shown that you separate the problem from the solution, that you know a cheap way, that you can estimate effort, and that you're leading the conversation. And you've left the other person the decision. Nothing has been drawn yet, and it's already a strong interview.
:::
