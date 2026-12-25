---
title: What's trending
level: advanced
minutes: 14
summary: Find the ten most frequent things in a stream of millions, without counting each one. And why the most frequent isn't the most interesting.
outcomes:
  - Find the most frequent across many machines correctly
  - Estimate with a Count-Min sketch, and know its error
  - Distinguish "often" from "more often than usual"
key_points:
  - If each machine is responsible for certain words, its top ten are really its top ten.
  - A Count-Min sketch never estimates too low. That's enough to find the big ones.
  - Trending means unusually fast, not simply a lot.
  - Count people and not posts, or a bot will choose your topics.
references:
  - {kind: docs, title: Count-min sketch, url: "https://redis.io/docs/latest/develop/data-types/probabilistic/count-min-sketch/", source: Redis, minutes: 6, why: "To try out right away, with an explanation of how large it has to be."}
  - {kind: docs, title: Top-K, url: "https://redis.io/docs/latest/develop/data-types/probabilistic/top-k/", source: Redis, minutes: 6, why: "A structure that keeps the K most frequent ones by itself."}
  - {kind: docs, title: Timely stream processing, url: "https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/", source: Apache Flink, minutes: 15, why: "Windows and latecomers, which you need for \"in the last hour\"."}
interview:
  - q: Why doesn't it work to distribute randomly and then merge the local top tens?
    level: advanced
    a: Because a word that lies everywhere in eleventh place is in no local list, although it might be first overall. With random distribution, each machine only sees a fraction of every word. If I distribute by word, everything about one word lies on one machine, and its count is complete. Then whoever is among the top ten overall is also in the list of their machine. The hot words have to be split up beforehand and added together again.
  - q: How do you support any period of time?
    level: advanced
    a: I keep small sketches or counts per minute, and combine them into hours and days. For any period, I add the suitable building blocks, a few minutes at the edges and hours in the middle. Sketches of the same size can simply be added together. The top K itself can't be added, so for each period I also keep a somewhat longer list of candidates, a thousand, say, and recalculate from those.
---
You're standing in the middle of a market, and want to know what everybody's talking about today.

First attempt: make a tally for every word you hear. After an hour you have ten thousand words on paper, and at the top is: **"and"**. Then "the". Then "is".

So three problems at once. Too many words for your paper. You can't hear everything alone. And the most frequent is boring.

## Not alone

6,000 posts a second, each with a few words and hashtags. One machine isn't enough, so distribute. **But how?**

:::compare
title: Two ways of distributing
tabs:
  - label: At random
    text: |
      Each post goes to any machine.

      Everybody has a tenth of everything. "goal" is in 11th place on each one and is in **no** top ten. Overall it might be number 1.
  - label: By word
    text: |
      All mentions of "goal" go to the same machine (by hash).

      Its count is **complete**. Everyone reports their real top ten, and from these the overall top ten can be determined correctly.
:::

The disadvantage is familiar to you: when the goal falls, all the "goal"s go to one machine. So count beforehand: each receiving machine adds up for one second and then only sends "goal: +412". 40,000 individual messages become a few dozen.

:::quiz
questions:
  - q: "10 machines, divided by word. Each reports its top ten. Is the overall top ten in it for certain?"
    options: ["Yes. Whoever's in the overall top ten can't be beaten by ten others on their own machine", "No, only probably", "Only if there are more than 100 words", "Only at night"]
    answer: 1
    why: "The same reasoning as with the search engine. It's only right because each word lives on exactly one machine."
:::

## Counting without a list

There are tens of millions of different words a day, most of them typing errors that appear once. Keeping a separate counter for each one is a waste.

A **Count-Min sketch** is a small table with fixed size. Imagine four rows with a thousand boxes each. For each word, four different hash functions say which box in which row is responsible:

:::slides
title: Four boxes for each word
nodes:
  w: note 0,1.5 "goal"
  a: panel 5.4,0 Row 1 | box 17
  b: panel 5.4,1.5 Row 2 | box 803
  c: panel 5.4,3 Row 3 | box 256
  r: note 10.8,1.5 Smallest counts
frames:
  - title: "Count"
    text: With each "goal", one is added in each of these boxes.
    links: ["w ~> a: +1", "w ~> b: +1", "w ~> c: +1"]
  - title: "Shared boxes"
    text: Other words also land in box 17. So it says 5,020, although there were only 5,000 "goal"s.
    links: ["w -> a"]
    hot: [a]
  - title: "Ask"
    text: "The three boxes say 5,020, 5,003 and 6,100. Each is too high at most, never too low. So the **smallest** is the best estimate, 5,003."
    links: ["a -> r: 5,020", "b ~> r: 5,003", "c -> r: 6,100"]
:::

It never estimates too low, and only ever a little too high. With large counts that doesn't matter: 5,003 instead of 5,000. With small ones it can be far off, but the small ones don't interest us.

Next to it, you keep a list of, say, the thousand largest so far. If a word overtakes the smallest in it, they swap. That's all you need: a few megabytes instead of many gigabytes.

And two such tables can simply be **added together**, box by box. One per minute, and "the last hour" is the sum of 60.

## Often isn't trending

"Good morning" is written a million times every day. At eight o'clock, it would be in first place. Every day.

What we mean is something else: **more than usual**.

:::sort
prompt: "Usually per hour → now per hour. Trending?"
buckets: ["Yes", "No"]
items:
  - {text: "\"good morning\": 90,000 → 95,000", into: "No", why: "Very much, but like every day."}
  - {text: "\"earthquake\": 200 → 60,000", into: "Yes", why: "Three hundred times the normal level."}
  - {text: "\"xqzt\": 0 → 9", into: "No", why: "Infinitely more than usual, but nine is nothing. A minimum is needed."}
  - {text: "\"cup final\": 2,000 → 80,000", into: "Yes", why: "Forty times as much, and many people."}
:::

So compare the present rate with the expected one, ideally at the **same time of day and on the same day of the week**. And divide the difference by how much it normally fluctuates. A word that always jumps back and forth has to jump higher.

And then let it fall again. What's been at the top for three days is no news any more, even if it's still written about a lot.

## Whoever wants to be up there

A place in the trends is worth money, and in politics power. So people try to cheat.

:::cards
title: How would you defend it?
items:
  - {front: "One account posts the same hashtag 5,000 times", back: "Count **people** and not posts. Each counts once per topic and hour. HyperLogLog estimates it with little memory."}
  - {front: "5,000 freshly created accounts, one post each", back: "New accounts and those without a history count for less. And do they all come from the same networks?"}
  - {front: "Real people arrange to meet at 8 p.m.", back: "Is that manipulation or a movement? There's no technical answer to that. Write down your rule and apply it to everybody."}
  - {front: "The top topic is a private person's name", back: "Then a human has to look at it. An automatic system that makes someone a target at the top of the page is dangerous."}
:::

:::note
kind: insight
title: Different for everyone
text: "\"Trending in Norway\" and \"trending in cycling\" need separate counts, so more memory. With sketches that's cheap: one per country, one per language. But the smaller the group, the higher the minimum has to be, or three friends in a village will make the headlines."
:::

:::order
prompt: "The whole way from the post to the list"
items:
  - "Take out the words, and drop filler words"
  - "Add up in advance for one second on the receiving machine"
  - "Send to the responsible machine by word"
  - "Count in windows of a minute"
  - "Compare with what's normal"
  - "Filter, check, and publish every few minutes"
why: "The last step may run slowly. A list that changes every second is unreadable. Every five minutes is fine."
:::

:::think
prompt: |
  A music service with 3 million listeners wants a "songs on the rise" list for each country. 200 plays a second. Someone suggests Count-Min sketches and Flink. What do you think?
answer: |
  200 plays a second are 17 million a day. That fits into an ordinary database. A single query at night, "plays per song, country and day", takes seconds in an analytics database and is **exact**. You don't need sketches here. They're for when the exact calculation becomes too expensive. And does the list have to be up to date to the minute? For music, once a day is normal, and people even look forward to it.

  So put the energy into the interesting question: what does "on the rise" mean? Plays this week compared with the average of the last four, with a minimum of, say, 500 different listeners. For small countries, the minimum has to be lower, otherwise Iceland will be empty.

  Then cheating. Artists pay for plays. So count listeners, not plays. A play counts from 30 seconds. And accounts that listen to the same song for 20 hours don't count at all.

  What I'd check above all: does a new release by a superstar always count as "on the rise"? By the formula, yes, from 0 to a million. Is that what the list is for? If it's meant for discoveries, leave out artists above a certain size. That's a decision by the editors, and it shapes the list more than any algorithm.
:::
